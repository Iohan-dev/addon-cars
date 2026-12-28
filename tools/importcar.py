"""Somebody's car model -> the two files newcar.py takes (body.glb, car.toml). See ../IMPORT.md.
  importcar.py look SOURCE DIR       SOURCE: .glb .gltf .blend .fbx .obj. Writes DIR/source.glb, six pictures in DIR/look and DIR/look.txt: what is in it, size, what is missing
  importcar.py propose DIR [DONOR]   writes DIR/map.toml: which piece becomes what, and how sure that is. Never overwrites one
  importcar.py heights DIR RIGHT     cuts lengthwise through the placed model, RIGHT metres from the middle: every 10 cm the heights of all surfaces, and whose. For seats, floor, sills
  importcar.py parts DIR OBJECT [MATERIAL]   the separate parts of a piece, largest first, with their middle: for `box` in map.toml
  importcar.py build DIR             DIR/map.toml -> DIR/body.glb, DIR/car.toml, six pictures in DIR/built, and what still has no decision
Blender opens the model without its scripts and without network. Coordinates in map.toml: right, ahead, up, in metres of the model as `[place]` leaves it."""
import json, re, shutil, struct, subprocess, sys, tomllib
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MOVING = ["door_l", "door_r", "door_lr", "door_rr", "bonnet", "boot"]
LENSES = ["headlight", "headlight_hi", "drlight", "taillight", "brakelight", "reversinglight", "indicator_f", "indicator_r"]
WHEELS = ["wheel_lf", "wheel_rf", "wheel_lr", "wheel_rr"]
# Name of an object in the source -> piece, read as small words ("BodyDoorL_01" is "body door l 01"). {s} becomes the side the piece lies on, {e} the end; "?" means: only a hint.
# First match counts. GTA V's own names come first, then what modellers write.
NAMES = [
    (r"^(bodyshell|chassis|engineblock)$|^(misc|extra|suspension|exhaust) \w+$", "body", .9), (r"^(hub|wheel) [lr][fr]\b", "wheel", .95),
    (r" (low|l[1-4]|lod ?\d?|col|shadow)$|lowlod| ng$|collision|dummy", "drop", .7),
    (r"^door [dp]side f", "door_{s}", .95), (r"^door [dp]side r", "door_{s}r", .95), (r"^window [lr]f", "window_{s}", .95), (r"^window [lr]r", "window_{s}r", .9),
    (r"\b(rear|back) (left |right |l |r )?door|door (rear|back)", "door_{s}r", .8), (r"\bdoors?\b", "door_{s}", .8),
    (r"(licen[sc]e|number) ?plate(?! ?(light|lamp))", "drop", .8), (r"\baxles?\b|drive ?shaft", "drop", .6),
    (r"steer(ing)? ?wheel(?! ?(well|arch))|^steer$|volant|steering ?(emblem|badge|logo)", "steeringwheel", .95), (r"wheel ?(well|arch|house)|fender|spare", "body", .8),
    (r"\bwheels?\b|\bt[iy]res?\b|\brims?\b|spokes?\b|brake ?(disc|disk|caliper|rotor|pad)", "wheel", .8),
    (r"wiper|gasket|\bseal", "body", .8), (r"rear ?(glass|window|windshield|screen)$|back ?(glass|window)|windscreen r$", "windscreen_r", .9), (r"windscreen|windshield|front ?glass", "windscreen", .9),
    (r"fog", "body", .6), (r"head ?(light|lamp)", "headlight_{s}", .9), (r"tail ?(light|lamp)|rear ?(light|lamp)", "taillight_{s}", .9), (r"(brake|stop) ?(light|lamp)", "brakelight_{s}", .9),
    (r"revers\w* ?(light|lamp)", "reversinglight_{s}", .9), (r"indicator|blinker|turn ?signal|signal ?light", "indicator_{s}{e}", .9), (r"daylight|\bdrl\b|daytime", "drlight_{s}f", .9),
    (r"^bonnet|\bhood\b|\bbonnet\b", "lid", .7), (r"^boot|\btrunk|tailgate|\bboot\b", "lid", .7)]
LIT = re.compile("(headlight|taillight|brakelight|reversinglight|indicator|drlight)_")
# Name of a material in the source -> name that newcar.py understands (part numbers: findings/MAT-004), and how sure
STUFF = [(r"script_rt_", "drop", .9), (r"licen[sc]e.?plate|number.?plate|^licen[sc]e$", "drop", .7), (r"vehglass|\bglass|window|windscreen|windshield", "glass", .9), (r"lightsemissive|light\b|lights\b|\blamp|\blens|emissive|\bled\b", "lamp", .8), (r"tire|tyre", "drop", .7), (r"^mirror", "p11 mirror", .7),
         (r"paint|car.?body|coachwork|body.?colou?r|carroceria", "p0 paint", .85), (r"chrome", "p11 chrome", .7), (r"rubber|gasket|seal\b", "p30 rubber", .7), (r"carbon", "keep", .6)]
GLOW = {"headlight": (1, .96, .9), "headlight_hi": (1, .96, .9), "drlight": (1, .96, .9), "reversinglight": (1, 1, 1), "taillight": (1, .05, .03), "brakelight": (1, .05, .03), "indicator": (1, .5, .05)}


class Glb:
    """A .glb as flat pieces: (object, material) with points in right/ahead/up, normals, UV, triangles."""
    def __init__(self, path):
        b = path.read_bytes(); n, = struct.unpack_from("<I", b, 12); self.doc = json.loads(b[20:20+n]); at = 20+n
        self.blob = b[at+8:at+8+struct.unpack_from("<I", b, at)[0]] if len(b) > at else b""
        self.places, self.pieces, self.turns = {}, [], {}
        for i in self.doc["scenes"][self.doc.get("scene", 0)]["nodes"]:
            self.visit(i, np.eye(4))

    def array(self, k):
        a = self.doc["accessors"][k]; w = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]; t = np.dtype({5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]])
        if "bufferView" not in a:
            return np.zeros((a["count"], w), t)
        v = self.doc["bufferViews"][a["bufferView"]]; step = v.get("byteStride", t.itemsize*w)
        raw = np.ndarray((a["count"], w), t, self.blob, v.get("byteOffset", 0)+a.get("byteOffset", 0), (step, t.itemsize))
        return raw/np.iinfo(t).max if a.get("normalized") else raw

    def visit(self, i, m):
        n = self.doc["nodes"][i]; own = np.eye(4)
        if "matrix" in n:
            own = np.array(n["matrix"], float).reshape(4, 4).T
        else:
            x, y, z, w = n.get("rotation", (0, 0, 0, 1)); s = np.array(n.get("scale", (1, 1, 1)), float)
            own[:3, :3] = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])*s
            own[:3, 3] = n.get("translation", (0, 0, 0))
        m = m@own; name = n.get("name", f"object{i}"); flip = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float); r = flip@m[:3, :3]
        joint = n.get("extras", {}).get("pivot", (0, 0, 0))      # gta5/convert.py keeps a joint's place here
        self.places[name] = flip@(m@[*joint, 1])[:3]; self.turns[name] = r[:, 1]/max(np.linalg.norm(r[:, 1]), 1e-9)
        for q in self.doc["meshes"][n["mesh"]]["primitives"] if "mesh" in n else ():
            if q.get("mode", 4) != 4:
                continue
            p = self.array(q["attributes"]["POSITION"]).astype(float)@r.T+flip@m[:3, 3]; at = q["attributes"]
            f = self.array(q["indices"]).reshape(-1, 3).astype(int) if "indices" in q else np.arange(len(p)).reshape(-1, 3)
            normal = self.array(at["NORMAL"]).astype(float)@np.linalg.inv(r) if "NORMAL" in at else np.zeros_like(p)
            if np.linalg.det(r) < 0:
                f = f[:, ::-1]
            uv = self.array(at["TEXCOORD_0"]).astype(float) if "TEXCOORD_0" in at else np.zeros((len(p), 2))
            k = q.get("material"); self.pieces.append(dict(node=name, material=self.doc["materials"][k].get("name", f"material{k}") if k is not None else "none", index=k, p=p, n=normal, uv=uv, f=f))
        for c in n.get("children", ()):
            self.visit(c, m)


def cage(blender_args, writable, readable):
    """Blender in a sandbox: no network, only the named folders, no scripts of the file."""
    cmd = ["bwrap", "--unshare-all", "--die-with-parent", "--ro-bind", "/usr", "/usr", "--ro-bind", "/etc", "/etc", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/bin", "/bin", "--proc", "/proc", "--dev", "/dev",
           "--tmpfs", "/tmp", "--setenv", "HOME", "/tmp"]
    for p in dict.fromkeys([HERE, *(q for q in (Path("/opt"),) if q.exists()), *readable]):
        cmd += ["--ro-bind", str(p), str(p)]
    for p in writable:
        cmd += ["--bind", str(p), str(p)]
    r = subprocess.run([*cmd, "blender", "-b", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1", "-P", str(HERE/"importlook.py"), "--", *map(str, blender_args)], text=True, capture_output=True)
    if "importlook done" not in r.stdout:
        raise SystemExit("Blender could not read it:\n"+(r.stdout+r.stderr)[-1500:])


def place(points, t):
    a = np.radians(t.get("turn", 0)); c, s = np.cos(a), np.sin(a)
    return (np.asarray(points, float)@np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]))*t.get("scale", 1)+t.get("move", [0, 0, 0])


def islands(f, n, p):
    """number of the connected part for every triangle; corners at the same place count as one"""
    _, same = np.unique(np.round(p, 5), axis=0, return_inverse=True); f = same.reshape(-1)[f]; root = np.arange(n)
    while True:                                             # smallest number spreads over shared corners
        low = root[f].min(1); new = root.copy()
        for k in range(3):
            np.minimum.at(new, f[:, k], low)
        new = new[new]
        if (new == root).all():
            return root[f[:, 0]]
        root = new


def shape(g):
    """length axis, scale and size as they look, before any correction"""
    p = np.concatenate([x["p"][np.unique(x["f"])] for x in g.pieces]); lo, hi = p.min(0), p.max(0); return lo, hi, hi-lo


def look(src, d):
    d.mkdir(parents=True, exist_ok=True); src = src.resolve()
    if src.suffix.lower() in (".rpf", ".yft", ".zip"):
        raise SystemExit("A GTA V mod: convert it first with kit/vfs-port/tools/gta5/convert.py (IMPORT.md, step 1), then come back with its .glb")
    cage(["convert", src, d.resolve()/"source.glb"], [d.resolve()], [src.parent]); report(d)


def report(d):
    cage(["pictures", d.resolve()/"source.glb", d.resolve()/"look"], [d.resolve()], [])
    g = Glb(d/"source.glb"); lo, hi, size = shape(g); out = []; say = out.append
    say(f"size: {size[0]:.2f} wide, {size[1]:.2f} long, {size[2]:.2f} high; {sum(len(x['f']) for x in g.pieces)} triangles, {len(g.pieces)} pieces, {len(g.doc.get('images', []))} pictures")
    if size[0] > size[1]:
        say("CHECK: wider than long: the car lies across. Set turn = 90 or -90 in map.toml, [place]")
    if not 3 < max(size[:2]) < 7:
        say(f"CHECK: a car is 3.5 to 6 m long, this is {max(size[:2]):.2f}: set scale in map.toml, [place]")
    say("\nobject | material | triangles | from (right, ahead, up) | to | separate parts")
    for x in sorted(g.pieces, key=lambda x: (x["node"], -len(x["f"]))):
        q = x["p"][np.unique(x["f"])]; say(f"{x['node']} | {x['material']} | {len(x['f'])} | {np.round(q.min(0), 2).tolist()} | {np.round(q.max(0), 2).tolist()} | {len(np.unique(islands(x['f'], len(x['p']), x['p'])))}")
    empty = sorted(n for n in g.places if n not in {x["node"] for x in g.pieces}); say("\nplaces without a surface: "+", ".join(f"{n} {np.round(g.places[n], 2).tolist()}" for n in empty)[:3000])
    (d/"look.txt").write_text("\n".join(out)+"\n"); print("\n".join(out[:4])); print(f"whole list in {d/'look.txt'}; LOOK at the pictures in {d/'look'}: front.png must show the nose, left.png the nose on the left")


def words(name):
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", name).lower()).strip()


def colourless(m):
    """no picture and no colour: it would be plain white in the game"""
    p = m.get("pbrMetallicRoughness", {}); return "baseColorTexture" not in p and min(p.get("baseColorFactor", (1, 1, 1))[:3]) > .98 and "emissiveTexture" not in m


def dark(m):
    """a colour that is nearly black, without a picture"""
    p = m.get("pbrMetallicRoughness", {}); return "baseColorTexture" not in p and max(p.get("baseColorFactor", (1, 1, 1))[:3]) < .05


def the_map(d):
    if not (d/"map.toml").exists():
        raise SystemExit(f"{d/'map.toml'} is missing: run `importcar.py propose DIR DONOR` first (its [place] is needed)")
    return tomllib.loads((d/"map.toml").read_text())


def guess(name, table):
    return next(((to, sure) for pattern, to, sure in table if re.search(pattern, words(name) if table is NAMES else name, re.I)), (None, 0))


def wheels(g, T):
    """hub of each wheel: (point, how sure). The middle of what is called tyre or wheel at each corner, else of the parts as round as a tyre"""
    lo, hi, _ = shape(g); middle = place((lo+hi)/2, T); tyre, named, round_ = defaultdict(list), defaultdict(list), defaultdict(list); by = {}
    def corner(c):
        return ("l" if c[0] < middle[0] else "r")+("f" if c[1] > middle[1] else "r")
    for x in g.pieces:
        q = place(x["p"], T); part = islands(x["f"], len(x["p"]), x["p"]); numbers = np.unique(part)
        if len(numbers) > 500:
            continue
        for k in numbers:
            v = q[np.unique(x["f"][part == k])]; a, b = v.min(0), v.max(0); s = b-a
            if re.search("tire|tyre", x["material"], re.I) or re.search(r"\bt[iy]res?\b", words(x["node"])):
                tyre[corner((a+b)/2)].append((a, b))
            elif guess(x["node"], NAMES)[0] == "wheel":
                named[corner((a+b)/2)].append((a, b))
            if .45 < s[1] < 1.0 and abs(s[1]-s[2]) < .06*s[1] and .05 < s[0] < .5 and abs((a[0]+b[0])/2) > .4:
                round_[corner((a+b)/2)].append((a, b))
    for found, sure in ((round_, .6), (named, .8), (tyre, .9)):
        for k, v in found.items():
            a, b = np.min([q[0] for q in v], 0), np.max([q[1] for q in v], 0)
            if .4 < b[2]-a[2] < 1.2:
                by[k] = (a+b)/2, sure
    for k in ("lf", "rf", "lr", "rr"):                       # a missing one stands across from its neighbour
        other = {"l": "r", "r": "l"}[k[0]]+k[1]
        if k not in by and other in by:
            by[k] = by[other][0]*[-1, 1, 1], .5
    return by


def toml(v):
    if isinstance(v, (list, tuple, np.ndarray)):
        return "["+", ".join(toml(x) for x in v)+"]"
    return json.dumps(v, ensure_ascii=False) if isinstance(v, str) else str(v).lower() if isinstance(v, bool) else f"{float(v):.3f}" if isinstance(v, (float, np.floating)) else str(v)


def propose(d, donor=None):
    if (d/"map.toml").exists():
        raise SystemExit(f"{d/'map.toml'} exists; change it by hand, or move it away to start over")
    g = Glb(d/"source.glb"); lo, hi, size = shape(g); T = dict(turn=0, scale=1.0, move=[0.0, 0.0, 0.0]); notes = []
    if size[0] > size[1]:
        T["turn"] = 90; size = size[[1, 0, 2]]; notes.append("the car lay across: turned by 90 degrees")
    for unit, name in ((.01, "centimetres"), (.001, "millimetres"), (.0254, "inches"), (1, None)):
        if 3 < size[1]*unit < 7:
            if name:
                T["scale"] = unit; notes.append(f"taken as {name}")
            break
    else:
        T["scale"] = round(4.5/size[1], 5); notes.append("size unknown: set to 4.5 m length, look up the real one")
    # which end is the front: names tell, else nothing does
    ends = defaultdict(list)
    for x in g.pieces:
        to = guess(x["node"], NAMES)[0] or ""; y = place(x["p"][np.unique(x["f"])], T)[:, 1].mean(); y -= place((lo+hi)/2, T)[1]
        if re.match("headlight|windscreen$|steeringwheel|drlight", to): ends["front"].append(y)
        if re.match("taillight|windscreen_r|brakelight|reversing", to): ends["front"].append(-y)
    sure_front = .95 if len(ends["front"]) > 1 else .7 if ends["front"] else .3
    if ends["front"] and np.mean(ends["front"]) < 0:
        T["turn"] = (T["turn"]+180) % 360; notes.append("the nose looked backwards: turned by 180 degrees")
    p = place(np.concatenate([x["p"][np.unique(x["f"])] for x in g.pieces]), T); T["move"] = (-(p.min(0)+p.max(0))/2*[1, 1, 0]-[0, 0, p[:, 2].min()]).round(4).tolist()
    hubs = wheels(g, T); front = np.mean([hubs[k][0][1] for k in ("lf", "rf") if k in hubs]) if hubs else 0
    pieces, stuff, unsure = [], {}, 0; motor = [place(x["p"][np.unique(x["f"])], T)[:, 1].mean() for x in g.pieces if re.search(r"\bengine|\bmotor\b|\bengineblock", words(x["node"]))]
    engine_ahead = np.mean(motor) > 0 if motor else True; notes.append(f"engine {'ahead' if engine_ahead else 'behind'}"+("" if motor else " (a guess, nothing in the model says so)"))
    for x in sorted(g.pieces, key=lambda x: (x["node"], x["material"])):
        q = place(x["p"][np.unique(x["f"])], T); a, b = q.min(0), q.max(0); c = (a+b)/2; side = "l" if c[0] < 0 else "r"; end = "f" if c[1] > 0 else "r"
        if x["material"] not in stuff and x["index"] is not None and colourless(g.doc["materials"][x["index"]]) and not guess(x["material"], STUFF)[0]:
            stuff[x["material"]] = ("p9 black", .7 if re.search("black|smallspec", x["material"]) else .4)   # GTA V keeps such pictures in a shared file that the mod doesn't bring
        m, ms = stuff.setdefault(x["material"], guess(x["material"], STUFF)); to, sure = guess(x["node"], NAMES); across = a[0] < -.1 and b[0] > .1
        if to in (None, "body") and m == "lamp":                # the material's name may say which lamp it is
            hint = guess(x["material"], NAMES); to, sure = (hint[0], .7) if hint[0] and LIT.match(hint[0]) else ("headlight_{s}" if c[1] > 0 else "taillight_{s}", .4)
        to = (to or "body").format(s=side, e=end); sure = sure or .7
        if to == "lid":                                         # newcar.py: bonnet is the lid over the engine, boot the one over the luggage
            to = "bonnet" if (c[1] > 0) == engine_ahead else "boot"
        if "drop" in (m, to) or to == "wheel":
            to = "drop"
        elif re.match("wind", to) and m != "glass":             # frames and wipers stay
            to = "body"
        elif m == "glass" and to in MOVING[:4]:
            to, sure = to.replace("door", "window"), .7
        elif m == "glass" and to in ("body", "windscreen_r") and across and c[1] < front and np.abs(q[:, 0]).min() > .25*(b[0]-a[0]):       # two panes, one on each side, nothing between
            to, sure = "window_quarter_lf" if c[1]-front < -1.2 else "window_l", .5
        elif m == "glass" and to == "body":
            near = c[1]-front
            to, sure = ("windscreen", .6) if across and -1.6 < near < 0 and b[2] > .8*size[2]*T["scale"] else ("windscreen_r", .5) if across and near < -1.6 else ("body", .4)
        pieces.append((x["node"], x["material"], to, sure, "split" if across and re.search("_[lr][fr]?$", to) and not to.startswith("windscreen") else "", len(x["f"]), a, b)); unsure += sure < .7
    kinds = {LIT.match(to)[1] for _, m, to, *_ in pieces if LIT.match(to) and stuff[m][0] == "lamp"}      # what is called a lamp but isn't made of lamp material is its housing, if a real one exists
    pieces = [(n, m, "body", .7, "", *rest) if LIT.match(to) and LIT.match(to)[1] in kinds and stuff[m][0] not in ("lamp", "glass") else (n, m, to, sure, note, *rest) for n, m, to, sure, note, *rest in pieces]
    have = {to for *_, to, _, _, _, _, _ in pieces}
    for m in stuff:                                         # used by nothing that stays
        if stuff[m][0] != "drop" and all(p[2] == "drop" for p in pieces if p[1] == m):
            stuff[m] = "drop", .9
    paints = sorted((m for m in stuff if stuff[m][0] == "p0 paint"), key=lambda m: -sum(p[5] for p in pieces if p[1] == m)); source = {x["material"]: g.doc["materials"][x["index"]] for x in g.pieces if x["index"] is not None}
    if any(not dark(source[m]) for m in paints):            # a second, nearly black "paint" is trim: as p0 it would change colour with the car
        stuff.update({m: ("p9 black", .5) for m in paints if dark(source[m])})
    text = [f"# How {d.name} becomes a car. Written by importcar.py propose; correct it by hand, then `importcar.py build`. Rules: ../IMPORT.md, step 4.",
            "# sure: how certain the guess is. Below 0.7 look at the pictures, decide, and set sure = 1.", "# "+"; ".join(notes or ["size and direction taken as they were"]),
            "\n[car]\nmodel = \"\"          # 7 to 31 small letters and digits; no stock name", "name = \"\"\nmake = \"\"\nyear = 0", f"donor = {toml(donor or 'vitello')}", 'author = ""         # who made the model', 'licence = ""        # what the author allows; empty: private, never shared',
            f"\n[place]              # turn (degrees, seen from above, to the left), then scale, then move\nturn = {T['turn']}\nscale = {T['scale']}\nmove = {toml(T['move'])}\nsure = {sure_front}          # that the nose looks ahead",
            "\n[points]             # right, ahead, up. Hinges: point, then the direction of the line"]
    for k in ("lf", "rf", "lr", "rr"):
        text.append(f"wheel_{k} = {toml(hubs[k][0])}   # sure {hubs[k][1]}" if k in hubs else f"# wheel_{k} = [0, 0, 0]   MISSING: set the hub")
    turned = "steeringwheel" in have and np.mean([(a+b)[0]/2 for _, _, to, _, _, _, a, b in pieces if to == "steeringwheel"]) > .15        # right-hand drive
    if turned:
        text.append("# The model has RIGHT-HAND DRIVE, the game's drivers sit on the left: steering wheel and seats are turned over here; give the other pieces of the cockpit mirror = true as well (../IMPORT.md, step 5)")
    joints = {"seat_l": "seat_dside_f", "seat_r": "seat_pside_f", "steeringwheel": "steeringwheel", "storage": "cargo_volume"}
    for own, theirs in joints.items():
        at = next((g.places[n] for n in g.places if n.lower() == theirs and np.abs(g.places[n]).max() > .01), None)
        if at is not None:
            at = place(at, T)*[-1 if turned else 1, 1, 1]
        text.append(f"{own} = {toml(at)}   # sure 0.8, the model's own place" if at is not None else f"# {own}: not in the model; without a line here "+("the middle of that piece is taken" if own in have else "the donor's place is taken"))
    for n in MOVING:
        own = [(a, b, g.places.get(node)) for node, _, to, _, _, _, a, b in pieces if to == n]
        if not own:
            continue
        a, b = np.min([o[0] for o in own], 0), np.max([o[1] for o in own], 0); joint = place(own[0][2], T); inside = np.abs(own[0][2]).max() > .01 and ((joint > a-.15) & (joint < b+.15)).all() and np.abs(joint-(a+b)/2).max() > .1
        if n.startswith("door"):
            at, line = [a[0]+.03 if n[5] == "l" else b[0]-.03, b[1]-.02, (a[2]+b[2])/2], [0, 0, 1]
        else:
            lid_front = (a[1]+b[1])/2 > 0; at, line = [0, a[1] if lid_front else b[1], b[2] if lid_front else b[2]], [1, 0, 0]
        if inside:
            at = joint
        text.append(f"hinge_{n} = [{toml(at)}, {toml(line)}]   # sure {.8 if inside else .6}{', the object own origin' if inside else ', edge of the part'}")
    text.append("\n[tub]                # depth in metres of a black tub under a lid that has nothing below it; 0: the model has its own")
    text += [f"{n} = 0.3" for n in ("bonnet", "boot") if n in have]
    text.append("\n[materials]          # name in the model = name for the game: \"p0 paint\", \"pNN ...\" (MAT-004), \"glass\", \"lamp\", \"keep\" (its own colours and pictures) or \"drop\"")
    text += [f"{json.dumps(m)} = {toml(to or 'keep')}   # sure {s or .5}" for m, (to, s) in stuff.items()]
    text.append("\n# One entry per object and material. to: body, door_l, door_r, door_lr, door_rr, bonnet, boot, windscreen, windscreen_r, window_l ..., headlight_l, taillight_r ..., steeringwheel, drop.\n"
                "# split = true: parts left of the middle become _l, the others _r. box = [[right, ahead, up], [right, ahead, up]]: only the separate parts whose middle lies inside; put such an entry before the one for the rest.\n"
                "# mirror = true: turned over to the other side (a right-hand drive cockpit).")
    for node, material, to, sure, note, n, a, b in pieces:
        text.append(f"\n[[piece]]            # {n} triangles, {np.round(a, 2).tolist()} to {np.round(b, 2).tolist()}\nobject = {toml(node)}\nmaterial = {toml(material)}\nto = {toml(to)}\nsure = {sure}"+("\nsplit = true" if note else "")+("\nmirror = true" if turned and to == "steeringwheel" else ""))
    (d/"map.toml").write_text("\n".join(text)+"\n"); missing = [n for n in ("windscreen", "door_l", "door_r", "headlight_l", "taillight_l") if n not in have]
    print(f"{d/'map.toml'}: {len(pieces)} pieces, {unsure} unsure, {len(hubs)} of 4 wheels found; front sure {sure_front}"+(f"; none found for: {', '.join(missing)}" if missing else ""))


class Out:
    def __init__(self, g):
        self.g, self.blob, self.materials, self.named = g, bytearray(), [], {}
        self.doc = dict(asset=dict(version="2.0", generator="importcar.py"), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], accessors=[], bufferViews=[], materials=[])
        for k in ("images", "textures", "samplers"):
            if k in g.doc:
                self.doc[k] = json.loads(json.dumps(g.doc[k]))
        self.used = set()

    def data(self, a, kind, code, target=None, **more):
        self.blob += bytes(-len(self.blob) % 4); v = dict(buffer=0, byteOffset=len(self.blob), byteLength=a.nbytes); self.blob += a.tobytes()
        self.doc["bufferViews"].append(v | (dict(target=target) if target else {})); self.doc["accessors"].append(dict(bufferView=len(self.doc["bufferViews"])-1, componentType=code, count=len(a), type=kind, **more)); return len(self.doc["accessors"])-1

    def material(self, name, source, glow=None):
        key = name, source if name.startswith("keep") else None, glow
        if key not in self.named:
            old = json.loads(json.dumps(self.g.doc["materials"][source])) if source is not None else {}
            if name == "keep":
                m = old | dict(name="own "+re.sub(r"^(p\d+|glass|lamp)\b", "x", old.get("name", "colour")))
                if isinstance(m.get("emissiveFactor"), list): m.pop("emissiveFactor"); m.pop("emissiveTexture", None)
            elif name.startswith("glass"):
                m = dict(name="glass", alphaMode="BLEND", pbrMetallicRoughness=dict(baseColorFactor=[.05, .06, .06, .35], metallicFactor=0, roughnessFactor=.05))
            elif name.startswith("lamp"):
                m = dict(name=f"lamp {len(self.named)}", emissiveFactor=list(glow), pbrMetallicRoughness=dict(baseColorFactor=[*glow, 1], metallicFactor=0, roughnessFactor=.3))
            else:
                c = old.get("pbrMetallicRoughness", {}).get("baseColorFactor", [.4, .4, .4, 1]); m = dict(name=name, pbrMetallicRoughness=dict(baseColorFactor=[*c[:3], 1], metallicFactor=.3, roughnessFactor=.4))
            self.doc["materials"].append(m); self.named[key] = len(self.doc["materials"])-1
        return self.named[key]

    def node(self, name, at, surfaces=(), axis=None):
        gl = lambda v: np.asarray(v, float)[..., [0, 2, 1]]*[1, 1, -1]; n = dict(name=name, translation=gl(np.asarray(at, float)).tolist())
        if axis is not None:                                    # rotation that takes glTF's up axis onto the given line
            a = gl(np.asarray(axis, float)); a = a/np.linalg.norm(a); w = 1+a[1]
            q = np.array([a[2], 0, -a[0], w]) if w > 1e-6 else np.array([1, 0, 0, 0.]); n["rotation"] = (q/np.linalg.norm(q)).tolist()
        prims = []; R = np.eye(3) if axis is None else self.matrix(n["rotation"])
        for material, p, normal, uv, f in surfaces:
            used, f = np.unique(f, return_inverse=True); f = f.reshape(-1, 3); p, normal, uv = (gl(p[used])-gl(np.asarray(at, float)))@R, gl(normal[used])@R, uv[used]
            if not np.any(normal):
                a, b, c = (p[f[:, k]] for k in range(3)); flat = np.cross(b-a, c-a)
                for k in range(3):
                    np.add.at(normal, f[:, k], flat)
            normal = normal/np.maximum(np.linalg.norm(normal, axis=1), 1e-9)[:, None]; p, normal, uv = p.astype("<f4"), normal.astype("<f4"), np.ascontiguousarray(uv).astype("<f4")
            prims.append(dict(material=material, indices=self.data(f.reshape(-1).astype("<u4"), "SCALAR", 5125, 34963), attributes=dict(POSITION=self.data(p, "VEC3", 5126, 34962, min=p.min(0).tolist(), max=p.max(0).tolist()),
                         NORMAL=self.data(normal, "VEC3", 5126, 34962), TEXCOORD_0=self.data(uv, "VEC2", 5126, 34962))))
        if prims:
            self.doc["meshes"].append(dict(name=name, primitives=prims)); n["mesh"] = len(self.doc["meshes"])-1
        self.doc["nodes"].append(n); self.doc["scenes"][0]["nodes"].append(len(self.doc["nodes"])-1)

    @staticmethod
    def matrix(q):
        x, y, z, w = q; return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])

    def save(self, path):
        """only the pictures that a kept material still uses go along, no larger than 1,024 pixels, sides a power of two, not taller than wide"""
        import io
        from PIL import Image
        want = {}
        def walk(v):
            if isinstance(v, dict):
                for k, x in v.items():
                    if k.endswith("Texture") and isinstance(x, dict) and "index" in x:
                        x["index"] = want.setdefault(x["index"], len(want))
                    else:
                        walk(x)
        for m in self.doc["materials"]:
            walk(m)
        textures, images = self.doc.pop("textures", []), self.doc.pop("images", []); pictures = {}; new = []
        for old in want:
            i = textures[old].get("source"); t = {k: v for k, v in textures[old].items() if k in ("sampler",)}
            if i is None:
                raise SystemExit(f"picture {old} has a kind this tool doesn't know; save the model with PNG pictures")
            if i not in pictures:
                v = self.g.doc["bufferViews"][images[i]["bufferView"]]; im = Image.open(io.BytesIO(self.g.blob[v.get("byteOffset", 0):v.get("byteOffset", 0)+v["byteLength"]])); w, h = (min(1024, 1 << (x-1).bit_length()) for x in im.size); buf = io.BytesIO()
                im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB").resize((max(w, 4), max(4, min(w, h))), Image.LANCZOS).save(buf, "PNG"); self.blob += bytes(-len(self.blob) % 4)
                self.doc["bufferViews"].append(dict(buffer=0, byteOffset=len(self.blob), byteLength=len(buf.getvalue()))); self.blob += buf.getvalue(); pictures[i] = len(pictures)
                self.doc.setdefault("images", []).append(dict(bufferView=len(self.doc["bufferViews"])-1, mimeType="image/png", name=images[i].get("name", f"picture{i}")))
            new.append(t | dict(source=pictures[i]))
        if new:
            self.doc["textures"] = new
        else:
            self.doc.pop("samplers", None)
        ext = {e for m in self.doc["materials"] for e in m.get("extensions", {})}
        if ext:
            self.doc["extensionsUsed"] = sorted(ext)
        self.blob += bytes(-len(self.blob) % 4); self.doc["buffers"] = [dict(byteLength=len(self.blob))]; j = json.dumps(self.doc, separators=(",", ":")).encode(); j += b" "*(-len(j) % 4)
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28+len(j)+len(self.blob))+struct.pack("<I4s", len(j), b"JSON")+j+struct.pack("<I4s", len(self.blob), b"BIN\0")+self.blob)


def tub(lid, depth):
    """open box for the luggage under a lid, in squares of about 6 cm: under the lid's upper part, at most 1 m wide; its walls end 3 cm below the lid"""
    high = lid[lid[:, 2] > lid[:, 2].max()-.25]; lo, hi = high.min(0)+.06, high.max(0)-.06; lo[0], hi[0] = max(lo[0], -.5), min(hi[0], .5); floor = np.median(high[:, 2])-depth; P, F, n = [], [], 0
    under = lambda q: np.array([high[np.argsort(((high[:, :2]-v)**2).sum(1))[:8], 2].min() for v in q])-.03
    X, Y = (np.linspace(lo[i], hi[i], max(2, int((hi[i]-lo[i])/.06)+1)) for i in (0, 1)); W = np.linspace(0, 1, max(2, int(depth/.06)+1)); middle = (lo+hi)/2
    def sheet(U, V, at):
        nonlocal n
        q = at(np.repeat(U, len(V)), np.tile(V, len(U))); f = np.array([t for i in range(len(U)-1) for j in range(len(V)-1) for t in ((i*len(V)+j, (i+1)*len(V)+j, (i+1)*len(V)+j+1), (i*len(V)+j, (i+1)*len(V)+j+1, i*len(V)+j+1))])
        flat = np.cross(q[f[0, 1]]-q[f[0, 0]], q[f[0, 2]]-q[f[0, 0]]); f = f if flat@([*middle[:2], floor+depth/2]-q[0]) > 0 else f[:, ::-1]; P.append(q); F.append(f+n); n += len(q)
    def wall(x, y, w):
        return np.stack([x, y, floor+w*np.maximum(under(np.stack([x, y], 1))-floor, .03)], 1)
    sheet(X, Y, lambda x, y: np.stack([x, y, np.full(len(x), floor)], 1))
    for x in (lo[0], hi[0]):
        sheet(Y, W, lambda y, w: wall(np.full(len(y), x), y, w))
    for y in (lo[1], hi[1]):
        sheet(X, W, lambda x, w: wall(x, np.full(len(x), y), w))
    return np.concatenate(P), np.concatenate(F), [middle[0], middle[1], floor]


def strip(x, p, lo, hi):
    """the piece of a light strip between two shares of its width, 0 = the side towards the strip's middle point, 1 = the outer one; cut clean along its length"""
    used, f = np.unique(x["f"], return_inverse=True); f = f.reshape(-1, 3); q = p[used]; places, back = np.unique(np.round(q, 5), axis=0, return_inverse=True); back = back.reshape(-1); middle = places.mean(0); t = np.zeros(len(places))
    for i, c in enumerate(places):
        near = places[((places-c)**2).sum(1) < .03**2]; along, side = np.linalg.svd(near-near.mean(0), full_matrices=False)[2][:2]; side = side*(np.sign((near.mean(0)-middle)@side) or 1)
        here = near[np.abs((near-c)@along) < .008]; d = (here if len(here) > 3 else near)@side; t[i] = (c@side - d.min())/max(np.ptp(d), 1e-6)
    data = np.concatenate([q, x["n"][used], x["uv"][used], t[back][:, None]], 1); out = []
    for tri in data[f]:                                         # each triangle is clipped at both borders
        for border, sign in ((lo, 1), (hi, -1)):
            new = []
            for a, b in zip(tri, np.roll(tri, -1, 0)):
                u, v = sign*(a[-1]-border), sign*(b[-1]-border)
                if u >= 0: new.append(a)
                if (u >= 0) != (v >= 0): new.append(a+(b-a)*u/(u-v))
            tri = np.array(new)
            if len(tri) < 3: break
        out += [(tri[0], tri[k], tri[k+1]) for k in range(1, len(tri)-1)]
    if not out:
        raise SystemExit(f"share = [{lo}, {hi}] leaves nothing of {x['node']} / {x['material']}")
    v = np.array(out).reshape(-1, data.shape[1]); f = np.arange(len(v)).reshape(-1, 3); f = f[np.linalg.norm(np.cross(v[f[:, 1], :3]-v[f[:, 0], :3], v[f[:, 2], :3]-v[f[:, 0], :3]), axis=1) > 1e-10]
    return dict(x, n=v[:, 3:6], uv=v[:, 6:8], f=f), v[:, :3]


def heights(d, right):
    """vertical lines through the kept pieces: where they meet a surface"""
    g = Glb(d/"source.glb"); M = the_map(d); T = M["place"]; gone = {(e["object"], e.get("material")) for e in M["piece"] if e["to"] == "drop"}; hits = defaultdict(list)
    for x in g.pieces:
        if (x["node"], x["material"]) in gone:
            continue
        p = place(x["p"], T)[x["f"]]; p = p[(p[..., 0].min(1) <= right) & (p[..., 0].max(1) >= right)]
        for y in np.arange(-3, 3, .1):
            q = p[(p[..., 1].min(1) <= y) & (p[..., 1].max(1) >= y)]
            if len(q):
                a, u, v, w = q[:, 0], q[:, 1]-q[:, 0], q[:, 2]-q[:, 0], np.array([right, y])-q[:, 0, :2]; n = u[:, 0]*v[:, 1]-u[:, 1]*v[:, 0]; n = np.where(np.abs(n) < 1e-12, np.nan, n)
                s, t = (w[:, 0]*v[:, 1]-w[:, 1]*v[:, 0])/n, (u[:, 0]*w[:, 1]-u[:, 1]*w[:, 0])/n; ok = (s >= 0) & (t >= 0) & (s+t <= 1)
                hits[round(y, 1)] += [(z, x["node"]) for z in (a[:, 2]+s*u[:, 2]+t*v[:, 2])[ok]]
    for y in sorted(hits, reverse=True):
        print(f"{y:+.1f} ahead:", ", ".join(f"{z:.2f} {n}" for z, n in sorted(set((round(z, 2), n) for z, n in hits[y]))))


def parts(d, node, material=None):
    g = Glb(d/"source.glb"); T = the_map(d)["place"]
    for x in g.pieces:
        if x["node"] == node and material in (None, x["material"]):
            p = place(x["p"], T); part = islands(x["f"], len(x["p"]), x["p"]); k, n = np.unique(part, return_counts=True); print(f"{node} / {x['material']}: {len(k)} parts. triangles | middle | from | to (right, ahead, up)")
            for j in np.argsort(-n, kind="stable")[:60]:
                v = p[np.unique(x["f"][part == k[j]])]; a, b = v.min(0), v.max(0); print(f"  {n[j]} | {((a+b)/2).round(3).tolist()} | {a.round(2).tolist()} | {b.round(2).tolist()}")


def own_parts(d, M, T, turn):
    """[[own]] of the map: the mod's workshop parts, placed like the car, as objects of parts.glb. Returns their entries for car.toml, which addparts.py reads"""
    doc = out = None; text = "\n[parts]\ndrop = \"shaped\"\n"
    for e in M["own"]:
        g = Glb(d/e["source"]); s = []
        if out is None: out = Out(g); out.doc.pop("images", None); out.doc.pop("textures", None); out.doc.pop("samplers", None)
        for x in g.pieces:
            m = e.get("as") or M["materials"].get(x["material"], "p9 black"); m = m if re.match(r"p\d+", m) else "p9 black"
            if m != "drop": s.append((out.material(m, None), place(x["p"], T), turn(x["n"]), x["uv"], x["f"]))
        if not s: raise SystemExit(f"FAIL [[own]] {e['id']}: nothing in {e['source']}")
        out.node(e["id"], (0, 0, 0), s); text += "\n[[part]]\nfile = \"parts.glb\"\n"+"".join(f"{k} = {toml(e[k])}\n" for k in ("id", "like", "base", "slot", "joint", "hides", "name", "price", "item") if k in e)
    out.save(d/"parts.glb"); print(f"{d/'parts.glb'}: {len(M['own'])} workshop parts"); return text


def build(d):
    g = Glb(d/"source.glb"); M = the_map(d); T, car, pts = M["place"], M["car"], M.get("points", {}); bad, open_ = [], []
    if not re.fullmatch("[a-z][a-z0-9_]{6,30}", car.get("model", "")):
        bad.append("[car] model: 7 to 31 small letters and digits, a letter first")
    if T.get("sure", 1) < .7: open_.append("[place]: does the nose look ahead? look at look/front.png and look/left.png, then set sure = 1")
    bad += [f"[points] {w} is missing" for w in WHEELS if w not in pts]; parts = defaultdict(list); left = [np.ones(len(x["f"]), bool) for x in g.pieces]; hit, hit_share = set(), set()
    for k, e in enumerate(M.get("piece", [])):
        if e.get("sure", 1) < .7: open_.append(f"{e['object']} / {e['material']} -> {e['to']} (sure {e['sure']})")
        for i, x in enumerate(g.pieces):
            if x["node"] != e["object"] or e.get("material", x["material"]) != x["material"] or not left[i].any():
                continue
            hit.add(k); take = left[i].copy(); p = place(x["p"], T); over = bool(e.get("mirror")); p = p*[-1, 1, 1] if over else p
            if "box" in e or e.get("split"):
                part = islands(x["f"], len(x["p"]), x["p"]); mids = np.zeros((len(part), 3))
                for j in np.unique(part):
                    own = part == j; v = p[np.unique(x["f"][own])]; mids[own] = (v.min(0)+v.max(0))/2
                side = mids[:, 0].copy()
                for j in np.unique(part) if e.get("split") else ():      # a strip that runs round the car is cut in the middle
                    own = part == j; v = p[x["f"][own]].mean(1)[:, 0]
                    if v.min() < -.1 and v.max() > .1:
                        side[own] = v
                if "box" in e:
                    take &= ((mids >= np.min(e["box"], 0)) & (mids <= np.max(e["box"], 0))).all(1)
            left[i] &= ~take; to = e["to"]
            if to == "drop" or not take.any():
                continue
            if "as" in e:                                               # another surface than its material's row says, for this entry only
                x = dict(x, surface=e["as"])
            if "share" in e:                                            # one strip, two lamps: each gets a part of its width; the rest waits for the other entry
                left[i] |= take; hit_share.add((x["node"], x["material"])); x, p = strip(dict(x, f=x["f"][take]), p, *e["share"]); take = np.ones(len(x["f"]), bool); side = p[x["f"]].mean(1)[:, 0]
            for name, t in ([(re.sub("_[lr]([fr]?)$", r"_l\1", to), take & (side < 0)), (re.sub("_[lr]([fr]?)$", r"_r\1", to), take & (side >= 0))] if e.get("split") else [(to, take)]):
                if t.any():
                    parts[name].append((dict(x, f=x["f"][:, ::-1], over=True) if over else x, p, t))
    bad += [f"no such object and material in the model: {e['object']} / {e.get('material')}" for k, e in enumerate(M.get("piece", [])) if k not in hit]
    bad += [f"no decision for {x['node']} / {x['material']} ({int(l.sum())} triangles)" for x, l in zip(g.pieces, left) if l.any() and (x["node"], x["material"]) not in hit_share]
    if "body" not in parts: bad.append("nothing became `body`")
    for b in bad:
        print("FAIL", b)
    if bad:
        raise SystemExit(f"{len(bad)} faults in map.toml; nothing written")
    out = Out(g); a = np.radians(T.get("turn", 0)); boxes = {}
    turn = lambda v: v@np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]])
    def surfaces(name, own):
        lens = next((l for l in sorted(LENSES, key=len, reverse=True) if re.fullmatch(l.replace("indicator_f", "indicator_[lr]f").replace("indicator_r", "indicator_[lr]r")+("" if l.startswith("ind") else "_[lr]f?"), name)), None); merged = defaultdict(list)
        for x, p, t in own:
            m = "lamp" if lens else "glass" if re.match("wind", name) else x.get("surface") or M["materials"].get(x["material"], "keep")
            if m == "drop": continue
            merged[out.material("keep" if m == "lamp" and not lens else m, x["index"], GLOW[lens.split("_")[0] if lens.startswith("ind") else lens] if lens else None)].append((p, turn(x["n"])*([-1, 1, 1] if "over" in x else [1, 1, 1]), x["uv"], x["f"][t]))
        for k, v in merged.items():
            first = np.cumsum([0]+[len(q[0]) for q in v]); yield k, *(np.concatenate([q[j] for q in v]) for j in range(3)), np.concatenate([q[3]+o for q, o in zip(v, first)])
    for name, own in parts.items():
        q = np.concatenate([p[np.unique(x["f"][t])] for x, p, t in own]); boxes[name] = q.min(0), q.max(0)
    extra = []
    for lid, depth in M.get("tub", {}).items():
        if depth and lid in boxes:
            p, f, middle = tub(np.concatenate([p[np.unique(x["f"][t])] for x, p, t in parts[lid]]), depth); extra.append((out.material("p9 black", None), p, np.zeros_like(p), p[:, :2].copy(), f))
            if lid == "boot" and "storage" not in pts: pts["storage"] = [middle[0], middle[1], middle[2]+.02]
    for name, own in sorted(parts.items()):
        s = list(surfaces(name, own)); s += extra if name == "body" else []
        if name == "steeringwheel":
            axis = pts.pop("steering_axis", None); at = pts.pop("steeringwheel", None) or ((boxes[name][0]+boxes[name][1])/2)
            if axis is None:                                    # the rim lies in a plane: its normal is the direction with the least spread; up means towards the driver, back and up
                q = np.concatenate([p[np.unique(x["f"][t])] for x, p, t in own]); r = np.linalg.norm(q-np.mean(boxes[name], 0), axis=1); q = q[r > .8*r.max()]; axis = np.linalg.svd(q-q.mean(0), full_matrices=False)[2][2]; axis = axis*(-1 if axis[1] > 0 else 1)
            out.node(name, at, s, axis)
        elif s:
            at = pts.get(name, (0, 0, 0) if name == "body" else (boxes[name][0]+boxes[name][1])/2); pts.pop(name, None); out.node(name, at, s)
    for n, v in pts.items():
        if n.startswith("hinge_"):
            if n[6:] in parts: out.node(n, v[0], axis=v[1])
        else:
            out.node(n, v)
    if M.get("dials"):                                                  # the donor's working dials on the model's screen
        from dials import add, onto
        q = M["dials"]; add(out, car["donor"], to=onto(car["donor"], q["at"], q["width"], q.get("tilt", 0)))
    out.save(d/"body.glb"); shop = own_parts(d, M, T, turn) if M.get("own") else ""; hand = M.get("handling", {}); angles = M.get("angles", {})
    (d/"car.toml").write_text("# Written by importcar.py build from map.toml; change it there.\n"+"\n".join(f"{k} = {toml(car[k])}" for k in ("model", "name", "make", "year", "price", "donor", "author", "sound") if car.get(k))+f"\nlicense = {toml(car.get('licence') or 'private')}\nbody = \"body.glb\"\n"
                              +"".join(f"\n[{t}]\n"+"".join(f"{k} = {toml(v)}\n" for k, v in x.items()) for t, x in (("handling", hand), ("angles", angles), ("wheels", M.get("wheels"))) if x)+shop)
    cage(["pictures", d.resolve()/"body.glb", d.resolve()/"built"], [d.resolve()], [])
    print(f"{d/'body.glb'}: {len(out.doc['nodes'])} objects, {sum(out.doc['accessors'][p['indices']]['count']//3 for m in out.doc['meshes'] for p in m['primitives'])} triangles, {sum(out.doc['accessors'][p['attributes']['POSITION']]['count'] for m in out.doc['meshes'] for p in m['primitives'])} vertices; paint: {'yes' if any(re.match(r'p(0|1|5|59|6[0-2])\b', m['name']) for m in out.doc['materials']) else 'NONE, the car cannot be resprayed'}")
    print("moving:", " ".join(n for n in MOVING if n in parts) or "nothing", "| panes:", " ".join(sorted(n for n in parts if n.startswith("wind"))) or "none that can break", "| lamps:", " ".join(sorted(n for n in parts if re.match("|".join(l.split("_")[0] for l in LENSES), n))) or "none")
    if open_:
        print(f"\n{len(open_)} guesses nobody has confirmed:"); print("\n".join("  "+o for o in open_[:40]))
    print(f"\nLOOK at {d/'built'}, then, in kit/vfs-port: tools/lab/newcar.sh --check '{d}'")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("look", "propose", "heights", "parts", "build") or a[0] in ("look", "heights") and len(a) != 3:
        raise SystemExit(__doc__)
    if not all(map(shutil.which, ("bwrap", "blender"))): raise SystemExit("bubblewrap and blender are needed")
    parts(Path(a[1]), *a[2:4]) if a[0] == "parts" else heights(Path(a[1]), float(a[2])) if a[0] == "heights" else look(Path(a[1]), Path(a[2])) if a[0] == "look" else propose(Path(a[1]), *a[2:3]) if a[0] == "propose" else build(Path(a[1]))
