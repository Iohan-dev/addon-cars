"""Puts the stock Vitello's two dial surfaces into the fitted Furai, in a small black case behind the steering wheel.

  furai_dials.py DIR DIALS.glb     from the Forge clone, between furai_fit.py and the compiler; changes DIR/dyfurai.glb and .vehicle
DIALS.glb is written by vehicle-research/tools/dials.py; after the build patchset.py's step `dials vitello` ties the surfaces to the
game's own picture (needles, gear, speed). The mod's own display sat on its racing wheel, which the car no longer has.
"""
import json, struct, sys
from pathlib import Path

import numpy as np

sys.path[:0] = ["studio", "compiler", "research", ".", str(Path(__file__).parent)]
from furai_fit import faces_of, node, pieces, primitive, read_glb, with_faces, world, write_glb
from glb_geometry import rows
from light_assignments import fingerprint
from vehicle_lighting import array, islands

# Middle of the dials from the middle of the wheel: right, up, rear. Found by a search over place, size and tilt with rays from the
# first person camera: 95 % of the picture lies in the wheel's upper opening, 9 mm before the dashboard and clear of the wheel.
PLACE, SIZE, TILT = (0.0, 0.08, -0.095), 0.75, 20  # size: of the Vitello's 295 by 101 mm; tilt: top away from the driver, degrees
# The mod's steering column ends in a pipe at its own wheel's hub. The wheel hangs 12 cm lower now (furai_fit.py: STEER_SHIFT), so the
# pipe stands in the air and would go through the dials. Middle from the wheel's, and size.
PIPE = (0.001, 0.081, -0.068), (0.025, 0.057, 0.133)
RIM, BEHIND, DEPTH, EDGE = 0.007, 0.002, 0.045, 0.004  # case: wider than the dials all round, behind them, deep, bevelled


def case(width, height):
    """A box open to nothing: bevelled front, sides, back. Its own axes: right, up, rear; the dials lie in the plane 0."""
    rings = [(width/2+RIM-EDGE, height/2+RIM-EDGE, -BEHIND), (width/2+RIM, height/2+RIM, -BEHIND-EDGE), (width/2+RIM, height/2+RIM, -DEPTH)]
    ring = [np.array([(-w, -h, z), (w, -h, z), (w, h, z), (-w, h, z)]) for w, h, z in rings]
    quads = [ring[0]]+[np.array([a[k], b[k], b[(k+1) % 4], a[(k+1) % 4]]) for a, b in zip(ring, ring[1:]) for k in range(4)]+[ring[2][::-1]]
    normals = [np.cross(q[1]-q[0], q[2]-q[0]) for q in quads]
    return (np.concatenate(quads), np.concatenate([np.tile(n/np.linalg.norm(n), (4, 1)) for n in normals]),
            np.concatenate([np.array([[0, 1, 2], [0, 2, 3]])+4*k for k in range(len(quads))]))


def drop_pipe(doc, blob):
    """Leaves the pipe's triangles out. A pipe reshaped in Blender isn't recognised, and stays."""
    matrices = world(doc); wheel = matrices[doc["nodes"].index(node(doc, "steeringwheel"))][:3, 3]; i = doc["nodes"].index(node(doc, "chassis"))
    for j, prim, first, middle, size in pieces(doc, blob, matrices, i):
        if np.abs(middle-wheel-PIPE[0]).max() < .01 and np.abs(size-PIPE[1]).max() < .01:
            faces = faces_of(doc, blob, prim); part = islands(faces.reshape(-1))[first]
            doc["meshes"][doc["nodes"][i]["mesh"]]["primitives"][j] = with_faces(doc, blob, prim, faces[~np.isin(faces[:, 0], part)]); return
    print("note: the end of the old steering column wasn't recognised; it may go through the dials")


def main(folder, source):
    doc, rest = read_glb(folder/"dyfurai.glb")
    if any(n.get("name") == "dial_film" for n in doc["nodes"]):
        raise SystemExit("this Furai has its dials already")
    blob, (dials, other) = bytearray(rest[8:]), read_glb(source); other = other[8:]
    wheel = world(doc)[doc["nodes"].index(node(doc, "steeringwheel"))][:3, 3]
    drop_pipe(doc, blob); a = -np.radians(TILT); turn = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    parts = {n["name"]: dials["meshes"][n["mesh"]]["primitives"][0] for n in dials["nodes"] if n.get("name") in ("dial_print", "dial_film")}
    film = array(dials, other, parts["dial_film"]["attributes"]["POSITION"]); low, high = film.min(0), film.max(0); names = []

    def put(name, material, points, normals, uvs, faces):
        points = (points@turn.T+wheel+PLACE).astype("<f4"); normals = (normals@turn.T).astype("<f4")
        doc["meshes"].append(dict(name=name, primitives=[primitive(doc, blob, material, points, normals, uvs.astype("<f4"), faces.astype("<u4"))]))
        doc["scenes"][doc.get("scene", 0)]["nodes"].append(len(doc["nodes"])); doc["nodes"].append(dict(name=name, mesh=len(doc["meshes"])-1))

    for name, p in parts.items():
        m = dials["materials"][p["material"]]; image = dials["images"][dials["textures"][m["emissiveTexture"]["index"]]["source"]]
        v = dials["bufferViews"][image["bufferView"]]; o = v.get("byteOffset", 0); blob += bytes(-len(blob) % 4)
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(blob), byteLength=v["byteLength"])); blob += other[o:o+v["byteLength"]]
        doc["images"].append(image | dict(bufferView=len(doc["bufferViews"])-1)); doc["textures"].append(dict(source=len(doc["images"])-1))
        doc["materials"].append(m | dict(emissiveTexture=dict(index=len(doc["textures"])-1))); names.append(m["name"])
        read = lambda k: array(dials, other, p["attributes"][k]).astype(float)
        put(name, len(doc["materials"])-1, (read("POSITION")-(low+high)/2)*SIZE, read("NORMAL"), np.asarray(rows(dials, other, p["attributes"]["TEXCOORD_0"], "VEC2", (5126,))), array(dials, other, p["indices"]).reshape(-1, 3))
    vehicle = folder/"dyfurai.vehicle"; car = json.loads(vehicle.read_text()); config = car["config"]
    black = next(i for i, m in enumerate(doc["materials"]) if m["name"].startswith("vehicle_mesh black m31"))
    points, normals, faces = case(*(high-low)[:2]*SIZE); put("dial_case", black, points, normals, np.zeros((len(points), 2)), faces)
    blob += bytes(-len(blob) % 4); doc["buffers"][0]["byteLength"] = len(blob)
    write_glb(folder/"dyfurai.glb", doc, struct.pack("<I4s", len(blob), b"BIN\0")+bytes(blob))
    config["material_overrides"] = config.get("material_overrides", {}) | {n: "light" for n in names}  # else a dial could be taken for a lamp
    config["lighting"]["source"] = fingerprint(doc, blob)
    vehicle.write_text(json.dumps(car, indent=2)+"\n"); print("dials in", folder, "at", np.round(wheel+PLACE, 3).tolist())


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
