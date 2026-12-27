"""Turns a car model in the agreed layout into a Vehicle Forge project. kit/vfs-port/tools/lab/newcar.sh runs it and the whole chain behind it.
  newcar.py DIR           reads DIR/car.toml and the model it names, checks both, writes DIR/build.vehicle
  newcar.py DIR --lamps SET   after the build: writes the options that light its lenses

Model: glTF (.glb) in metres; in Blender the nose looks along +Y, the right side is +X. Objects by name (origin = place, only what is marked * must exist):
  body*                  everything that does not move
  door_l door_r          doors (window_l and window_r move with them); door_lr door_rr: rear doors, if the donor has them; bonnet: lid over the engine; boot: lid over the luggage. Several objects: body.001 and so on
  hinge_door_l ...       empty for each of them: its place and its own up axis (Blender: blue) are the hinge line; which way it opens is worked out
  windscreen windscreen_r window_l window_r   glass that can break: one object, one material glass ..., one roughly flat pane each; other panes by the
                         donor's joint name (window_lr, window_quarter_lf, ...; glass.py DONOR lists them). Any other glass belongs to body and can't break
  wheel_lf* wheel_rf* wheel_lr* wheel_rr*   empties at the hubs; the game's own wheels appear there
  seat_l seat_r          empties where the stock car's seat joints are relative to its cushions (testbody.py puts them there)
  steeringwheel          the wheel, flat in its own plane, own up axis towards the driver; also moves hands and first person camera
  pedal_brake pedal_gas  empties at the pads; storage: empty on the floor in the middle of the luggage space (the donor's joint cargo_volume)
  dial_print dial_film   the donor's two dial surfaces, written by dials.py: place them together on the dashboard; without them the dials stay dark
  headlight_l headlight_hi_l drlight_lf taillight_l brakelight_l reversinglight_l indicator_lf indicator_lr and _r   lamp lenses, one object each
Materials by name: pNN ... = the donor's part number NN (findings/MAT-004), no texture; glass ... = glass; lamp ... = lens; any other name keeps its own colours and textures."""
import json, re, sys, tomllib
from collections import Counter
from pathlib import Path

import numpy as np

from locations import DONORS
import mods
from meta import Body, joaat, startup

ROLES = {"headlight_hi": "high", "headlight": "low", "drlight": "daytime", "taillight": "tail", "brakelight": "brake", "reversinglight": "reverse", "indicator_f": "front", "indicator_r": "rear"}
GLOW = {"low": ([1, .96, .88], 40), "high": ([1, .96, .88], 40), "daytime": ([1, .96, .88], 20), "tail": ([1, .04, .03], 20), "brake": ([1, .04, .03], 40),
        "reverse": ([1, 1, 1], 30), "front": ([1, .45, .03], 40), "rear": ([1, .45, .03], 40)}
PANELS = {"door_l": "door_left", "door_r": "door_right", "door_lr": "door_left_rear", "door_rr": "door_right_rear", "bonnet": "hood", "boot": "trunk"}
KEEP = {"Chassis"}                                     # the look's own body is replaced, not left out
PROPS = ("interior_props", "boot_options")             # loose things in the donor's cabin and trunk
PEDAL = {"vitello": (0, .12, -.05)}                    # from a pad to the donor's pedal joint
bad = []


def role(name):
    m = re.fullmatch(r"(headlight_hi|headlight|drlight|taillight|brakelight|reversinglight|indicator)_([lr])([fr]?)(\.\d+)?", name)
    return m and ROLES[m[1]+("_"+m[3] if m[1] == "indicator" else "")]


def complain(text):
    bad.append(text); print("FAIL", text)


def groups(donor):
    """slots of the donor's look that bring a mesh of their own (kits, exhausts, wings): they would hang on the new body. Also its livery, a picture laid out for
    the donor's surfaces"""
    parts, specs, looks = mods.tables([donor], Body(startup(), [donor])); by = {p["name"]: p for p in parts}
    mine = next(s for s in specs if s["vehicleType"] == donor); worn = {x for p in looks if p["Spec"] == mine["name"] for x in p["defaultMods"]}
    key = lambda s: s if re.fullmatch("[0-9a-f]{8}", s) else "%08x" % joaat(s)
    from late_vehicle_package import directory
    from startup_family import component_choices
    known = {"%08x" % k for k in component_choices(startup(), directory(startup()))}; own = {key(by[x]["slot"]) for x in worn if x in by and by[x]["7e5d1612"] and by[x]["slot"] not in KEEP}
    own |= {k for k in [key("LIVERY")] if k in known and any(by[x]["slot"] == "LIVERY" for x in worn if x in by)}
    if own-known:   # the mule's "windows": in one of its looks only, not in the one the compiler takes
        print("not left out, no look chooses from it:", " ".join(sorted(own-known)))
    return sorted("group:"+k for k in own & known)


def turned(m):
    a = m[:3, 1]; return a/np.linalg.norm(a)


def project(d):
    import glb_geometry
    from light_assignments import fingerprint
    from vehicle_lighting import array
    from vehicle_scene import affine, compose
    car = tomllib.loads((d/"car.toml").read_text()); donor = car["donor"]; src = d/car.get("body", "body.glb"); doc, blob = glb_geometry.read_geometry_source(src)
    if not re.fullmatch("[a-z][a-z0-9_]{6,30}", car["model"]):
        complain("model: 7 to 31 small letters and digits, a letter first")
    M, names = {}, [n.get("name", "") for n in doc["nodes"]]
    def visit(i, m):
        M[i] = np.asarray(compose(m, affine(doc["nodes"][i])))
        for c in doc["nodes"][i].get("children", []):
            visit(c, M[i])
    for i in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(i, affine({}))
    at = {n: M[names.index(n)] for n in names if names.count(n) == 1 and names.index(n) in M}
    place = lambda n: at[n][:3, 3].tolist()
    having = lambda n: [x for x in at if (x == n or re.fullmatch(re.escape(n)+r"\.\d+", x)) and "mesh" in doc["nodes"][names.index(x)]]
    for n in ("body", "wheel_lf", "wheel_rf", "wheel_lr", "wheel_rr"):
        if n not in at:
            complain(f"object {n} is missing or there twice")
    for n, k in Counter(names).items():
        if k > 1:
            complain(f"{k} objects are called {n}")
    if bad:
        return None
    if at["wheel_lf"][2, 3] > at["wheel_lr"][2, 3]:
        complain("the front wheels are behind the rear wheels: in Blender the nose must look along +Y")
    if at["wheel_lf"][0, 3] > at["wheel_rf"][0, 3]:
        complain("the left wheels are on the right: in Blender the right side is +X")

    def points(n):
        i = names.index(n); v = np.concatenate([array(doc, blob, p["attributes"]["POSITION"]).reshape(-1, 3) for p in doc["meshes"][doc["nodes"][i]["mesh"]]["primitives"]])
        return v@M[i][:3, :3].T+M[i][:3, 3]
    # surfaces
    native, override = {}, {}
    for m in doc["materials"]:
        n = m.get("name", ""); textured = any(k.endswith("Texture") for k in (*m, *m.get("pbrMetallicRoughness", {})))
        if part := re.match(r"p(\d+)\b", n):
            if textured:
                complain(f"material {n}: a part number takes no texture; rename it or remove the texture")
            native[n] = int(part[1])
        elif n.startswith("glass"):
            override[n] = "glass"
        elif n.startswith("lamp dial"):
            override[n] = "light"                      # else a dial could be taken for a head or tail lamp
        elif n.startswith("lamp") and not any(m.get("emissiveFactor", [0])):
            complain(f"material {n}: a lens needs an emission colour")
    paint = [n for n, p in native.items() if p in (0, 1, 5, 59, 60, 61, 62)]
    print("paint:", ", ".join(paint) or "none: the car can't be resprayed (paint is p0, p1, p5, p59 to p62)")
    # glass
    from reference_data import reference
    skeleton = {b["name"] for b in reference(donor+"_hi.zft")[1]["drawable"]["skeleton"]}; windows = {}
    for n in at:
        joint = {"window_l": "window_lf", "window_r": "window_rf"}.get(n, n)
        if (n.startswith("window_") or n in ("windscreen", "windscreen_r")) and "mesh" in doc["nodes"][names.index(n)]:
            used = {doc["materials"][q["material"]].get("name", "") for q in doc["meshes"][doc["nodes"][names.index(n)]["mesh"]]["primitives"]}
            if joint not in skeleton:
                complain(f"{n}: {donor} has no joint {joint}; make it part of body or of a door")
            elif len(used) != 1 or not next(iter(used)).startswith("glass"):
                complain(f"{n}: a window has exactly one material, named glass ...")
            else:
                windows[joint] = [n]
    # moving parts
    panels, hinges = {}, {}
    for n, r in PANELS.items():
        own = having(n)
        if not own:
            print(f"note: no {n}: that part of the car will not open"); continue
        panels[r] = [dict(node=x) for x in own]
        if "hinge_"+n not in at:
            print(f"note: no hinge_{n}: it turns about the donor's hinge"); continue
        h = at["hinge_"+n]; axis, pivot = turned(h), h[:3, 3]; arm = points(n).mean(0)-pivot; move = np.cross(axis, arm)
        gain = move[1]
        if n.startswith("door"):   # away from the car: sideways, for the rear doors of a van backwards (they lie across the car)
            across = np.ptp(points(n), 0)[0] > np.ptp(points(n), 0)[2]; gain += move[2] if across else move[0]*np.sign(arm[0]+pivot[0])
        if abs(gain) < .05*np.linalg.norm(arm):
            complain(f"hinge_{n}: turning about its up axis neither lifts {n} nor swings it out; turn the empty")
        hinges[r] = dict(pivot=pivot.tolist(), axis=(axis*np.sign(gain)).tolist())
        if angle := car.get("angles", {}).get(n):
            hinges[r]["angle"] = np.radians(angle) if angle > 3 else angle
    c = dict(donor=donor, orientation=[0, 0, 0, 1], import_mode="manual", uniform_fit=True, wheel_source="native", material_overrides=override,
             wheels={k: dict(node="wheel_"+k, point=[0, 0, 0]) for k in ("lf", "rf", "lr", "rr")})
    if panels:
        c["panels"] = panels
    if hinges:
        c["door_hinges"] = hinges
    if windows:
        c["own_windows"] = windows
    # driver
    seats = {s: dict(position=place("seat_"+s[0]), yaw=0, confidence="object of the model") for s in ("left", "right") if "seat_"+s[0] in at}
    if seats:
        c.update(seat_preview=seats, interior_follows_driver=True)
    if "steeringwheel" in at:
        c.update(steering_target=place("steeringwheel"), steering_normal=turned(at["steeringwheel"]).tolist())
    c["apply_seat_anchors"] = bool(seats or "steeringwheel" in at)
    pedals = {n: (np.array(place("pedal_"+n))+PEDAL.get(donor, (0, .12, -.05))).tolist() for n in ("brake", "gas") if "pedal_"+n in at}
    if pedals:
        c["pedal_targets"] = pedals
    if "storage" in at:
        c["storage_target"] = place("storage")
    # lamps
    changes = {}
    for n in at:
        r = role(n)
        if r and "mesh" in doc["nodes"][names.index(n)]:
            i = names.index(n); prims = doc["meshes"][doc["nodes"][i]["mesh"]]["primitives"]
            if len(prims) != 1 or not doc["materials"][prims[0]["material"]].get("name", "").startswith("lamp"):
                complain(f"{n}: a lens has exactly one material, named lamp ..."); continue
            changes[f"{i}:0"] = dict(role=r, color=GLOW[r][0], strength=GLOW[r][1], mask="Source emission" if "emissiveTexture" in doc["materials"][prims[0]["material"]] else "Solid")
    if changes:
        c["lighting"] = dict(version=1, source=fingerprint(doc, blob), changes=changes)
    far, was, now = far_sizes(doc, [(i, M[i]) for i in M if "mesh" in doc["nodes"][i]], lambda m: array(doc, blob, m), set(changes))
    if far:
        c["far_coarse"] = far
    print(f"far-away file: about {now:,} vertices"+(f" (without thinning {was:,})" if far else "")+("" if now <= FAR_MOST else f"; more than {FAR_MOST:,}, the most a stock car has: thin the model's largest pieces"))
    fit = dict(native_parts=native, private_handling_info=True, handling_overrides=car.get("handling", {}), omit_visuals=[*groups(donor), *PROPS])
    if donor not in ("phoenix", "deviant"):          # there the compiler scales the brakes and turns the right rims in the files instead
        fit["wheel_table"] = True
    p = dict(schema=1, source=src.name, model=car["model"], name=car["name"], modelName=car["name"], variant=str(car.get("variant", "")), manufacturer=car.get("make", ""), modelYear=str(car.get("year", "")),
             category=car.get("category", "Super"), version=car.get("version", "0.1.0"), template=donor, author=car.get("author", ""), license=car.get("license", "private"), description="", config=c, fit=fit)
    wb = lambda a: abs(a["wheel_lf"][2, 3]-a["wheel_lr"][2, 3])
    w = {m["bone"][6:]: m["centre"] for m in reference(donor+"_hi.zft")[1]["wheel_mounts"]}; size = (w["lf"][1]-w["lr"][1])/wb(at)
    print(f"size: wheelbase {wb(at):.3f} m, donor {w['lf'][1]-w['lr'][1]:.3f}: the body is scaled by {size:.3f}"+("" if abs(size-1) < .02 else "; choose a closer donor for a true size"))
    import stations
    table = stations.catalogue(donor)[1]; lit = lambda k, s: any(joaat(f"{k}_{x}") in table for x in (s, "m", s[0]+"m"))
    dark = [n for n in at if role(n) and not any(lit(k, n.rpartition("_")[2]) for k in (n.rpartition("_")[0], *(k for k, v in STAND_IN.items() if n.rpartition("_")[0] in v and f"{k}_{n.rpartition('_')[2]}" not in at)))]
    if dark:
        print(f"always lit: {', '.join(dark)}: {donor} has no such lamp; make them plain glass or choose another donor")
    print("part groups left out:", " ".join(fit["omit_visuals"])); print("lamps:", dict(Counter(x["role"] for x in changes.values())), "| moving:", " ".join(panels), "| part numbers:", dict(Counter(native.values())))
    outside(doc, blob, donor); luggage(doc, blob, donor)
    return p


FAR_MOST = 15_000       # vertices of the file for 60 m and more; the largest stock cars stay below (vicerpf 0.15), the 13 measured here have up to 4,200


def far_sizes(doc, nodes, read, lamps, most=13_000):
    """{object: metres per vertex} for the far-away file, so that it stays light, and its vertices before and after. The compiler joins what lies in one cell of 8 cm;
    here objects get larger cells, the cabin and what hides under a lid first, always where most is saved. Lenses get cells of 2 cm.
    The compiler cuts at joints and materials as well: 24,019 real vertices for 14,181 cells on one car, 13,678 for 9,163 on another, hence 1.7."""
    steps, count = (.08, .11, .16, .22, .3), {}
    for i, m in nodes:
        n = doc["nodes"][i]; row = count.setdefault(n.get("name", ""), np.zeros(len(steps)))
        for k, p in enumerate(doc["meshes"][n["mesh"]]["primitives"]):
            v = np.asarray(read(p["attributes"]["POSITION"])).reshape(-1, 3)@m[:3, :3].T+m[:3, 3]; f = np.asarray(read(p["indices"])).reshape(-1, 3) if "indices" in p else np.arange(len(v)).reshape(-1, 3)
            for g, size in enumerate(steps):
                if f"{i}:{k}" in lamps:
                    row[g] += len(np.unique(np.round(v/.02).astype(np.int64), axis=0)); continue
                _, cell = np.unique(np.round(v/size).astype(np.int64), axis=0, return_inverse=True); t = cell.reshape(-1)[f]
                t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; row[g] += len(np.unique(t))
    at = dict.fromkeys(count, 0); total = lambda: int(1.7*sum(count[n][g] for n, g in at.items())); was = total(); inside = ("chassis", "interior", "engine", "seat", "misc")
    for most_g, group in ((4, [n for n in at if n.startswith(inside)]), (2, list(at)), (4, list(at))):
        while total() > most:
            gain, n = max(((count[n][at[n]]-count[n][at[n]+1], n) for n in group if at[n] < most_g), default=(0, ""))
            if gain <= 0:
                break
            at[n] += 1
    return {n: steps[g] for n, g in at.items() if g}, was, total()


def fitted(doc, blob, donor):
    """{object: its vertices}, {object: its triangles as vertex numbers}, {object: its place}, in the car's axes (right, ahead, up), after the compiler's fit to the donor's wheels"""
    from reference_data import reference
    from vehicle_lighting import array
    from vehicle_scene import affine, compose
    at, mesh, faces = {}, {}, {}
    def visit(i, m):
        m = np.asarray(compose(m, affine(doc["nodes"][i]))); n = doc["nodes"][i]; at[n.get("name", "")] = m[:3, 3]
        if "mesh" in n:
            name, parts = n.get("name", "").split(".")[0], doc["meshes"][n["mesh"]]["primitives"]; v = [array(doc, blob, p["attributes"]["POSITION"]).reshape(-1, 3) for p in parts]
            first = np.cumsum([0]+[len(x) for x in v]); mesh[name] = np.concatenate(v)@m[:3, :3].T+m[:3, 3]
            faces[name] = np.concatenate([(array(doc, blob, p["indices"]).reshape(-1) if "indices" in p else np.arange(len(x))).reshape(-1, 3).astype(int)+k for p, x, k in zip(parts, v, first)])
        for c in n.get("children", []):
            visit(c, m)
    for i in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(i, affine({}))
    hub = {m["bone"][6:]: np.array(m["centre"])[[0, 2, 1]]*[1, 1, -1] for m in reference(donor+"_hi.zft")[1]["wheel_mounts"]}; own = {k: at["wheel_"+k] for k in hub}
    size = sum(hub[k][2]*s for k, s in zip(("lf", "rf", "lr", "rr"), (1, 1, -1, -1)))/sum(own[k][2]*s for k, s in zip(("lf", "rf", "lr", "rr"), (1, 1, -1, -1)))
    move = np.mean([hub[k]-size*own[k] for k in hub], 0)
    turn = lambda v: (v*size+move)[..., [0, 2, 1]]*[1, -1, 1]
    return {n: turn(v) for n, v in mesh.items()}, faces, {n: turn(v) for n, v in at.items()}


def placed(doc, blob, donor):
    return fitted(doc, blob, donor)[0]


def trunk_floor(where, donor):
    """the option of patchset.py that lowers the donor's trunk floor to the car's own luggage space, or nothing. Things in the trunk hang on the joints below `storage`; what lies
    under the floor of the collision body, which stays the donor's, is not offered (DOO-005), nor what the wall behind the lid's edge hides, so its top goes down as well. On six stock cars this floor lies 1 to 7 cm around the joint body_storage."""
    from reference_data import reference
    J = {b["name"]: np.array(b["pivot"]) for b in reference(donor+"_hi.zft")[1]["drawable"]["skeleton"]}
    if "storage" not in where or not {"cargo_volume", "body_storage"} <= set(J):
        return ""
    step = where["storage"]-J["cargo_volume"]; old = J["body_storage"]; new = old+step
    if step[2] > -.02:
        return ""
    if abs(step[1]) > .5:
        print(f"note: storage lies {abs(step[1]):.2f} m from the donor's: look into the open trunk in game, the floor of the collision body may cover things")
    y = [x[1] for x in (old, new, J["cargo_volume"], where["storage"])]; print(f"trunk floor lowered by {-step[2]:.2f} m")
    out = np.sign(old[1]); wall = sorted((old[1]-.07*out, old[1]+.19*out))   # towards the end of the car: the wall one looks over; if it stays up, a deep trunk looks empty (E064)
    return (f"lift -0.65,0.65,{min(y)-.4:.3f},{max(y)+.4:.3f},{old[2]-.04:.3f},{old[2]+.03:.3f} 0,0,{step[2]:.3f} -- "
            f"lift -0.75,0.75,{wall[0]:.3f},{wall[1]:.3f},{old[2]+.05:.3f},{old[2]+.27:.3f} 0,0,{step[2]:.3f}")


def outside(doc, blob, donor):
    """how much of the body lies outside the donor's damage cage: such places don't dent with the car (E029: a roof 15 to 25 cm outside stayed whole and in place)"""
    from bytemap import Map
    from damage_lattice import Lattice
    from fit import load, panel_miss
    m = load(DONORS/f"{donor}.zft")[""]
    if m.ptr(0xa0) is None:
        return print("damage cage: the donor has none, the car can't dent")
    where = placed(doc, blob, donor)
    for n, joint in (("bonnet", "bonnet"), ("boot", "boot"), ("door_l", "door_dside_f"), ("door_r", "door_pside_f"), ("door_lr", "door_dside_r"), ("door_rr", "door_pside_r")):
        far = panel_miss(m, joint, where[n][::len(where[n])//3000+1]) if n in where else None
        if far is not None and far > .05:
            complain(f"{n}: lies {100*far:.0f} cm outside the damage cage the donor has for this part, and the compiler refuses more than 5; bring it nearer to the donor's in height and shape, or choose another donor")
    lat = Lattice(m.fragment); rows = []; total = [0, 0]
    for n, v in where.items():
        if n.startswith("wheel_"):
            continue
        v = v[::len(v)//3000+1]                              # every so many vertices are enough for a share, and the check stays short
        miss = np.min([lat.locate_many(b, v)[1] for b in range(len(lat.owners))], 0); total[0] += (miss > .01).sum(); total[1] += len(v)
        if (miss > .01).mean() > .02:
            rows.append((miss.max(), f"{n} {100*(miss > .01).mean():.0f} % up to {100*miss.max():.0f} cm"))
    print(f"outside the donor's damage cage: {100*total[0]/total[1]:.1f} % of the body"+("; "+", ".join(r for _, r in sorted(rows, reverse=True)[:8]) if rows else "")+("; choose a donor nearer in shape, or accept that these places don't dent" if total[0] > .03*total[1] else ""))


def luggage(doc, blob, donor):
    """a car without a place of its own for luggage keeps the donor's: the game puts things there also under a shut lid or a closed shell, and they come out of a lower body (E072)"""
    from reference_data import reference
    J = {b["name"]: np.array(b["pivot"]) for b in reference(donor+"_hi.zft")[1]["drawable"]["skeleton"]}; verts, faces, where = fitted(doc, blob, donor)
    if "cargo_volume" not in J:
        return
    p = where.get("storage", J["cargo_volume"]); t = np.concatenate([v[faces[n]] for n, v in verts.items() if n.split("_")[0] in ("body", "boot", "bonnet")])
    m = t.mean(1); k = (abs(m[:, :2]-p[:2]) < [.35, .25]).all(1) & (m[:, 2] > p[2]-.3); room = np.percentile(m[k, 2], 95)-p[2] if k.any() else 9
    print(f"luggage: {'its own place' if 'storage' in where else 'the place of the donor'}, {100*room:.0f} cm below the body")
    if room < .25:
        print(f"CHECK luggage lies only {100*room:.0f} cm below the body and may come through it: put an empty `storage` {100*(.35-room):.0f} cm lower than {np.round(p, 2).tolist()} (right, ahead, up with the car in the game; with your line in, this check names the new distance)")


LENS = "5a693bbe", "03b27476"                           # the compiler's shader for lenses, the game's own for lamps (E027)
COMPILER = re.compile("(headlight(_hi)?|taillight|brakelight|reversinglight)_[lr]|indicator_[lr][fr]")   # lamp joints the compiler hangs lenses on; others stay on the shell
STAND_IN = {"brakelight": ["taillight"], "drlight": ["headlight"], "headlight_hi": ["headlight"], "taillight": ["brakelight"]}


def lamps(d, folder):
    """writes DIR/floor.txt (option of patchset.py, see trunk_floor), DIR/lenses.json (for edits.py lenses: long lenses lit as strips), DIR/joints.txt and DIR/lens.txt (options of patchset.py: lenses the compiler left on the shell go on the donor's own lamp joint; all lenses get the game's lamp shader) and DIR/points.txt (options of setfield.py:
    the glow points of each lamp of the donor on the lens of the same name, else on one of the same kind, as bulbs; none if there is no such lens)"""
    import glb_geometry, stations
    from anatomy import joints
    from checkcar import sections
    from bytemap import Map
    from lamppoints import addressed, evenly, halves, is_long, middle
    from reference_data import reference
    from vehicle_lighting import array
    from vehicle_scene import affine, compose
    car = tomllib.loads((d/"car.toml").read_text()); name, donor = car["model"], car["donor"]; doc, blob = glb_geometry.read_geometry_source(d/car.get("body", "body.glb"))
    verts, faces, where = fitted(doc, blob, donor); lens = {n: v for n, v in verts.items() if role(n)}; (d/"floor.txt").write_text(trunk_floor(where, donor)+"\n")
    corners = {n: verts[n][faces[n]] for n in lens}; strip = {n for n in lens if is_long(corners[n])}; rows = {}; BULB, STRIP = 0, 0x40000
    P, table = stations.catalogue(donor); room = len(stations.points(folder, name)[0]); known = {joaat(n): n for n in mods.joints().values()}; points, said, taken = [], [], {}; lit = []
    for h, _ in sorted(table.items(), key=lambda x: x[1]):
        lamp = known.get(h, "%08x" % h); kind, _, end = lamp.rpartition("_"); ends = [end] if end[:1] in ("l", "r") else ["l", "r"]
        if kind == "indicator" and ends in (["lm"], ["rm"]):          # a front indicator that the donor calls its middle one (Vitello)
            side = end[0]+"f"
            if joaat("indicator_"+side) not in table and P[table[h][0], 1] > .6*max(x[1] for x in P):
                ends = [side]
        use = next((u for k in (kind, *STAND_IN.get(kind, [])) if (u := [n for n in lens if n.rpartition("_")[0] == k and n.rpartition("_")[2][0] in {e[0] for e in ends} and (k != "indicator" or n.rpartition("_")[2] in ends)])), [])
        taken |= {u: lamp for u in use if u not in taken or lamp == u}; lit.append((lamp, use))
    beams = {u: halves(corners[u]) for lamp, use in lit if lamp.startswith("headlight_hi") for u in use if u.startswith("headlight_") and not u.startswith("headlight_hi") and u not in strip}
    first = 0
    for lamp, use in lit:                                             # long lenses as strips, a point every 10 mm; each other lens as one bulb that lights it all (E068)
        flag = STRIP if use and set(use) <= strip else BULB; parts = []
        for u in use:
            if flag:
                parts.append((corners[u] if taken[u] == lamp else None, evenly(corners[u])))     # a corner belongs to one lamp: a second lamp on the same lens shines from its points alone
            elif u in beams:
                parts.append(beams[u][0 if lamp.startswith("headlight_hi") else 1])
            else:
                parts.append((corners[u] if taken[u] == lamp else None, middle(corners[u])))
        count = sum(len(p) for _, p in parts); k = 0; points.append(f"{name}:lamp.{lamp}={first},{count},{flag}")
        said.append(f"{lamp} on {'+'.join(use)}, {count} {'points of a strip' if flag else 'bulb'+'s'*(count > 1)}" if use else f"{lamp} off")
        for surface, xyz in parts:
            if surface is not None:
                rows.setdefault(lamp, []).extend(addressed(surface, xyz, k, count))
            for p in xyz:
                points.append(f"{name}:object.coronaPositions[{first+k}]=({p[0]:.3f},{p[1]:.3f},{p[2]:.3f},{(k+.5)/count:.6g})"); k += 1
        first += count
    if first > room:
        raise SystemExit(f"the lamps need {first} glow points, the car's list has {room}: VF_LAMP_POINTS={name}:{first+100} newcar.sh ...")
    (d/"lenses.json").write_text(json.dumps(rows)); (d/"points.txt").write_text("\n".join(points)+"\n"); print("lamps:", ", ".join(said))
    have = {n for n, _ in joints(Map(name, *sections(Path(folder)/"sdk_addons"/f"{name}_hi.zft")[1:]))}; own = {n: n if n in have and COMPILER.fullmatch(n) else taken.get(n) for n in lens}
    box = lambda v: ",".join(f"{x:.3f}" for lo, hi in zip(v.min(0)-.01, v.max(0)+.01) for x in (lo, hi))
    (d/"joints.txt").write_text(" -- ".join(f"rebind chassis {j} of={LENS[0]} in={box(lens[n])}" for n, j in own.items() if j and j != n or j and not COMPILER.fullmatch(n))+"\n")
    on = sorted({j for j in own.values() if j}); print("lit as strips:", ", ".join(sorted(strip)) or "none")
    (d/"lens.txt").write_text(" -- ".join([f"shader {LENS[0]} {LENS[1]} {' '.join(on)}"]+[f"lamp {j} of={LENS[0]} part=11 u=.5 v=1" for j in on])+"\n")
    print("lenses hung on another joint:", ", ".join(f"{n} on {j}" for n, j in own.items() if j and j != n) or "none", "| lenses the donor has no lamp for, always lit:", ", ".join(n for n, j in own.items() if not j) or "none")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    d = Path(sys.argv[1])
    if "--lamps" in sys.argv:
        lamps(d, sys.argv[3]); sys.exit()
    p = project(d)
    if bad:
        raise SystemExit(f"{len(bad)} faults in the model or car.toml; nothing written")
    (d/"build.vehicle").write_text(json.dumps(p, indent=1)+"\n"); print("wrote", d/"build.vehicle")
