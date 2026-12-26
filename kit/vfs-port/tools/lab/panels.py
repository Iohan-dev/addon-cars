"""Opening angles of the lids and doors of each car in a run, from its drive log. Usage: panels.py RUN [VIEW...]
One line per car, step and view: top speed, widest angle and last angle per panel, in degrees from the first sample."""
import collections, math, re, sys
import numpy as np
from pathlib import Path

def turn(x, y, z):  # rotation order 2: z, x, y
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])@np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])@np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])

def samples(log):
    base = {}
    for line in open(log, errors="replace"):
        m = re.search(r"wheels=(\S+) step=(\d+) lids (\S+) (\d+) (\S+) (.*)", line)
        if not m: continue
        car, step, view, at, speed, rest = m.groups()
        r = {k: turn(*map(float, v.split(","))) for k, v in (p.split("=") for p in rest.split()) if k not in ("pos", "health")}
        body = r.pop("chassis"); out = {}
        for k, x in r.items():
            rel = body.T@x; first = base.setdefault((car, k), rel)
            out[k] = math.degrees(math.acos(max(-1, min(1, (np.trace(first.T@rel)-1)/2))))
        yield car, int(step), view, int(at), float(speed), out

if __name__ == "__main__":
    log = Path(sys.argv[1])/"mods/.pengvin/logs/phoenix-drive.log"; rows = collections.OrderedDict()
    for car, step, view, at, speed, a in samples(log):
        if len(sys.argv) > 2 and not view.startswith(tuple(sys.argv[2:])): continue
        e = rows.setdefault((car, step, view), [0, {}, {}]); e[0] = max(e[0], speed); e[2] = a
        for k, x in a.items(): e[1][k] = max(e[1].get(k, 0), x)
    for (car, step, view), (v, widest, last) in rows.items():
        print(car, step, view, f"top={v:.1f}", "widest", *(f"{k}={x:.1f}" for k, x in widest.items()), "last", *(f"{k}={x:.1f}" for k, x in last.items()))
