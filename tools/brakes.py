"""Do the last two numbers of the wheel table (927fe2cb, d6dd74db) describe the brake disc? Read-only.
  brakes.py CAR...    per wheel: table numbers beside the full width and radius of the smallest collision disc at that wheel joint"""
import json, re, subprocess, struct, sys
from pathlib import Path
import numpy as np
from car import fragment
from bytemap import Map
from anatomy import joints
from checkcar import world

HERE = Path(__file__).parent


def table(car):
    out = subprocess.run([sys.executable, HERE/"meta.py", "--catalog", car], capture_output=True, text=True, cwd=HERE).stdout
    rows = re.findall(r"wheelBone +(\S+)\s+wheelWidth +(\S+)\s+wheelRadius +(\S+)\s+rimWidth +(\S+)\s+rimRadius +(\S+)\s+927fe2cb +(\S+)\s+d6dd74db +(\S+)", out)
    return [(r[0], *map(float, r[1:])) for r in rows]


def discs(f):
    """(centre, full width, radius) of every disc and cylinder in the whole-car collision"""
    v = f.v; comp = f.ptr(f.ptr(16)+32); n = struct.unpack_from("<H", v, comp+152)[0]; bo, ma = f.ptr(comp+112), f.ptr(comp+120)
    for i in range(n):
        if not struct.unpack_from("<Q", v, bo+8*i)[0]:
            continue
        b = f.ptr(bo+8*i)
        hi, lo = (np.array(struct.unpack_from("<3f", v, b+k)) for k in (32, 48)); half = (hi-lo)/2
        m = np.frombuffer(bytes(v[ma+64*i:ma+64*i+64]), "<f4").reshape(4, 4)[:, :3]
        if abs(half[1]-half[2]) < 1e-4 and half[0] < half[1]:
            yield (hi+lo)/2@m[:3]+m[3], 2*half[0], half[1]


def main():
    good = total = 0
    for car in sys.argv[1:]:
        f = fragment(car); m = Map(car); J = [n for n, _ in joints(m)]; W = world(m); D = list(discs(f))
        for bone, *n in table(car):
            name = bone if not re.fullmatch("[0-9a-f]{8}", bone) else next((j for j in J if "%08x" % __import__("meta").joaat(j) == bone), bone)
            near = [d for d in D if name in J and np.linalg.norm(d[0]-W[J.index(name)]) < .15]
            if not near:
                print(car, name, "no disc at this joint"); continue
            c, w, r = min(near, key=lambda d: d[2]); total += 1; ok = abs(w-n[4]) < .002 and abs(r-n[5]) < .002; good += ok
            print(f"{car} {name}: table {n[4]:.3f} {n[5]:.3f}  disc {w:.3f} {r:.3f} {'same' if ok else 'DIFFERENT'}")
    print(f"{good} of {total} the same")


if __name__ == "__main__":
    main()
