"""Blender side of the refine pass. Runs inside Blender, never imported by the tools.

    blender -b --factory-startup --python tools/blender_refine.py -- in.npz out.npz

Input: g{i}_tri (n,3,3) and g{i}_tag (n,) per group. Tags follow geometry.Model:
r > 0 bevels each closed box island by r, r < 0 bevels by |r| then applies a level-2
Catmull-Clark subdivision (soft cushions). Output: g{i}_tri, the refined triangles of
the tagged islands only. Untagged (0) triangles are left to the host.
"""
import sys

import bmesh
import bpy
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
src, dst = args
data = np.load(src)
groups = sorted({k.split("_")[0] for k in data.files})


def triangles(bm):
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.index_update()
    co = np.array([v.co[:] for v in bm.verts], dtype=float).reshape(-1, 3)
    faces = np.array([[v.index for v in f.verts] for f in bm.faces], dtype=np.int64).reshape(-1, 3)
    return co[faces]


def islands(bm):
    seen, out = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, part = [f], []
        seen.add(f.index)
        while stack:
            g = stack.pop()
            part.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        stack.append(h)
        out.append(part)
    return out


def bevel(tri, radius):
    """tri: one tag's triangles. Returns refined triangles."""
    bm = bmesh.new()
    verts = [bm.verts.new(p) for p in tri.reshape(-1, 3)]
    for i in range(len(tri)):
        try:
            bm.faces.new(verts[3*i:3*i+3])
        except ValueError:
            pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    bmesh.ops.join_triangles(bm, faces=bm.faces[:], angle_face_threshold=0.01,
                             angle_shape_threshold=3.14159, cmp_seam=False, cmp_sharp=False,
                             cmp_uvs=False, cmp_vcols=False, cmp_materials=False)
    bm.faces.index_update()
    r = abs(radius)
    # Soft cushions get one chamfer; the subdivision rounds it.
    segments = 1 if radius < 0 else 3 if r >= .006 else 2 if r >= .002 else 1
    for part in islands(bm):
        edges = list({e for f in part for e in f.edges})
        verts = list({v for e in edges for v in e.verts})
        if any(len(e.link_faces) != 2 for e in edges):
            continue  # not a closed box; leave it as is
        bmesh.ops.bevel(bm, geom=verts + edges, offset=r, offset_type="OFFSET",
                        segments=segments, profile=.5, affect="EDGES", clamp_overlap=True)
        bm.faces.index_update()
    if radius < 0:
        mesh = bpy.data.meshes.new("soft")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new("soft", mesh)
        bpy.context.scene.collection.objects.link(obj)
        mod = obj.modifiers.new("subsurf", "SUBSURF")
        mod.levels = 2
        mod.boundary_smooth = "PRESERVE_CORNERS"
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        bm = bmesh.new()
        bm.from_mesh(evaluated.to_mesh())
        evaluated.to_mesh_clear()
        bpy.data.objects.remove(obj)
        bpy.data.meshes.remove(mesh)
    out = triangles(bm)
    bm.free()
    return out


result = {}
for g in groups:
    tri, tag = data[g + "_tri"], data[g + "_tag"]
    pieces = [bevel(tri[tag == r], float(r)) for r in sorted(set(tag.tolist())) if r != 0]
    result[g + "_tri"] = np.concatenate(pieces) if pieces else np.zeros((0, 3, 3))
np.savez(dst, **result)
print("refined", len(groups), "groups")
