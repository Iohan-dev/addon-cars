"""Checks a built add-on before the game is started. Read-only.
  checkcar.py SET CAR [DONOR]      SET: built startup set (folder with startup.deflate and sdk_addons), DONOR: stock car to compare with
Each line: ok / WARN / FAIL, the rule, the findings it rests on, details. Ends with an error if anything failed.
FAIL: seen to crash the game or to break the car. WARN: differs from every stock car, or a feature will be missing."""
import json, re, struct, sys, zlib
from collections import Counter
from pathlib import Path
import mmh3
import numpy as np
from bytemap import CARS, Map, seam
from anatomy import joints
from edits import unfindable, wide
from leaveout import owned
from locations import DONORS
from meta import N, S, Body, joaat
from fastpack import STORED
from items import fields, of
from late_vehicle_package import address
import jointlists
import stations
import surfaces
import twins
from widths import sections as joint_widths

NONE = 0xffff
# what hiding or lacking a joint did in game (E007, E008), and joints every vehicle with doors has
MUST = {"chassis": "every vehicle has it", "bodyshell": "every vehicle has it"}
LOSES = {"door_dside_f": "the driver's door never opens", "seat_dside_f": "nobody can sit at the wheel", "wheel_lf": "left front wheel not drawn, right front rim inside out",
         "boot": "rear lid without prompt, no storage", "bonnet": "front lid never opens", "body_storage": "nothing lies in the trunk", "cargo_volume": "nothing lies in the trunk"}
FILES = ("", "_mid", "_hi")
EUROFORM = (1 << 2) | (1 << 11) | (1 << 16)
BUMPER_JOINTS = {joaat(name): name for name in ("bumper_f", "bumper_r")}
bad = warned = 0


def say(ok, rule, ids, text="", soft=False):
    global bad, warned
    word = "ok  " if ok else "WARN" if soft else "FAIL"
    bad += word == "FAIL"; warned += word == "WARN"
    print(f"{word} {rule} [{ids}]"+(f": {text}" if text else ""))


def sections(path):
    from reference_fragment import ReferenceFragment
    f = ReferenceFragment(path); return f, bytes(f.v), bytes(f.p)


def world(m):
    """place of every joint in the car, from the inverse bind matrices or the local ones"""
    s = m.ptr(m.ptr(0x18)+0x18); at = m.ptr(s+0x28); par = m.ptr(s+0x40); M = []
    for i in range(m.joints):
        q = np.frombuffer(m.v, "<f4", 12, at+0x50*i)
        x, y, z, w = q[:4]; t = q[4:7]; r = np.eye(4)
        r[:3, :3] = [[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]
        r[:3, 3] = t; p = m.u("h", par+2*i); M.append(M[p]@r if p >= 0 else r)
    return np.array([a[:3, 3] for a in M])


def shared(m):
    """the three numbers in the skeleton's head by which the game shares what it worked out once"""
    s = m.ptr(m.ptr(0x18)+0x18); return [m.u("I", s+k) for k in (0x60, 0x64, 0x68)]


def by_name(m):
    """{name hash: joint} of the lookup table"""
    at, end = next((at, end) for (sec, at), (end, k, _) in m.claims.items() if k.endswith("joint by name hash"))
    return dict(x for x in struct.iter_unpack("<II", m.v[at:end]) if x[0] != NONE*0x10001)


def model_files(folder, car, donor):
    maps = {}
    for t in FILES:
        p = folder/f"{car}{t}.zft"
        if not p.is_file():
            say(False, f"model file {p.name} is there", "LOA-004"); continue
        try:
            f, v, d = sections(p); m = maps[t] = Map(car+t, v, d); m.fragment = f
        except Exception as e:
            say(False, f"{p.name} is read from start to end", "ANA-001", f"{type(e).__name__}: {e}"); continue
        odd = [k for k in m.claims.values() if k[1] == "bytes no record explains"]
        say(not odd, f"{p.name}: every byte belongs to a known record", "ANA-001", f"{len(odd)} unexplained ranges" if odd else "", soft=True)
        a = m.ptr(0xa8); name = v[a:v.index(b"\0", a)].decode()
        say(name == car+t, f"{p.name}: inner name is the file's name", "LOA-004", name)
        lost = unfindable(m)
        say(not lost, f"{p.name}: every joint can be found through the lookup table", "SKE-008", f"{len(lost)} can't: the game hangs while loading" if lost else "")
        cut = seam(len(v)); cross = [(hex(s), k[1]) for (sec, s), k in m.claims.items() if sec == "v" and s < cut < k[0]]
        say(not cross, f"{p.name}: nothing crosses the last 64 KiB boundary", "ANA-004", str(cross) if cross else "")
        import partboxes
        from dials import Shaded, directory
        _, _, listed = directory(Shaded(m)) or (0, [], []); blank = [hex(r) for r in listed if not m.u("Q", r+0x28)]
        say(not blank, f"{p.name}: every picture in the file's own list has pixels", "E066", f"{len(blank)} without: the game stops when it loads the car" if blank else "")
        n, far = partboxes.outside(m); say(far < partboxes.ROUNDING, f"{p.name}: the spheres of the {n} triangle groups hold their vertices", "MES-004", f"up to {far:.2f} m outside: pieces vanish near the edge of the picture; partboxes.py ... groups" if far >= partboxes.ROUNDING else "")
    if set(maps) != set(FILES):
        return maps
    J = {t: joints(m) for t, m in maps.items()}
    say(J[""] == J["_mid"] == J["_hi"], "same joints in all three files", "MES-002", f"{len(J[''])} joints")
    say(len(J[""]) <= 329, "no more joints than any stock car copied", "SKE-001", str(len(J[""])), soft=True)
    names = [n for n, _ in J[""]]
    at, end = next((at, end) for (sec, at), (end, k, _) in maps[""].claims.items() if k.endswith("joint by name hash"))
    found = {h for h, _ in struct.iter_unpack("<II", maps[""].v[at:end])}
    for n, why in {**MUST, **LOSES}.items():
        ok = joaat(n) in found
        say(ok, f"joint {n} is found by name", "SKE-008, E008", "" if ok else why, soft=n not in MUST)
    twins = [c for c in dict.fromkeys([donor]*bool(donor)+list(CARS)) if shared(k := Map(c)) == shared(maps[""]) and by_name(k) != by_name(maps[""])]
    say(not twins, "joints renamed or hidden: the skeleton has three numbers of its own", "SKE-010, E057", f"still those of {', '.join(twins)}: whichever car spawns second gets the joint search of the first and may lose its wheels" if twins else "")
    if donor:
        lost = sorted(set(x for x, _ in joints(Map(donor)))-set(names))
        say(not lost, f"has all joints of {donor}", "SKE-001", ", ".join(lost[:12]), soft=True)
    unlisted = {t: {n for *_, listed, named in jointlists.sections(m) if named and listed is not None for n in named-listed} for t, m in maps.items()}
    say(not any(unlisted.values()), "each mesh section lists the joints of its vertices", "SKE-002, E026",
        "not drawn: mesh on "+", ".join(sorted({names[n] if n < len(names) else str(n) for s in unlisted.values() for n in s})[:8]) if any(unlisted.values()) else "")
    m = maps[""]
    cage(m, names, donor)
    c = m.ptr(m.ptr(0x10)+0x20); head = m.ptr(c+0x90); table = m.ptr(head+8); pairs = {}
    for g in range(m.u("I", head)):
        for k in range(16):
            if m.v[table+144*g+k] < 0x80:
                key, child = struct.unpack_from("<II", m.v, table+144*g+16+8*k); pairs[child] = key
    fit = sum(pairs.get(i) == m.u("I", m.ptr(m.ptr(c+0x70)+8*i)+0x18) for i in range(m.children))
    say(fit == m.children, "each part is found by the hash of its shape", "COL-003", f"{fit} of {m.children}")
    return maps


def cage(m, names, donor):
    if m.ptr(0xa0) is None:
        say(False, "damage cage", "DAM-006", "none: the car can't dent (only motorcycles lack it)", soft=True); return
    try:
        from damage_lattice import NONE as NO, Lattice
        lat, w = Lattice(m.fragment), world(m)
    except Exception as e:
        say(False, "damage cage can be read", "DAM-001", f"{type(e).__name__}: {e}", soft=True); return
    miss = {n: float(np.linalg.norm(lat.place(r[2:])-w[i])) for i, (n, r) in enumerate(zip(names, lat.joints)) if r[2] != NO}
    far = {n: round(100*x, 1) for n, x in miss.items() if x > .001}
    say(not far, "damage record of each joint repeats its place", "DAM-001, DAM-002", f"{len(far)} of {len(miss)} are off (cm): {dict(sorted(far.items(), key=lambda x: -x[1])[:6])}; they jump by that much in the first hard crash; under 3 cm the joint lies just outside the cage" if far else f"{len(miss)} joints", soft=max(far.values(), default=0) < 3)


def places(s, car, donor, maps):
    """collision parts, mesh in the damage cage, latches, brake discs and weight of the files (fit.py, brakes.py)"""
    import brakes, fit, subprocess
    q = fit.parts(maps[""]); off = {n: round(100*d, 1) for n, d, turn in q if d > .001 or turn > .001}
    say(not off, "every collision part sits on its joint", "COL-001", f"off (cm): {off}" if off else f"{len(q)} parts")
    for t, (n, d) in fit.cells(maps).items():
        if len(d):
            good = 100*(d <= .01).mean()
            say(good >= 97, f"{car+t}: mesh lies where its damage cells say", "DAM-003", f"{good:.1f} % within 1 cm (stock cars 97.5 to 100)"+("" if good >= 97 else ": the body won't dent with the cage"), soft=True)
    for lid, hinge, latch, (a, b) in fit.latches(maps):
        say((hinge-(a+b)/2)*(latch-(a+b)/2) < 0, f"latch of {lid} opposite its hinge", "DOO-002", f"hinge {hinge:.2f}, latch {latch:.2f}, lid {a:.2f} to {b:.2f} m", soft=True)
    out = subprocess.run([sys.executable, "-B", "-W", "ignore", brakes.HERE/"setfield.py", "--show", s.resolve(), car, "wheels"], capture_output=True, text=True, cwd=brakes.HERE).stdout
    rows = re.findall(r"wheelBone = (\S+)(?:\n.*){4}\n.*927fe2cb = (\S+)\n.*d6dd74db = (\S+)", out); D = list(brakes.discs(maps[""].fragment)); W = world(maps[""]); J = [n for n, _ in joints(maps[""])]; wrong = []
    for bone, w, r in rows:
        near = [d for d in D if bone in J and np.linalg.norm(d[0]-W[J.index(bone)]) < .15]
        if near:
            _, dw, dr = min(near, key=lambda d: d[2])
            if abs(dw-float(w)) > .003 or abs(dr-float(r)) > .003:
                wrong.append(f"{bone} table {float(w):.3f} {float(r):.3f}, disc {dw:.3f} {dr:.3f}")
    say((bool(rows) or donor in ("phoenix", "deviant")) and not wrong, "wheel table matches the brake discs of the collision", "WHE-001", "; ".join(wrong) or f"{len(rows)} wheels", soft=True)
    if donor:
        ours, theirs = ({t: sum(x[2] for x in stations.surfaces(m.v, m.p)) for t, m in k.items()} for k in (maps, fit.load(DONORS/f"{donor}.zft")))
        heavy = [f"{t or 'base'} {n:,} vertices, donor {theirs[t]:,}" for t, n in ours.items() if n > 3*theirs[t]]
        say(not heavy, "no detail file has more than three times the donor's vertices", "MES-002", "; ".join(heavy), soft=True)


def lamps(s, car, donor, maps):
    """glow points of the catalogue against the mesh, and glowing surfaces against the lamp joints"""
    from position_buffer import decode_positions
    m = maps["_hi"]; P, table = stations.points(s, car); names = [n for n, _ in joints(m)]; mesh, on = [], set()
    if not len(P):
        say(False, "glow points of the lamps", "LAM-006", "none: no lamp glows", soft=True); return
    for _, kind, n, ch, buffer in stations.surfaces(m.v, m.p, [0]):
        mesh.append(decode_positions(m.p, *buffer, n)); on |= {names[j] for j in np.unique(stations.joint_of(m.p, n, ch))} if stations.JOINT in ch else set()
    mesh = np.concatenate(mesh); known = {joaat(n): n for n in names}; far, off = {}, []
    for h, (first, count, flag) in table.items():
        if not count:
            off.append(known.get(h, "%08x" % h)); continue
        Q = P[first:first+count, :3]; near = mesh[((mesh > Q.min(0)-.05) & (mesh < Q.max(0)+.05)).all(1)]; dist = lambda m, p: np.linalg.norm(m-p, axis=1).min(initial=9)
        d = max(x if (x := dist(near, p)) <= .05 else dist(mesh, p) for p in Q)     # the corners around the lamp first: 20 times as fast, same answer
        if d > .05:
            far[known.get(h, "%08x" % h)] = f"{100*d:.0f} cm"
    say(not far, "glow points lie on the car", "LAM-006, E027", f"{len(far)} lamps shine in the air or not at all: {far}; tools/lamppoints.py moves them" if far else f"{len(P)} points"+(f", switched off: {', '.join(off)}" if off else ""), soft=True)
    bare = sorted(known[h] for h in table if h in known and known[h] not in on and table[h][1])
    say(not bare, "every lamp has a surface on its own joint", "LAM-006, E027", ", ".join(bare), soft=True)


def glass(maps):
    """panes that hang on a window joint: a record for each, and the skin number a stock pane has"""
    from panes import panes
    from vehicle_glass import read_windows
    n = 0; lost, wrong = set(), set(); maps = maps.values()
    for m in maps:
        P = panes(m); have = read_windows(m.v); n = max(n, len(have))
        for joint, parts in P.items():
            if re.match("window|windscreen", joint) and any((p[25][:, :2] != 255).any() or (p[25][:, 3] > 3).any() for p in parts):
                wrong.add(joint)
        lost |= {f"{m.name}: {len(have)} records, {len(P)} panes"} if len(have) < sum(re.match("window|windscreen", j) is not None for j in P) else set()
    say(not wrong, "glass carries a skin number, so it can break", "GLA-002, E029", f"{sorted(wrong)}: channel 25 is not (255, 255, x, 0 to 3)" if wrong else f"{n} panes with a record", soft=True)
    say(not lost, "every pane has a record", "GLA-001, GLA-002", "; ".join(sorted(lost)), soft=True)


def widths(maps):
    """joint numbers of a section: one byte, two only when one of them is above 255; otherwise every second vertex stays behind when a part moves"""
    rows = [(m.name, *r) for m in maps.values() for r in joint_widths(m.fragment)]; wrong = [r for r in rows if (r[4] > 255) != (r[3] == 2)]
    say(not wrong, "joint numbers take two bytes only when they must", "MES-003, E030", f"{len(wrong)} of {len(rows)} sections: a moving part is drawn like a comb" if wrong else f"{len(rows)} sections")
    n = 0; bare = 0
    for m in maps.values():
        for place, w in wide(m.v):
            if w == 2:
                n += 1; bare += not m.p[m.u("Q", place)-0x60000000+2] & 2
    say(not bare, "two-byte joint numbers are announced", "MES-003, E030", f"{bare} of {n} sections without the flag: read as one byte, they follow wrong joints; edits.py wideflag sets it" if bare else f"{n} sections")


def wheels(s, car):
    import tyres
    for wheel, tyre, arch, *_ in tyres.measure(s, car):
        gap = arch-tyre; say(tyres.GOOD[0] <= gap <= tyres.GOOD[1], f"{wheel}: tyre ends just inside the arch", "E084", f"about {1000*gap:.0f} mm inside; compare photos of the real car, then views archfl and archrl", soft=True)


def liveries(maps):
    """corners the game lays a livery on: a place on its picture (stream 30; (0, 1) = none) and a panel number (last byte of stream 25; 63 = none)"""
    for name, m in maps.items():
        on = placed = n = 0
        for _, _, count, ch, _ in stations.surfaces(m.v, m.p):
            if ch.get(30, (0, 0))[1] in (4, 8):
                small = ch[30][1] == 4; uv = stations.take(m.p, count, ch[30], "<i2" if small else "<f4", 2).astype(float); there = (uv != 0).any(1) & (uv != [0, 8192 if small else 1]).any(1)
                n += count; placed += int(there.sum()); on += int((there & (stations.take(m.p, count, ch[25], "u1", 4)[:, 3] != 63)).sum()) if ch.get(25, (0, 0))[1] == 4 else 0
        say(on > 0, f"liveries show on the body, {name or 'middle'} file", "E087", f"{on:,} of {n:,} corners have a place on the picture and a panel number"+("" if on else f" ({placed:,} have a place): the workshop sells liveries that don't show; liverymap.py, livery-panels.patch"), soft=True)


def stickers(maps):
    """windscreens on which the game's own stickers and sunstrips show"""
    from glassmarks import marked
    rows = {name or "middle": marked(m.v, m.p) for name, m in maps.items()}; bad = [f"{k} {n-a:,} of {n:,}" for k, (a, n) in rows.items() if a < .9*n]
    if any(n for _, n in rows.values()):
        say(not bad, "windscreen stickers show", "WOR-007, E089", f"corners without number or place: {', '.join(bad)}: the workshop sells stickers that don't show; glassmarks.py" if bad else f"{sum(n for _, n in rows.values()):,} corners", soft=True)


def part_key_conflicts(claims, reserved):
    seen, clashes = {}, []
    for kind, key, source in claims:
        claim = f"{source} {kind} {key:08x}"
        if key in reserved:
            clashes.append(f"{claim} already exists")
        if key in seen:
            clashes.append(f"{claim} also used by {seen[key]}")
        seen.setdefault(key, claim)
    return clashes


def has_workshop_page(slot, category, shops, donor_pages):
    # E085 found shared Decals on Vitello outside its usableMods list.
    if slot == 0xae6293fd and not category and shops & EUROFORM:
        return True
    return any(slot == s and category == c and shops & mask & EUROFORM for s, c, mask in donor_pages)


def bumper_joints(joints):
    return sorted({BUMPER_JOINTS[j] for j in joints if j in BUMPER_JOINTS})


def packed_room(packed, stored=STORED):
    # fastpack pads after the zlib header with these byte-aligned empty blocks.
    start = 2
    for block in (b"\x00\x00\x00\xff\xff", b"\x02\x00\x00\x00\xff\xff"):
        while packed.startswith(block, start):
            start += len(block)
    limit = stored-25
    left = limit-(len(packed)-(start-2))
    return left, 100*left/limit


def own_items(folder):
    path = folder/"own-items.tsv"
    if path.is_file():
        for line in path.read_text().splitlines():
            if line:
                item, _, part, _, _, label = line.split("\t")
                yield int(part, 16), int(item, 16), int(label, 16)


def shop_keys(name):
    return joaat(name+"_item"), joaat("vsdk_part_"+name)


def language_labels(folder):
    path = folder/"vehicles.lang"
    if path.is_file():
        yield from (line.partition("\t")[0] for line in path.read_text().splitlines() if "\t" in line)


def stock_item_keys():
    """Keys and text labels of stock items from the existing read-only catalog export."""
    from catalog import Items
    try:
        items, prices = Items("catalog_sp"), Items("catalog_price_sp")
    except FileNotFoundError:
        return None
    _, _, names = items.maps["50b297c8"]
    keys = set(names) | prices.maps["11f28028"][2].keys() | prices.maps["77378909"][2].keys()
    for row in names.values():
        ref, count = items.u("QH", row+0x10)
        uses = items.target(ref)
        if not count or not uses:
            continue
        for i in range(count):
            ref, n = items.u("QH", uses[2]+0x18*i+8)
            labels = items.target(ref)
            if n and labels:
                keys.update(items.u(f"{n}I", labels[2]))
    return keys-{0}


def mod_rows(b, kind, *columns):
    k = of(kind); f = fields(k)
    return [tuple(b.u(fmt, o+f[field])[0] for field, fmt in columns) for o in b.rows(k)]


def hash_list(b, at):
    _, count, ref = b.u("IIQ", at)
    return b.u(f"{count}I", address(ref, b.t, 4*count)[1]) if count else ()


def workshop(s, car, donor, b, packed, *, use_catalog=True):
    k = of("CVehicleModData"); f = fields(k)
    mods = [(b.u("5I", o+f["name"]), b.u("I", o+f["modShopAvailability"])[0], o+f["7e5d1612"]) for o in b.rows(k)]
    elements = mod_rows(b, "CVehicleModElementData", ("name", "I"), ("079baba7", "I"), ("Asset", "Q"))
    resources = (s/"resources.tsv").read_text().splitlines()
    staged = {int(asset, 16): Path(file).stem for file, asset, *_ in (line.split("\t") for line in resources if line) if file.endswith(".zft")}
    names = {name: staged[asset] for name, _, asset in elements if asset in staged}
    joints = {name: joint for name, joint, _ in elements}
    items = list(own_items(s)); keys = names.keys() | {part for part, _, _ in items}
    family = of("CVehicleSpecData"); g = fields(family)
    h64 = lambda name: mmh3.hash64(name.encode(), signed=False)[0]
    car_list, donor_list, used, reserved = set(), None, Counter(), set()
    car_model, donor_model = h64(car), h64(donor) if donor else None
    car_families = set()
    for o in b.rows(family):
        model = b.u("Q", o+g["vehicleType"])[0]
        reserved.update(b.u("I", o+g[field])[0] for field in ("itemId", "gameName"))
        parts = hash_list(b, o+g["usableMods"])
        used.update(p for p in parts if p in keys)
        if model == car_model:
            car_list.update(parts)
            car_families.add(b.u("I", o+g["name"])[0])
        if model == donor_model:
            donor_list = (donor_list or set()).union(parts)
    lent = s/"own-lists.tsv"
    if lent.is_file():
        for line in filter(None, lent.read_text().splitlines()):
            fam, _, _, part = line.split("\t")
            part = int(part, 16); used[part] += 1
            if int(fam, 16) in car_families:
                car_list.add(part)

    show = lambda name: names.get(name, f"part {name:08x}")
    claims, donor_pages, own = [], [], []
    for (name, slot, item, _, category), shops, at in mods:
        if name in keys:
            claims.append(("name", name, show(name)))
            own.append((name, slot, category, shops, at))
        else:
            reserved.update((name, item))
            if donor_list is not None and name in donor_list:
                donor_pages.append((slot, category, shops))
    reserved.update(name for name, _, asset in elements if asset not in staged)
    own_rows = {(name, item) for (name, _, item, _, _), _, _ in mods if name in keys}
    item_uses = Counter(item for _, item in own_rows)
    own_labels = {"vsdk_part_"+names[part] for part, _, _ in items if part in names}
    reserved.update(joaat(label) for label in language_labels(s) if label not in own_labels)
    for part, item, label in items:
        claims.extend((("item", item, show(part)), ("label", label, show(part))))
    if claims:
        stock = stock_item_keys() if use_catalog else None
        clashes = part_key_conflicts(claims, (reserved | (stock or set()))-{0})
        clashes.extend(f"{show(name)} listed {count} times in car part lists" for name, count in used.items() if count > 1 and name in keys)
        clashes.extend(f"{show(part)} item {item:08x} does not match a part record" for part, item, _ in items if (part, item) not in own_rows)
        clashes.extend(f"own item {item:08x} used by {item_uses[item]} parts" for item in sorted({item for _, item, _ in items if item_uses[item] > 1}))
        say(not clashes, "workshop part keys are unique across the set", "WOR-005", "; ".join(clashes) or f"{len(own)} parts, {len(items)} own items and labels")
        say(stock is not None, "stock item catalog comparison", "WOR-005", "unverified" if stock is None else f"{len(stock):,} reserved keys and labels", soft=True)

    for name, slot, category, shops, at in own:
        if name not in car_list:
            continue
        slot_name = N.get(slot, f"{slot:08x}")
        page = donor_list is not None and has_workshop_page(slot, category, shops, donor_pages)
        detail = f"slot {slot_name}, category {category:08x}" if category else f"slot {slot_name}, no category"
        say(page, f"{show(name)} has a Euroform Automotive page", "WOR-005, E085", detail if donor_list is not None else f"{detail}, donor list unverified", soft=True)
        bumpers = bumper_joints(joints.get(e, 0) for e in hash_list(b, at))
        say(not bumpers, f"{show(name)} hangs clear of a bumper", "DAM-012, E082", ", ".join(bumpers), soft=True)

    left, percent = packed_room(packed)
    say(percent >= 5, "room in the packed vehicle table", "MET-002", f"{left:,} bytes left ({percent:.2f}% after the 25-byte padding reserve)", soft=True)


def metadata(s, car, donor):
    packed = (s/"startup.deflate").read_bytes(); body = zlib.decompressobj().decompress(packed); b = Body(body, [car])
    pools, head = b.t, struct.unpack_from("<Q", body, 40)[0]; end = min([p for _, n, p in pools if n and p > head]+[0x50000000+len(body)]); used = [x for x in struct.unpack_from(f"<{(end-head)//8}Q", body, head-0x50000000) if 0x50000000 < x < struct.unpack_from("<Q", body, 56)[0]]
    hit = [i for i, (_, n, p) in enumerate(pools, 1) if n and any(p <= x < p+n for x in (head, *used))]
    n = (s/"startup.deflate").stat().st_size; say(n == STORED, "the packed table has its final size", "MET-002", f"{n} bytes, the game's place holds {STORED}" if n != STORED else "")
    say(not hit, "the header's table lies outside every pool", "E085", f"pool {hit[0]} was written over it: the game stops while loading" if hit else "")
    have = {}
    for k, _, r in owned(body, car)[0]:
        have[k] = have.get(k, 0)+1
    need = {"type": "the game doesn't know the car", "body": "crash", "family": "crash", "object": "only wheels and driver are drawn", "wheels": "giant brakes, right rims inside out"}
    if donor in ("phoenix", "deviant") and "wheels" not in have:
        need.pop("wheels"); say(True, "wheels: the compiler scales the brakes and turns the right rims in the files of this donor", "E029")
    for k, why in need.items():
        say(have.get(k, 0) == 1, f"one {k} record", "LOA-001, E007", f"{have.get(k, 0)}: {why}" if have.get(k, 0) != 1 else "")
    say(have.get("look", 0) > 0, "at least one look", "WOR-001, E007", str(have.get("look", 0)), soft=True)
    k = of("CVehicleSpecData"); f = fields(k); me = mmh3.hash64(car.encode(), signed=False)[0]
    R = [(b.u("Q", o+f["vehicleType"])[0], b.u("I", o+f["itemId"])[0]) for o in b.rows(k)]
    mine = [i for m, i in R if m == me]
    own = {b.u("I", o+f["gameName"])[0] for o in b.rows(k) if b.u("Q", o+f["vehicleType"])[0] == me}
    say(not own & {joaat(donor)}, "no spec record carries the donor's name", "MET-009, E030", "CVehicleSpecData.gameName overrides the car's own name on the display" if own & {joaat(donor)} else "")
    if mine:
        n = sum(i == mine[0] for _, i in R)
        say(n == 1 and mine[0] != 0, "shop item of its own", "BUY-001", f"{mine[0]:08x} is shared with {n-1} other families: a shop takes the car for the donor" if n > 1 else f"{mine[0]:08x}", soft=True)
    h = (s/"sdk_addons/vehiclehandling.zmt").read_bytes(); n = h.count(struct.pack("<I", joaat(car)))
    say(n >= 1, "driving profile under its own name", "LOA-009, HAN-001", "" if n else "crash when the car is unloaded")
    p = s/f"sdk_addons/{car}_vehicleinfostr.zmt"
    if say_file(p, "MAT-002", "only a rough shell is drawn"):
        t = surfaces.table(p); say(len(t) >= 256, "material table with 256 rows or more", "MAT-002", str(len(t)))
        same = [(q.name.removesuffix("_vehicleinfostr.zmt").removesuffix("-info.bin"), len(twins.designs(p) & twins.designs(q)))
                for q in [DONORS/f"{donor}-info.bin", *sorted((s/"sdk_addons").glob("*_vehicleinfostr.zmt"))] if q != p and q.is_file()]
        same = [f"{n} as in {c}" for c, n in same if n]
        say(True, "names of the records of designs", "LOA-011", ", ".join(same)+": needs the loader's twins.rs, or stripes turn into one colour" if same else "all its own")
    say_file(s/f"sdk_addons/{car}_handlinginfo.zmt", "MET-006", "no difference seen (E007)", soft=True)
    workshop(s, car, donor, b, packed)


def say_file(p, ids, why, soft=False):
    ok = p.is_file(); say(ok, f"file {p.name}", ids, "" if ok else why, soft); return ok


def main():
    s, car, donor = Path(sys.argv[1]), sys.argv[2], (sys.argv+[None])[3]
    donor = donor or json.loads((s/"index.json").read_text()).get("donors", {}).get(car)
    print(f"{car} in {s}, donor {donor}")
    say(re.fullmatch("[a-z][a-z0-9_]*", car) is not None, "name of small letters and digits", "LOA-007", car)
    stock = donor if donor and (DONORS/f"{donor}.zft").is_file() else None
    maps = model_files(s/"sdk_addons", car, stock)
    if len(maps) == 3:
        places(s, car, stock, maps)
    if stock and "_hi" in maps:
        lamps(s, car, stock, maps); glass(maps); widths(maps); liveries(maps); stickers(maps); wheels(s, car)
    metadata(s, car, donor)
    print(f"{bad} failed, {warned} warnings"); return bad > 0


if __name__ == "__main__":
    sys.exit(main())
