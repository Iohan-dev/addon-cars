"""Fit the converted Mazda Furai (dyfurai) to the stock Pegassi Vitello: native materials, seats,
steering, doors, lamp roles and handling. Run from the Forge clone (../../tools/blender/README.md):

  ../forge-venv/bin/python -I -B ../../tools/gta5/furai_fit.py prepare DIR   # once: the editable car
  ../forge-venv/bin/python -I -B ../../tools/gta5/furai_fit.py fit DIR       # before every build

prepare reads DIR/furai.source.glb (the converted car) and writes DIR/furai.edit.glb: cockpit mirrored
to left-hand drive, the game's own wheels and steering wheel in place of the Furai's, seats, steering
wheel and pedals as movable nodes. Blender opens that file and exports over it.
fit reads DIR/furai.edit.glb and DIR/dyfurai.import.vehicle (the importer's project) and writes
DIR/dyfurai.glb and DIR/dyfurai.vehicle. It finds things by name and place, not by number, because an
export from Blender renumbers them.
"""
import io, json, re, struct, sys
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image

sys.path[:0] = ["studio", "compiler", "research", ".", str(Path(__file__).parent)]
import nose_lid
import struts
import project
from light_assignments import fingerprint
from vehicle_lighting import array, islands
from vehicle_scene import affine, compose

DONOR = "vitello"
# Native parts of the donor's part table (vehicle-research/tools/partmap.py, CONTEXT.md stage 6d).
PAINT, BLACK = 0, 9
STOCK = "vehicle_mesh stockwheel p"  # + part number: the materials of the game's steering wheel
# (node, source texture) of each lamp surface, and each role's glow: colour, strength 0-100.
LAMPS = {("taillight_l", "dy_lg_r_on"): "tail", ("taillight_r", "dy_lg_r_on"): "tail",
         ("headlight_l", "dy_h_lg_on"): "low", ("headlight_r", "dy_h_lg_on"): "low",
         ("bodyshell", "dy_h_lg_on"): "daytime"}
# Metal parts at the rear whose colour the compiler takes for a tail lamp; a second candidate leaves the real right lens on the body.
NO_LAMPS = {("misc_c", "dy_mt_col")}
# The GTA V source has one tail channel: its bars centred above this height brake, the others stay tail.
BRAKE_HEIGHT = -0.10
# Strength 3 to 100 looks the same in game (night pictures, 22 Dec): the emission shader is capped.
GLOW = {"tail": ([1.0, 0.04, 0.03], 20), "brake": ([1.0, 0.04, 0.03], 40),
        "low": ([1.0, 0.96, 0.88], 40), "daytime": ([1.0, 0.96, 0.88], 20)}
# The donor's pedal joints, which the feet reach for, at the Furai's pedals, mirrored: pads at
# (-0.312, -0.304, -1.16) and (-0.226, -0.288, -1.16). The stock joint is the pedal's upper hinge,
# about 0.12 above and 0.05 ahead of its pad.
PEDALS = {"brake": [-0.312, -0.18, -1.21], "gas": [-0.25, -0.17, -1.21]}
# Butterfly doors as on the real car, swinging up and out on two pins: in the pillar at
# (-0.719, 0.013, -0.692) and in the roof. The line passes 6 cm from the pillar pin: through the pin
# itself the door would cut into the pillar and windscreen (Blender sweep: no contact from 8 degrees up,
# a graze below). The earlier line cleared from 3 degrees but ran 29 cm above the pin, so the open door
# hung in the air. Oriented source units.
DOORS = {"door_left": dict(pivot=[-0.121, 0.456, -0.524], axis=[-0.590, -0.405, -0.211]),
         "door_right": dict(pivot=[0.121, 0.456, -0.524], axis=[-0.590, 0.405, 0.211])}
# That hardware: centre and size of each piece on the left door; the right door mirrors it.
HINGE_PIECES = (([-0.5818, -0.0641, -0.8264], [0.292, 0.1577, 0.2938]),
                ([-0.0794, 0.3670, -0.4331], [0.020, 0.0197, 0.0173]),
                ([-0.1255, 0.3809, -0.3706], [0.1253, 0.0319, 0.1323]))
# The engine cover (misc_f) is one piece over a modelled engine. It takes the donor's joint of the rear
# lid, which is the hood (and engine) on the mid-engine Vitello. Hinged at the cabin as there, so the tail,
# where the player and the latch are, rises. The rear wing goes with it: the cover's tail would pass
# through a fixed wing between 3 and 10 degrees. The line lies at the roof's rear edge: one at the cover's own
# front edge would turn that edge into the rear window.
COVER = {"hood": dict(pivot=[0.0, 0.46, 0.06], axis=[-1.0, 0.0, 0.0])}
# The Vitello keeps its trunk in the nose. The Furai's is one closed, hollow shell there: nose_lid.py cuts
# a lid out of it. It turns on its own rear edge, at the height of the edge's lower, outer ends: the ends stay in place and the
# arched middle (up to 5 cm higher) dips under the nose behind it, 2 cm short of the windscreen. A line above the edge, as before,
# lifts the whole edge 3 to 6 cm off the body. Loot lies on the tub's floor.
TRUNK = {"trunk": dict(pivot=[0.0, 0.019, -1.474], axis=[1.0, 0.0, 0.0])}
STORAGE = [0.0, nose_lid.FLOOR+0.01, -1.66]
# Windows that can break, by the donor's joint of the same name. The doors' roof glass and the two small
# corner panes beside the windscreen stay whole: the donor has no window there.
PANES = ("windscreen", "windscreen_r", "window_lf", "window_rf")
# Metres per vertex in the far file (from about 60 m on): outer body, and engine, gearbox, suspension and cockpit.
FAR = {name: .11 for name in ("bodyshell", "misc_f", "wing")} | {
    name: .3 for name in ("engineblock", "misc_a", "misc_b", "misc_c", "misc_d", "suspension_lr", "suspension_rr", "chassis")}
# Seat anchor shift from the Furai's seat joints, in source units (Y up, Z rear): 0.05 forward because
# the race seat's lower back is closer to the hips than the stock pose expects, 0.05 down because the
# Vitello's pose sits taller (hat through the roof, road hidden in first person).
SEAT_SHIFT = (0.0, -0.05, -0.05)
# The first person camera hangs on the steering wheel (50 cm behind, 24 cm above), and the Furai's wheel is
# high under a low roof: the windscreen's upper frame hid the horizon. Swept with the camera following
# (diagnose/first_person.py): 0.08 down opens -5..+2 degrees, 0.12 -5..+6, 0.16 -2..+9. In metres.
LINE_OUT = .014                     # see day_lines, metres
STEER_SHIFT = (0.0, -0.12, 0.0)
# Vitello component groups that would put its own parts on the Furai: body kit, lids, exhaust and
# random props. Its rims (5fbd8e4d), tyres and brakes stay: the game turns those itself, while
# rims of our own on the wheel joints stood still or stuttered (the user's drive, 22 Dec).
VITELLO_PARTS = ("8cb81681", "473ddc0c", "5a4394ab", "e646752c", "b32aea33", "659da09b", "80116e55",
                 "b55e9119", "15c4ca9b", "32418394", "ac89920d", "4acff0eb", "fc3062ec")
# Real Furai (2008): ~450 hp 20B three-rotor, 675 kg, ~290 km/h, Le Mans prototype slicks and
# aero. Converted against stock 1.0.2.1 supers (handling_map.py, Forge patch 0006), not by
# physical units, which are unknown:
# - mass: Forge's floor; 675 kg is below every road car's range this donor was tested with.
# - torque: Emerus (Senna, the same ~660 hp/t as the Furai) stores 551 at 1374 kg, ratio 0.40.
# - gearbox speed: stock supers store ~0.26 per km/h of real top speed (Emerus 89.6 / 340).
# - brakes, steering, grip and downforce: Emerus-like race values. Engine inertia (0.165) is
#   already Forge's floor; the donor's four-speed ratios stay (a 6-speed needs new storage).
HANDLING = dict(fMass=1200, fEngineTorqueMultiplier=480, fGearboxMaxSpeed=76, fBrakeForce=0.55,
                fSteeringLock=0.67, fMaxDownforceScale=1.0, fRoadTractionPeak=2.6,
                fRoadTractionSliding=2.1)


def read_glb(path):
    b = path.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    return json.loads(b[20:20+n]), b[20+n:]


def write_glb(path, doc, rest):
    j = json.dumps(doc, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 12+8+len(j)+len(rest))
                     + struct.pack("<I4s", len(j), b"JSON") + j + rest)


def unique_materials(doc):
    """Forge maps native parts by material name, so duplicates get the material index."""
    counts = Counter(m.get("name", "") for m in doc["materials"])
    for i, m in enumerate(doc["materials"]):
        name = m.get("name", "").strip() or "material"
        if counts[m.get("name", "")] > 1:
            name = f"{name} m{i}"
        m["name"] = name


def node(doc, name):
    found = [n for n in doc["nodes"] if n.get("name") == name]
    if len(found) != 1:
        raise ValueError("expected one node " + name)
    return found[0]


def uncover_lamps(doc, rest):
    """The mod stacks one copy of the light strips per function, 0.1-2 mm apart, indicators outermost
    (measured on every strip face). GTA V hides an unlit copy; here it is a dark skin over the running
    and tail lights, so the indicator copies go. The glow maps' alpha (26 of 255) is GTA V's own
    lamp scale; full alpha keeps the map's brightness."""
    for name in ("indicator_lf", "indicator_rf", "indicator_lr", "indicator_rr"):
        node(doc, name).pop("mesh", None)
    blob = bytearray(rest[8:])
    images = {doc["textures"][m["emissiveTexture"]["index"]]["source"] for m in doc["materials"] if "emissiveTexture" in m}
    for i in sorted(images):
        image = doc["images"][i]
        view = doc["bufferViews"][image["bufferView"]]
        at = view.get("byteOffset", 0)
        with Image.open(io.BytesIO(bytes(blob[at:at+view["byteLength"]]))) as im:
            im = im.convert("RGBA")
        if im.getchannel("A").getextrema() == (255, 255):
            continue
        im.putalpha(255)
        out = io.BytesIO()
        im.save(out, "PNG")
        blob += bytes(-len(blob) % 4)
        image.update(bufferView=len(doc["bufferViews"]), mimeType="image/png")
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(blob), byteLength=len(out.getvalue())))
        blob += out.getvalue()
    blob += bytes(-len(blob) % 4)
    doc["buffers"][0]["byteLength"] = len(blob)
    return struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob)


def primitive(doc, blob, material, points, normals, uvs, faces, uvs2=None):
    """Append one glTF primitive's buffers to the binary chunk."""
    prim = dict(attributes={}, material=material)
    for name, data, kind, code, target in (("POSITION", points, "VEC3", 5126, 34962), ("NORMAL", normals, "VEC3", 5126, 34962),
                                           ("TEXCOORD_0", uvs, "VEC2", 5126, 34962), ("TEXCOORD_1", uvs2, "VEC2", 5126, 34962), (None, faces, "SCALAR", 5125, 34963)):
        if data is None:
            continue
        data = np.asarray(data, "<f4" if code == 5126 else "<u4")
        blob += bytes(-len(blob) % 4)
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(blob), byteLength=data.nbytes, target=target))
        blob += data.tobytes()
        accessor = dict(bufferView=len(doc["bufferViews"])-1, componentType=code, count=data.size if name is None else len(data), type=kind)
        if name == "POSITION":
            accessor.update(min=data.min(0).tolist(), max=data.max(0).tolist())
        doc["accessors"].append(accessor)
        if name:
            prim["attributes"][name] = len(doc["accessors"])-1
        else:
            prim["indices"] = len(doc["accessors"])-1
    return prim


def stock_steering_wheel(doc, rest, scale):
    """The donor's own steering wheel in place of the Furai's (the user's choice, 22 Dec): the driver's
    grip is made for it. Each of its materials keeps its line in the donor's part table. Its printed
    logo and button icons need donor textures the build cannot name, so the logo is plain trim."""
    from stock_part import rigid_part
    parts, bind = rigid_part("vitello_hi", "steeringwheel")
    wheel = node(doc, "steeringwheel")
    wheel.pop("children")  # its dials and gear digits
    blob = bytearray(rest[8:])
    prims = []
    for part, (points, normals, uvs, faces) in sorted(parts.items()):
        if part == 255:
            continue
        doc["materials"].append(dict(name=f"{STOCK}{44 if part == 203 else part}" + " logo"*(part == 203),
                                     pbrMetallicRoughness=dict(baseColorFactor=[.05, .05, .05, 1], metallicFactor=0, roughnessFactor=.6)))
        prims.append(primitive(doc, blob, len(doc["materials"])-1, to_source(points-bind[3, :3])/scale, to_source(normals),
                               uvs, faces.reshape(-1)))
    doc["meshes"].append(dict(name="steeringwheel", primitives=prims))
    wheel["mesh"] = len(doc["meshes"])-1
    doc["buffers"][0]["byteLength"] = len(blob)
    return struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob)


def to_source(v):
    """Native axes (X right, Y ahead, Z up) to glTF's (X right, Y up, Z back)."""
    return np.asarray(v)[:, [0, 2, 1]]*[1, 1, -1]


def left_hand_drive(doc, rest):
    """Mirror the cockpit (all of it is the chassis mesh; the shell around it is symmetric) about the
    middle of the car. Printed decals are flipped back inside their own piece of the texture."""
    blob = bytearray(rest[8:])
    def view(index):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        kind = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        size = np.dtype(kind).itemsize*width
        if v.get("byteStride", size) != size:
            raise ValueError("interleaved source buffer")
        return a, np.frombuffer(blob, kind, a["count"]*width, v.get("byteOffset", 0)+a.get("byteOffset", 0)).reshape(-1, width)
    done = set()
    for prim in doc["meshes"][node(doc, "chassis")["mesh"]]["primitives"]:
        attributes = prim["attributes"]
        if done & {prim["indices"], *attributes.values()}:
            raise ValueError("cockpit primitives share buffers")
        done |= {prim["indices"], *attributes.values()}
        a, points = view(attributes["POSITION"])
        faces = view(prim["indices"])[1].reshape(-1, 3)
        if doc["materials"][prim["material"]]["name"].startswith(("vehicle_badges", "vehicle_licenseplate", "vehicle_lightsemissive")):
            _, uv = view(attributes["TEXCOORD_0"])
            for piece in connected(faces, len(points)):
                x, t = points[piece, 0], uv[piece]
                axis = int(np.argmax(np.abs((x-x.mean())@(t-t.mean(0)))))
                uv[piece, axis] = t[:, axis].min()+t[:, axis].max()-t[:, axis]
        points[:, 0] *= -1
        a["min"], a["max"] = points.min(0).tolist(), points.max(0).tolist()
        view(attributes["NORMAL"])[1][:, 0] *= -1
        if "TANGENT" in attributes:
            view(attributes["TANGENT"])[1][:, [0, 3]] *= -1
        faces[:, [1, 2]] = faces[:, [2, 1]]
    return struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob)


def connected(faces, count):
    """Vertex index arrays of the pieces of a mesh."""
    label = np.arange(count)
    while True:
        low = label[faces].min(1)
        new = label.copy()
        np.minimum.at(new, faces.reshape(-1), np.repeat(low, 3))
        if (new == label).all():
            break
        label = new
    used = np.unique(faces)
    return [used[label[used] == i] for i in np.unique(label[used])]


def placement_scale(cfg):
    """Donor metres per source unit: Forge scales the car to the donor's wheelbase."""
    from reference_data import reference
    z = {k: w["point"][2] for k, w in cfg["wheels"].items()}
    y = {m["bone"][6:]: m["centre"][1] for m in reference(DONOR+"_hi.zft")[1]["wheel_mounts"]}
    return (y["lf"]+y["rf"]-y["lr"]-y["rr"])/(z["lr"]+z["rr"]-z["lf"]-z["rf"])


def world(doc):
    """World matrix of every node, by index."""
    out = {}
    def visit(i, m):
        out[i] = np.asarray(compose(m, affine(doc["nodes"][i])))
        for c in doc["nodes"][i].get("children", []):
            visit(c, out[i])
    for i in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(i, affine({}))
    return out


def pieces(doc, blob, matrices, i):
    """(primitive, first vertex, centre, size) of every connected piece of a node, in source space."""
    for j, prim in enumerate(doc["meshes"][doc["nodes"][i]["mesh"]]["primitives"]):
        points = array(doc, blob, prim["attributes"]["POSITION"]).reshape(-1, 3)
        points = (np.c_[points, np.ones(len(points))]@matrices[i].T)[:, :3]
        for first, ids in islands(array(doc, blob, prim["indices"]).reshape(-1)).items():
            lo, hi = points[ids].min(0), points[ids].max(0)
            yield j, prim, first, (lo+hi)/2, hi-lo


def lamp_edits(doc, blob, matrices):
    """Lighting edits (Forge Vehicle > Lighting format): each lamp surface's role and glow."""
    changes = {}
    for i in matrices:
        n = doc["nodes"][i]
        if "mesh" not in n or n["name"] not in {name for name, _ in {*LAMPS, *NO_LAMPS}}:
            continue
        for j, prim, first, centre, _ in pieces(doc, blob, matrices, i):
            texture = (doc["materials"][prim["material"]]["name"].split(" ")+[""])[1]
            role = LAMPS.get((n["name"], texture))
            if (n["name"], texture) in NO_LAMPS:
                changes[f"{i}:{j}:{first}"] = dict(role="ignore")
            if not role:
                continue
            if role == "tail" and centre[1] > BRAKE_HEIGHT:
                role = "brake"
            color, strength = GLOW[role]
            changes[f"{i}:{j}:{first}"] = dict(role=role, color=color, strength=strength, mask="Source emission")
    missing = set(GLOW)-{c["role"] for c in changes.values()}
    if missing:
        raise ValueError(f"no lamp surface left for {sorted(missing)}: their nodes or material names changed")
    return changes


def door_hardware(doc, blob, matrices, name, side):
    """Pieces of a door that stay on the body: see HINGE_PIECES. A reshaped piece swings with the door."""
    i = doc["nodes"].index(node(doc, name))
    found, seen = [], set()
    for j, _, first, centre, size in pieces(doc, blob, matrices, i):
        for k, (c, s) in enumerate(HINGE_PIECES):
            if np.abs(centre*[-side, 1, 1]-c).max() < .01 and np.abs(size-s).max() < .01:
                found.append(f"{i}:{j}:{first}")
                seen.add(k)
    if len(seen) < len(HINGE_PIECES):
        print(f"note: {name}: {len(HINGE_PIECES)-len(seen)} hinge piece(s) not recognised, they will swing with the door")
    return found


def prepare(out):
    cfg = json.loads((out/"dyfurai.import.vehicle").read_text())["config"]
    doc, rest = read_glb(out/"furai.source.glb")
    unique_materials(doc)
    rest = left_hand_drive(doc, rest)
    rest = uncover_lamps(doc, rest)
    rest = stock_steering_wheel(doc, rest, placement_scale(cfg))
    for corner in ("lf", "rf", "lr", "rr"):
        for part in ("wheel_", "hub_"):  # the game's rims come with hubs
            n = node(doc, part+corner)
            n.pop("mesh", None)
            for key in ("translation", "rotation"):  # an old half turn of the right wheels
                n.pop(key, None)
    # Anchors as places one can move: mirrored seat joints, the steering wheel's hub, the pedals.
    for name in ("steeringwheel", "seat_dside_f", "seat_pside_f"):
        n = node(doc, name)
        x, y, z = n["extras"].pop("pivot")
        n.pop("scale", None)
        n["translation"] = [-x, y, z]
    for name, place in PEDALS.items():
        node(doc, "chassis")["children"].append(len(doc["nodes"]))
        doc["nodes"].append(dict(name="pedal_"+name, translation=place))
    write_glb(out/"furai.edit.glb", doc, rest)
    print("wrote", out/"furai.edit.glb")


def faces_of(doc, blob, prim):
    a = doc["accessors"][prim["indices"]]
    v = doc["bufferViews"][a["bufferView"]]
    kind = {5121: "u1", 5123: "<u2", 5125: "<u4"}[a["componentType"]]
    return np.frombuffer(blob, kind, a["count"], v.get("byteOffset", 0)+a.get("byteOffset", 0)).reshape(-1, 3).astype("<u4")


def with_faces(doc, blob, prim, faces):
    """The primitive with other triangles of its own vertices."""
    blob += bytes(-len(blob) % 4)
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(blob), byteLength=faces.nbytes, target=34963))
    blob += faces.astype("<u4").tobytes()
    doc["accessors"].append(dict(bufferView=len(doc["bufferViews"])-1, componentType=5125, count=faces.size, type="SCALAR"))
    return dict(prim, indices=len(doc["accessors"])-1)


def breakable_panes(doc, rest):
    """One pane per window joint, because a window breaks only if it is one object with one material (GLA-002).
    The Furai's glass objects hold several panes and an inner skin. The pane itself keeps the name and loses its inner
    skin, which would stay whole when the pane breaks; everything else moves to an object NAME_rest."""
    blob = bytearray(rest[8:])
    matrices = world(doc)
    counts = {}
    for name in PANES:
        n = node(doc, name)
        i = doc["nodes"].index(n)
        prims = doc["meshes"][n["mesh"]]["primitives"]
        found = []  # (inner skin?, number of the primitive, faces, middle, vertices)
        for j, prim in enumerate(prims):
            faces = faces_of(doc, blob, prim)
            a = doc["accessors"][prim["attributes"]["POSITION"]]
            v = doc["bufferViews"][a["bufferView"]]
            points = np.frombuffer(blob, "<f4", a["count"]*3, v.get("byteOffset", 0)+a.get("byteOffset", 0)).reshape(-1, 3)
            points = points@matrices[i][:3, :3].T+matrices[i][:3, 3]
            label = np.arange(len(points))
            pieces = connected(faces, len(points))
            for k, piece in enumerate(pieces):
                label[piece] = k
            for k, piece in enumerate(pieces):
                found.append(("_inner" in doc["materials"][prim["material"]]["name"], j, faces[label[faces[:, 0]] == k], points[piece].mean(0), len(piece)))
        large = [f for f in found if not f[0] and f[4] >= 100]
        pane = min(large, key=lambda f: f[3][1]) if name in ("window_lf", "window_rf") else max(large, key=lambda f: f[4])
        skin = min((f for f in found if f[0]), key=lambda f: np.linalg.norm(f[3]-pane[3]), default=None)
        if skin is not None and np.linalg.norm(skin[3]-pane[3]) > .05:
            raise ValueError(f"{name}: no inner skin near the pane")
        others = [f for f in found if f is not pane and f is not skin]
        doc["meshes"].append(dict(name=name, primitives=[with_faces(doc, blob, prims[pane[1]], pane[2])]))
        n["mesh"] = len(doc["meshes"])-1
        if others:
            doc["meshes"].append(dict(name=name+"_rest", primitives=[
                with_faces(doc, blob, prims[j], np.concatenate([f[2] for f in others if f[1] == j])) for j in sorted({f[1] for f in others})]))
            extra = {k: v for k, v in n.items() if k in ("translation", "rotation", "scale", "matrix")}
            siblings = next((p["children"] for p in doc["nodes"] if i in p.get("children", [])), doc["scenes"][doc.get("scene", 0)]["nodes"])
            siblings.append(len(doc["nodes"]))
            doc["nodes"].append(dict(name=name+"_rest", mesh=len(doc["meshes"])-1, **extra))
        counts[name] = f"{len(pane[2])} of {sum(len(f[2]) for f in found)}"
    print("breakable panes, triangles:", counts)
    blob += bytes(-len(blob) % 4)
    doc["buffers"][0]["byteLength"] = len(blob)
    return struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob)


def trunk_lid(doc, rest):
    """The nose cut open (nose_lid.py). Its tub and lining are plain black."""
    blob = bytearray(rest[8:])
    doc["materials"].append(dict(name="vehicle_mesh trunk black",
                                 pbrMetallicRoughness=dict(baseColorFactor=[.02, .02, .02, 1], metallicFactor=0, roughnessFactor=.8)))
    body = node(doc, "bodyshell")
    if any(n.get("name") == "nose_lid" for n in doc["nodes"]):
        raise ValueError("the Blender file has a nose_lid of its own: not handled yet")
    counts = nose_lid.cut(doc, blob, world(doc)[doc["nodes"].index(body)], body, primitive, len(doc["materials"])-1)
    print("trunk lid:", counts, "triangles per surface")
    doc["buffers"][0]["byteLength"] = len(blob)
    return struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob)


def wing_struts(doc, rest):
    """The wing's struts, cut at the cover's height (struts.py)."""
    blob = bytearray(rest[8:])
    body = node(doc, "bodyshell")
    struts.split(doc, blob, world(doc)[doc["nodes"].index(body)], body, primitive)
    blob += bytes(-len(blob) % 4)
    doc["buffers"][0]["byteLength"] = len(blob)
    return struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob)


def day_lines(doc, rest):
    """Three lines run round the nose. The lowest is a day light, the middle one the indicator. Where they cross, the lowest dips 3 to 6 mm behind
    the indicator's dark backing: a gap of 3 cm in the light (E068, traced from the camera). There it comes out by LINE_OUT, so that it passes in front."""
    blob = bytearray(rest[8:]); body = node(doc, "bodyshell"); m = world(doc)[doc["nodes"].index(body)]
    prim = next(q for q in doc["meshes"][body["mesh"]]["primitives"] if doc["materials"][q["material"]]["name"].split(" ")[1:2] == ["dy_h_lg_on"])
    raw = array(doc, blob, prim["attributes"]["POSITION"]).reshape(-1, 3); points = raw@m[:3, :3].T+m[:3, 3]
    faces = array(doc, blob, prim["indices"]).reshape(-1, 3)
    lines = [ids for ids in map(np.asarray, map(sorted, islands(faces.reshape(-1)).values())) if points[ids][:, 2].max() < 0 and np.isin(faces[:, 0], ids).sum() > 9]
    low, middle, _ = sorted(lines, key=lambda ids: points[ids][:, 1].max()); new = points.copy(); moved = 0
    for sign in (-1, 1):
        a, b = (np.unique(ids[points[ids][:, 0]*sign > .3]) for ids in (middle, low))
        gap = np.linalg.norm(points[a][:, None, :2]-points[b][None, :, :2], axis=2); at = points[a[gap.min(1).argmin()]]
        if gap.min() < .01:
            far = np.linalg.norm(points[b]-at, axis=1); out = np.array([.2*sign, .3, -.93])      # outwards, up, ahead: the way the nose looks there
            new[b] += LINE_OUT*np.clip((.13-far)/.07, 0, 1)[:, None]*out; moved += (far < .13).sum()   # all of it for 6 cm to each side, then less
    print("day lines:", moved, "corners of the lowest line in front of the indicator")
    data = ((new-m[:3, 3])@np.linalg.inv(m[:3, :3]).T).astype("<f4"); blob += bytes(-len(blob) % 4)
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(blob), byteLength=data.nbytes, target=34962)); blob += data.tobytes()
    doc["accessors"].append(dict(bufferView=len(doc["bufferViews"])-1, componentType=5126, count=len(data), type="VEC3", min=data.min(0).tolist(), max=data.max(0).tolist()))
    prim["attributes"]["POSITION"] = len(doc["accessors"])-1; blob += bytes(-len(blob) % 4); doc["buffers"][0]["byteLength"] = len(blob)
    return struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob)


def lower_wheel(doc, scale):
    """The drawn wheel and, through its place, the hands' and the camera's target. Not in the Blender file."""
    wheel, before = node(doc, "steeringwheel"), world(doc)
    index = doc["nodes"].index(wheel)
    parent = next(i for i, n in enumerate(doc["nodes"]) if index in n.get("children", []))
    step = np.linalg.solve(before[parent][:3, :3], np.array(STEER_SHIFT)/scale)
    wheel["translation"] = (np.array(wheel.get("translation", [0, 0, 0]))+step).tolist()


def fit(out):
    p = json.loads((out/"dyfurai.import.vehicle").read_text())
    glb = out/"dyfurai.glb"
    doc, rest = read_glb(out/"furai.edit.glb")
    lower_wheel(doc, placement_scale(p["config"]))
    # Only a bump map and no colour, so white by glTF's rules: the dashboard's cloth, parts of the engine.
    for m in doc["materials"]:
        surface = m.get("pbrMetallicRoughness", {})
        if "normalTexture" in m and not surface.keys() & {"baseColorTexture", "baseColorFactor"}:
            m["pbrMetallicRoughness"] = surface | dict(baseColorFactor=[.03, .03, .03, 1], roughnessFactor=.85)
    write_glb(glb, doc, breakable_panes(doc, wing_struts(doc, trunk_lid(doc, day_lines(doc, rest)))))
    doc, blob = project.read_geometry_source(glb)
    matrices = world(doc)
    cfg = p["config"]
    place = lambda name: matrices[doc["nodes"].index(node(doc, name))][:3, 3]
    # Native parts replace the material's own maps, so only plain materials qualify
    # (two black ones keep their normal maps).
    used = {prim["material"] for i in matrices if "mesh" in doc["nodes"][i]
            for prim in doc["meshes"][doc["nodes"][i]["mesh"]]["primitives"]}
    native = {}
    for i in sorted(used):
        m = doc["materials"][i]
        name = m["name"]
        if any(k.endswith("Texture") for k in (*m, *m.get("pbrMetallicRoughness", {}))):
            continue
        if stock := re.match(re.escape(STOCK)+r"(\d+)", name):
            native[name] = int(stock[1])
        elif name.split(" m")[0].endswith(" black"):
            native[name] = BLACK
        elif name.startswith("vehicle_paint"):
            native[name] = PAINT
    p["name"] = p["modelName"] = "Furai"
    p["source"], p["template"], cfg["donor"] = glb.name, DONOR, DONOR
    p["fit"].update(native_parts=native, private_handling_info=True, handling_overrides=HANDLING, wheel_table=True,
                    omit_visuals=["group:"+g for g in VITELLO_PARTS])
    for key in ("brake_scale", "orient_right_wheels"):
        p["fit"].pop(key, None)
    cfg.pop("orient_right_wheels", None)
    cfg["wheel_source"] = "native"  # the donor's own wheels, sized by its wheel table
    cfg["seat_preview"] = {side: dict(position=(place(name)+SEAT_SHIFT).tolist(), yaw=0, confidence="Source seat joint")
                           for side, name in (("left", "seat_dside_f"), ("right", "seat_pside_f"))}
    cfg["apply_seat_anchors"] = True
    cfg["steering_target"] = place("steeringwheel").tolist()
    from reference_data import reference
    bind, = (b["bind_matrix"] for b in reference(DONOR+"_hi.zft")[1]["drawable"]["skeleton"] if b["name"] == "steeringwheel")
    turned = matrices[doc["nodes"].index(node(doc, "steeringwheel"))][:3, :3]
    cfg["steering_normal"] = (turned@to_source(np.reshape(bind, (4, 4))[1:2, :3])[0]).tolist()
    cfg["panels"] = {"door_left": [dict(node="door_dside_f"), dict(node="window_lf_rest")],
                     "door_right": [dict(node="door_pside_f"), dict(node="window_rf_rest")],
                     "hood": [dict(node="misc_f"), dict(node="wing"), dict(node="wing_struts")], "trunk": [dict(node="nose_lid")]}
    cfg["far_coarse"] = FAR
    cfg["own_windows"] = {name: [name] for name in PANES}
    cfg["door_hinges"] = {role: spec | dict(fixed_islands=door_hardware(doc, blob, matrices, name, side))
                          for (role, spec), name, side in zip(DOORS.items(), ("door_dside_f", "door_pside_f"), (-1, 1))} | COVER | TRUNK
    cfg["pedal_targets"] = {name: place("pedal_"+name).tolist() for name in PEDALS}
    cfg["storage_target"] = STORAGE
    cfg["interior_follows_driver"] = True
    cfg["lighting"] = dict(version=1, source=fingerprint(doc, blob), changes=lamp_edits(doc, blob, matrices))
    (out/"dyfurai.vehicle").write_text(json.dumps(p, indent=2) + "\n")
    print("native parts", dict(Counter(native.values())), "| seats", {k: np.round(v["position"], 3).tolist()
          for k, v in cfg["seat_preview"].items()}, "| steering", np.round(cfg["steering_target"], 3).tolist(),
          "| lamps", dict(Counter(c["role"] for c in cfg["lighting"]["changes"].values())),
          "| hinge pieces", [len(cfg["door_hinges"][d]["fixed_islands"]) for d in DOORS])


if __name__ == "__main__":
    dict(prepare=prepare, fit=fit)[sys.argv[1]](Path(sys.argv[2]))
