"""Numbers of one or more game runs, car by car, from the drive log. Usage: measure.py RUN... (names or folders)
With several runs: the value in each, then the spread (largest minus smallest). An effect counts only if it is larger."""
import collections
import re
import sys
from pathlib import Path

import numpy as np

from panels import samples, turn


def driving(name, rows):
    """Numbers of one driven view: rows of (ms, m/s, ahead, left, up, heading), 100 ms apart"""
    t, v, f, l, u, h = np.array(rows).T; t = t/1000; out = {}
    if name == "sprint":
        go = v > .5
        if not go.any():
            return {"never moved": 1.}
        a = int(np.argmax(go)); top = int(np.argmax(v))
        for x in (10, 20, 27.8, 40):
            if (v[a:top+1] >= x).any():
                out[f"0 to {x:g} m/s s"] = t[a+int(np.argmax(v[a:top+1] >= x))]-t[a]
        out["speed after 3 s m/s"] = float(np.interp(t[a]+3, t, v)); out["highest speed m/s"] = v[top]
        low = np.nonzero(v[top:] < 1)[0]
        b = top+int(np.argmax(v[top:] < .97*v[top]))
        if len(low):
            e = top+int(low[0]); d = float(np.hypot(f[e]-f[b], l[e]-l[b])); out["braking m/s2"] = v[b]**2/2/d if d > 1 else float("nan")
        out["sideways drift m"] = float(l[top]-l[a]); 
    elif name.startswith(("circle", "crawl")):
        k = (t > 4.5) & (t < 7) & (v > 1)
        if k.sum() > 5:
            w = np.polyfit(t[k], np.unwrap(h[k]), 1)[0]; m = float(v[k].mean())
            out |= {"speed m/s": m, "turning rate rad/s": abs(w), "radius m": m/abs(w) if abs(w) > .01 else float("nan"), "sideways m/s2": m*abs(w)}
    out["height range cm"] = 100*float(np.ptp(u[t > 1]))
    return out


def measure(run):
    log = Path(run)/"mods/.pengvin/logs/phoenix-drive.log"
    out = collections.defaultdict(collections.OrderedDict)
    first, spots, rammed, drives = {}, {}, {}, collections.defaultdict(list)
    for car, step, view, at, speed, angles in samples(log):
        base = re.sub(r"\d+$", "", view)
        m = out[car]
        m[f"{base}: top speed m/s"] = max(m.get(f"{base}: top speed m/s", 0), speed)
        for k, x in angles.items():
            m[f"{base}: widest {k} deg"] = max(m.get(f"{base}: widest {k} deg", 0), x)
    for line in open(log, errors="replace"):
        if c := re.search(r"wheels=(\S+) step=(\d+) cage (\S+) (\d+)(?: windows=\d+)? rot=(\S+) health=(\S+) body=(\S+) (.*)", line):
            car, step, view, at, rot, health, body, rest = c.groups()
            r = turn(*map(float, rot.split(",")))
            p = {k: r.T@np.array([float(x) for x in v.split(",")]) for k, v in (q.split("=") for q in rest.split())}
            out[car][f"{view}: engine health left"] = float(health)
            out[car][f"{view}: body health left"] = float(body)
            for k in p:
                out[car][f"{view}: {k} moved cm"] = 100*float(np.linalg.norm(p[k]-first.setdefault((car, k), p[k])))
        elif h := re.search(r"wheels=(\S+) step=\d+ (hood|nose) (\d+) ped=(\S+) bonnet=([-\d.]+),\S+ boot=([-\d.]+),\S+ chassis=([-\d.]+)", line):
            car, view, at, ped, bonnet, boot, body = h.groups()
            if int(at) < 1500:  # the player is still being placed
                continue
            spot = np.array([float(x) for x in ped.split(",")])
            spot0, body0 = spots.setdefault((car, view), (spot, float(body)))
            if (car, view) in rammed or abs(float(body)-body0) > .02 or np.linalg.norm(spot-spot0) > 3:
                rammed.setdefault((car, view), int(at))  # nobody drives in these views, so something hit the car (aeroplanes taxi over the apron); the player may step aside
                continue
            for k, x in (("bonnet", bonnet), ("boot", boot)):
                key = f"{view}: {k} opened to deg"
                out[car][key] = max(out[car].get(key, 0), abs(np.degrees(float(x)-float(body))))
        elif r := re.search(r"wheels=(\S+) step=\d+ door (\S+) \d+ door=(\S+) chassis=(\S+)", line):
            door, body = (turn(*map(float, x.split(","))) for x in r.groups()[2:]); own = body.T@door; key = "driver's door opened to deg"
            shut = first.setdefault((r[1], "door"), own); angle = np.degrees(np.arccos(np.clip((np.trace(shut.T@own)-1)/2, -1, 1)))
            out[r[1]][key] = max(out[r[1]].get(key, 0), float(angle))
        elif s := re.search(r"bones=(\S+) step=0 .*?head=(\S+) .*?pelvis=(\S+)", line):
            for k, v in (("head", s[2]), ("pelvis", s[3])):
                for axis, x in zip(("ahead", "left", "up"), v.split(",")):
                    out[s[1]][f"seated after step 0: {k} {axis} cm"] = 100*float(x)
        elif d := re.search(r"wheels=(\S+) step=\d+ drive (\S+) (\d+) v=(\S+) at=(\S+) turn=(\S+)", line):
            drives[d[1], d[2]].append([float(d[3]), float(d[4]), *map(float, d[5].split(",")), float(d[6])])
    for (car, view), rows in drives.items():
        out[car].update({f"{view}: {k}": x for k, x in driving(view, rows).items()} if len(rows) > 5 else {})
    for (car, view), at in rammed.items():
        print(f"{Path(run).name}: {car} was rammed {at/1000:.1f} s into the {view} view; its later numbers are left out")
    return out


if __name__ == "__main__":
    runs = [measure(r if Path(r).exists() else Path(__file__).resolve().parents[2]/"build/lab/runs"/r) for r in sys.argv[1:]]
    for car in runs[0]:
        print(f"== {car}")
        for key in runs[0][car]:
            v = [r.get(car, {}).get(key, float("nan")) for r in runs]
            print(f"{key:44}", *(f"{x:8.2f}" for x in v), f"  spread {max(v)-min(v):.2f}" if len(v) > 1 else "")
