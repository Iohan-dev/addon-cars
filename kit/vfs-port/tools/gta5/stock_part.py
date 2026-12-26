"""Take the geometry on one rigid joint of a stock vehicle model, with its part-table indices.

Stock game data: the result is for the user's own build only, never for sharing.
"""
import struct
import numpy as np


def ground(f, joint):
    """One entry per section with triangles on the joint: part per vertex, points, normals, UVs, triangles."""
    from donor_deformation import word, decode_positions
    from reference_fragment import PHYSICAL
    level = f.ptr(f.draw+80)
    for model in range(word(f.v, level+8)):
        m = f.ptr(f.ptr(level)+8*model)
        for section in range(word(f.v, m+16)):
            geom = f.ptr(f.ptr(m+8)+8*section)
            vb = f.ptr(geom+8)
            decl = f.ptr(vb+64)
            width = f.v[decl+208+20]
            offset = word(f.v, vb+24, "Q")-PHYSICAL
            length = 4*word(f.v, vb+8, "I")
            count = word(f.v, decl+312, "Q") >> 10
            at = lambda slot: (word(f.p, offset+4*slot, "I") & 255, offset+2*(word(f.p, offset+4*slot, "I") >> 8))
            joints = offset+word(f.v, decl+80, "I")
            if width in (1, 2):
                ids = np.frombuffer(f.p, "<u"+str(width), count, joints)
            elif width == 8:
                # Four joints with weights (the seats, the steering wheel's rim): the heaviest one.
                weights = np.frombuffer(f.p, np.uint8, 4*count, offset+word(f.v, decl+64, "I")).reshape(-1, 4)
                ids = np.frombuffer(f.p, "<u2", 4*count, joints).reshape(-1, 4)[np.arange(count), weights.argmax(1)]
            else:
                continue
            if not (ids == joint).any():
                continue
            ib = f.ptr(f.ptr(geom+64))
            faces = triangles(f.p, word(f.v, ib+24, "Q")-PHYSICAL)
            faces = faces[(ids[faces] == joint).all(1)]
            if not len(faces):
                continue
            fmt, start = at(1)
            if fmt != 0x26:
                raise ValueError("no part index stream")
            part = np.frombuffer(f.p, np.uint8, 4*count, start).reshape(-1, 4)[:, 3]
            fmt, start = at(2)
            if fmt != 0x21:
                raise ValueError("unknown normal format")
            normal = octahedral(np.frombuffer(f.p, "<u4", count, start))
            fmt, start = at(3)
            uv = (np.frombuffer(f.p, "<i2", 2*count, start)/8192 if fmt == 0x28 else
                  np.frombuffer(f.p, "<f4", 2*count, start)).reshape(-1, 2)
            yield part, decode_positions(f.p, offset, length, count), normal, uv, faces


def octahedral(words):
    x, y = ((words >> s & 1023)/511.5-1 for s in (0, 10))
    z = 1-abs(x)-abs(y)
    fold = z < 0
    x, y = (np.where(fold, np.copysign(1-abs(y), x), x), np.where(fold, np.copysign(1-abs(x), y), y))
    n = np.c_[x, y, z]
    return n/np.linalg.norm(n, axis=1)[:, None]


def triangles(data, start):
    """Inverse of Forge's encode_meshlets."""
    groups, count, entries = struct.unpack_from("<III", data, start)
    groups &= 0xffff  # flags above
    heads = np.frombuffer(data, "<u2", 8*groups, start+12).reshape(-1, 8)
    words = np.frombuffer(data, "<u4", count, start+12+16*groups)
    ids = np.frombuffer(data, "<u2", entries, start+12+16*groups+4*count)
    base = heads[:, 2].astype(int)[words >> 21]
    return np.stack([ids[base+(words >> s & 127)] for s in (0, 7, 14)], 1).astype(int)


def rigid_part(model, name):
    """{part index: (points, normals, uvs, triangles)} in the model's axes, and the joint's 4x4 bind matrix."""
    from reference_data import reference
    from reference_fragment import ReferenceFragment
    path, ref = reference(model+".zft")
    bone, = (b for b in ref["drawable"]["skeleton"] if b["name"] == name)
    out = {}
    for part, xyz, normal, uv, faces in ground(ReferenceFragment(path), bone["index"]):
        for p in np.unique(part[faces[:, 0]]):
            chosen = faces[part[faces[:, 0]] == p]
            used, local = np.unique(chosen, return_inverse=True)
            rows = out.setdefault(int(p), [[], [], [], [], 0])
            for store, value in zip(rows, (xyz[used], normal[used], uv[used], local.reshape(-1, 3)+rows[4])):
                store.append(value)
            rows[4] += len(used)
    if not out:
        raise ValueError(f"{model} has no geometry on {name}")
    return {p: tuple(np.concatenate(r) for r in rows[:4]) for p, rows in out.items()}, np.asarray(bone["bind_matrix"]).reshape(4, 4)
