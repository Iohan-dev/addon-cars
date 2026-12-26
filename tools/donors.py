"""Which copied stock vehicle fits a new car? Sizes, doors, engine, lids and lamps of each; read-only.
  donors.py [WHEELBASE [TRACK]]   in metres: sorted by how near the donor comes, with the scale the body would get
Copy more vehicles first with stock.py NAME. Track: middle of the left to middle of the right front wheel. Length, width, height: collision box."""
import struct, sys
from locations import DONORS
from anatomy import joints
from bytemap import Map
from checkcar import sections, world
import stations

rows = []
for p in sorted(DONORS.glob("*_hi.zft")):
    car = p.name[:-7]
    f, v, d = sections(p); m = Map(car, v, d); J = {n: x.tolist() for (n, _), x in zip(joints(m), world(m))}; W = {n[6:]: J[n] for n in J if n in ("wheel_lf", "wheel_rf", "wheel_lr")}
    if not {"lf", "rf", "lr"} <= set(W):
        rows.append((9, car, "no four wheels: not for newcar.py")); continue
    comp = f.ptr(f.ptr(16)+32); lo, hi = (struct.unpack_from("<3f", f.v, comp+k) for k in (32, 48)); size = [abs(a-b) for a, b in zip(hi, lo)]
    base, track = W["lf"][1]-W["lr"][1], W["rf"][0]-W["lf"][0]; doors = sum(n in J for n in ("door_dside_f", "door_pside_f", "door_dside_r", "door_pside_r"))
    end = lambda n: "-" if n not in J else "front" if J.get(n+"_mesh", J[n])[1] > 0 else "rear"
    try:
        lamps = len(stations.catalogue(car)[0])
    except Exception:
        lamps = "?"
    miss = abs(float(sys.argv[1])/base-1)+(abs(float(sys.argv[2])*base/float(sys.argv[1])/track-1) if len(sys.argv) > 2 else 0) if len(sys.argv) > 1 else 0
    rows.append((miss, car, f"wheelbase {base:.2f}  track {track:.2f}  box {size[1]:.2f} x {size[0]:.2f} x {size[2]:.2f}  doors {doors}  seats {sum(n.startswith('seat_') and n[-2:] in ('_f', '_r') and n.count('_') == 2 for n in J)}  engine lid {end('bonnet'):5s}  storage {end('boot'):5s}  glow points {lamps}"
                 + (f"  scale {base/float(sys.argv[1]):.3f}" if len(sys.argv) > 1 else "")))
for miss, car, text in sorted(rows):
    print(f"{car:14s}{text}")
