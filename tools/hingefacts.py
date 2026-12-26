"""What the compiler must know about a stock vehicle's doors and lids before it can hang new ones there. Read-only.
  hingefacts.py CAR... | all        joints, parents, opening limits and table sizes
  hingefacts.py --json CAR...       the block "hinges" for donorfacts.py (Vehicle Forge's door_hinges.TABLES)
A door or lid needs: a joint of its own name, a fragment group with one collision child, and one row in the table of joint limits (0x90 of the drawable)."""
import json, math, struct, sys

import numpy as np

import car as cars
from bytemap import Map
from locations import DONORS
from reference_fragment import ReferenceFragment
from schema import joaat

DOORS = ("door_dside_f", "door_pside_f", "door_dside_r", "door_pside_r")
LIDS = ("bonnet", "boot")
NO_DOORS = ("sanchez",)                                # nothing on it opens


def facts(car):
    from anatomy import joints
    f = ReferenceFragment(DONORS/f"{car}.zft"); v, ptr = f.v, f.ptr; w = lambda o, t="H": struct.unpack_from("<"+t, v, o)[0]
    m = Map(car); names = [n for n, _ in joints(m)]; parent = {n: (names[p] if p is not None and 0 <= p < len(names) else None) for n, p in zip(names, (w(ptr(ptr(f.draw+24)+40)+80*i+70) for i in range(len(names))))}
    limit = ptr(f.draw+144); n = w(limit+40, "I"); rows = {w(a+32, "I"): struct.unpack_from("<8f", v, a) for a in range(ptr(limit+48), ptr(limit+48)+48*n, 48)}
    extra = ptr(56); shapes = ptr(extra); count = w(extra+16, "I"); hung = [w(shapes+64*i+56, "I") for i in range(count)]
    groups = {}; g = ptr(32)
    for i in range(w(52)):
        at = g+112*i; joint, _, first, up, size, start, end = struct.unpack_from("<7H", v, at+16); groups[names[joint]] = (names[struct.unpack_from("<H", v, g+112*up+16)[0]] if up != 65535 else None, end-start)
    return dict(car=car, names=names, parent=parent, limits=n, rows=rows, groups=groups, counts=dict(bones=len(names), limits=n, groups=w(52), children=w(54), shapes=count), hung=hung)


def opening(row):
    """(axis, sign, degrees) of the one stop that differs from the closed joint; the table keeps three lower, three upper stops with a gap"""
    out = []
    for k, x in enumerate(row):
        if k % 4 != 3 and abs(x) > .02:
            out.append(("xyz"[k % 4], round(math.degrees(x), 1)))
    return out


SEATS = [n for c in ("lf", "rf") for n in (f"seat_base_{c}_mover", f"seat_base_{c}", f"seat_recline_{c}_mover", f"seat_back_{c}")]+["seat_dside_f", "seat_pside_f"]


def table(car):
    """what door_hinges.py, panels.py and vehicle_glass.py hold for the donors they know, for any other"""
    F = facts(car); by = {"door_left": DOORS[0], "door_right": DOORS[1], "hood": "bonnet_mesh", "trunk": "boot_mesh", "door_left_rear": DOORS[2], "door_right_rear": DOORS[3]}
    signs, angle, hung, visual, names, up = {}, {}, {}, {}, F["names"], F["parent"]
    for role, j in by.items():
        lid = j.replace("_mesh", "")
        if j not in names or joaat(lid) not in F["rows"]:
            continue
        stops = opening(F["rows"][joaat(lid)])
        if len(stops) != 1 or stops[0][0] != ("x" if role in ("hood", "trunk") else "z"):
            print(f"{car}: {j} opens another way ({stops}), left out", file=sys.stderr); continue
        k = max(range(8), key=lambda k: abs(F["rows"][joaat(lid)][k]) if k % 4 != 3 else 0); x = F["rows"][joaat(lid)][k]
        signs[role], angle[role], hung[role] = int(np.sign(x)), math.degrees(abs(x)), F["hung"].count(joaat(lid)); visual[j] = up[j]
    chain = [n for n in ("chassis", "interior", *visual, *visual.values(), "handle_dside_f", "handle_pside_f", *SEATS) if n in names and n is not None]
    fragment = ReferenceFragment(DONORS/f"{car}.zft"); g, windows = fragment.ptr(32), {}
    for i in range(F["counts"]["groups"]):
        joint, = struct.unpack_from("<H", fragment.v, g+112*i+16); start, = struct.unpack_from("<H", fragment.v, g+112*i+26)
        if names[joint].startswith("window") or names[joint].startswith("windscreen"):
            windows[start] = names[joint]
    owners = {n: F["groups"][n][0] for n in ("chassis", *visual, *visual.values()) if n in F["groups"]}
    return dict(signs=signs, lids={r: angle[r] for r in ("hood", "trunk") if r in angle}, door=angle.get("door_left", 72), doors={r: a for r, a in angle.items() if r.startswith("door")}, **F["counts"], attached={"door": 0, **hung},
                visual={j: p for j, p in visual.items() if p != "chassis"}, parents={n: up[n] for n in chain}, owners=owners, windows=windows)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    if a[0] == "--json":
        print(json.dumps({c: table(c) for c in a[1:]}, indent=1)); sys.exit()
    for c in cars.CARS+cars.TYPES if a == ["all"] else a:
        F = facts(c); print(c, F["counts"])
        for j in (*DOORS, *LIDS, "bonnet_mesh", "boot_mesh", "door_droop_dside_f"):
            if j in F["names"]:
                print(f"  {j:18} under {F['parent'][j]}, group {F['groups'].get(j)}, opens {opening(F['rows'][joaat(j)]) if joaat(j) in F['rows'] else 'no limit'}, {F['hung'].count(joaat(j))} shapes")
