"""How far each tyre stands inside its wheel arch (E084). Read-only.
  tyres.py SET CAR        an add-on in a startup set
Tyre: place of the hub, width of the donor's tyre, and the shared spacing and width parts of the car's looks (E079). Arch: how far out the body goes right around the wheel.
A real car's tyre ends 0 to 15 mm inside its arch. This is a calculation from the files, right to about 1 cm; other rims from the workshop are not in it.
The last word has the picture from above: views `archfl` and `archrl`, 1 mm to a pixel."""
import struct, sys, zlib
from pathlib import Path

import numpy as np

from meta import N, Body, joaat, kind_of
from schema import nm

GOOD = -.010, .025          # metres inside the arch, with the error of the calculation
ROUND = .012                # the tyre one sees ends this much further in than its collision shape: 9 to 19 mm in four pictures (E084)


def tyre_shapes(f):
    """place, width and diameter of each piece of the collision body"""
    v = f.v; whole = f.ptr(f.ptr(16)+32); n = struct.unpack_from("<H", v, whole+152)[0]; shapes, places = f.ptr(whole+112), f.ptr(whole+120)
    for i in range(n):
        if struct.unpack_from("<Q", v, shapes+8*i)[0]:
            b = f.ptr(shapes+8*i); m = np.frombuffer(bytes(v[places+64*i:places+64*i+64]), "<f4").reshape(4, 4)[:, :3]; hi, lo = (np.array(struct.unpack_from("<3f", v, b+k)) for k in (32, 48))
            yield (hi+lo)/2@m[:3]+m[3], float(hi[0]-lo[0]), float(hi[2]-lo[2])


def shared_metres(body, car):
    """{(what, axle): metres} that the shared parts of the car's first look add"""
    import addparts
    look = kind_of("CVehiclePresetData")
    for o in body.rows(look):
        r = {nm(N, k): v for k, v in body.record(look, o).items()}
        if r.get("Handling") in (car, f"#{addparts.h64(car):016x}", "%08x" % joaat(car)):
            out = {}
            for what in ("spacing", "width"):
                for axle in ("", "front", "rear"):
                    back = addparts.wheel_steps(what, axle, every=True)
                    out[what, axle] = sum(back.get(x, 0) for x in r["defaultMods"])/1000
            return out
    return {}


def body_points(f, m):
    """all corners of the finest level that hang on the body, in the car's own axes"""
    from anatomy import joints
    from checkcar import world
    from position_buffer import decode_positions
    from stations import surfaces, take
    names = [n for n, _ in joints(m)]; wheel = {i for i, n in enumerate(names) if "wheel" in n or "hub" in n or "susp" in n or "brake" in n}; out = []
    for _, _, n, ch, buffer in surfaces(bytes(f.v), bytes(f.p)):
        if 20 not in ch:
            continue
        p = decode_positions(bytes(f.p), *buffer, n); w = ch[20][1] if isinstance(ch[20], tuple) else 1
        j = take(f.p, n, ch[20], "<u2" if w == 2 else "u1", 1)[:, 0]
        for k in np.unique(j):
            if int(k) not in wheel:
                out.append(p[j == k])
    return np.concatenate(out)


def measure(folder, car):
    """[(wheel, how far the tyre goes out, how far the body, both from the middle; tyre width, track, tyre diameter, height of the hub)] in metres"""
    from bytemap import Map
    from checkcar import sections, world
    from anatomy import joints
    f, v, g = sections(folder/"sdk_addons"/f"{car}.zft"); m = Map(car, v, g); names, at = [n for n, _ in joints(m)], world(m); wide = list(tyre_shapes(f))
    more = shared_metres(Body(zlib.decompressobj().decompress((folder/"startup.deflate").read_bytes()), [car]), car)
    h, hv, hg = sections(folder/"sdk_addons"/f"{car}_hi.zft"); body = body_points(h, Map(car+"_hi", hv, hg)); rows = []
    for wheel, axle in (("wheel_lf", "front"), ("wheel_lr", "rear")):
        hub = at[names.index(wheel)]; _, width, across = min(wide, key=lambda x: np.linalg.norm(x[0]-hub)); get = lambda what: more.get((what, ""), 0)+more.get((what, axle), 0)
        out = abs(hub[0])+get("spacing")+(width+get("width"))/2-ROUND; far = np.linalg.norm(body[:, 1:]-hub[1:], axis=1); ring = (far > .34) & (far < .46) & (body[:, 2] > hub[2]+.1) & (body[:, 0]*hub[0] > 0)
        rows.append((wheel, out, float(np.abs(body[ring, 0]).max()), width+get("width"), 2*(abs(hub[0])+get("spacing")), across, float(hub[2])))
    return rows


def sizes(folder, car):
    """what the finished files say, for the car card (fidelity.py): figure -> mm"""
    from anatomy import joints
    from bytemap import Map
    from checkcar import sections, world
    f, v, g = sections(folder/"sdk_addons"/f"{car}.zft"); m = Map(car, v, g); at = dict(zip([n for n, _ in joints(m)], world(m)))
    h, hv, hg = sections(folder/"sdk_addons"/f"{car}_hi.zft"); body = body_points(h, Map(car+"_hi", hv, hg)); rows = measure(folder, car)
    wide = [2*r[2] for r in rows]          # over the arches: no mirrors in it
    return {"length_mm": np.ptp(body[:, 1]), "width_mm": max(wide), "wheelbase_mm": abs(at["wheel_lf"][1]-at["wheel_lr"][1]),
            "track_front_mm": rows[0][4], "track_rear_mm": rows[1][4], "tyre_width_front_mm": rows[0][3], "tyre_width_rear_mm": rows[1][3],
            "tyre_diameter_front_mm": rows[0][5], "tyre_diameter_rear_mm": rows[1][5], "height_mm": body[:, 2].max()-rows[0][6]+rows[0][5]/2}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    for wheel, tyre, arch, width, track, *_ in measure(Path(sys.argv[1]), sys.argv[2]):
        print(f"{wheel}: tyre ends {tyre:.3f} m from the middle, arch {arch:.3f}: {1000*(arch-tyre):.0f} mm inside; tyre {1000*width:.0f} mm wide, track {track:.3f} m")
