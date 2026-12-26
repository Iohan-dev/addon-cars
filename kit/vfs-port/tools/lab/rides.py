"""Drives of a scripted driver (views trynpc, ride1, ride2): how far, stuck, crashes. Usage: rides.py RUN...
Stuck: 25 s standing with no vehicle within 15 m ahead. Crash: 3 m/s lost within 0.5 s and engine or body health falls."""
import math, re, sys
from pathlib import Path

ROW = re.compile(r"wheels=(\S+) .*ride (\w+) (\d+) at=([-\d.]+),([-\d.]+),([-\d.]+) turn=\S+ v=([-\d.]+) health=([-\d.]+) body=([-\d.]+) cars=(\d+) ahead=([-\d.]+) driver=(\w+)")


def main():
    for run in sys.argv[1:]:
        folder = Path("build/lab/runs")/run; text = folder.with_name(run+".log").read_text(errors="replace")
        m = re.search(r"extra add-ons: (.*)", text); names = dict(x.split("=") for x in m[1].split(", ") if "=" in x) if m else {}
        cars = {}
        for line in (folder/"mods/.pengvin/logs/phoenix-drive.log").read_text(errors="replace").splitlines():
            if r := ROW.search(line):
                cars.setdefault(r[1], []).append((r[2], int(r[3])/1000, *map(float, r.group(4, 5, 6, 7, 8, 9)), int(r[10]), float(r[11]), r[12] == "true"))
        for item, rows in cars.items():
            rows = [r for i, r in enumerate(rows) if any(x[-1] for x in rows[:i+1])]  # from the moment the driver sits
            if len(rows) < 2:
                print(f"{run} {names.get(item, item)}: no driver"); continue
            way = stand = longest = crashes = time = 0; hits = []
            for a, b in zip(rows, rows[1:]):
                dt = b[1]-a[1] if a[0] == b[0] else 0.5; step = math.dist(a[2:5], b[2:5]); time += dt; way += step if step < 40 else 0
                stand = 0 if b[5] > 0.5 or 0 < b[9] < 15 else stand+dt; longest = max(longest, stand)
                if a[5]-b[5] >= 3 and dt < 0.8 and (b[6] < a[6] or b[7] < a[7]):
                    crashes += 1; hits.append(f"{b[0]} {b[1]:.0f} s {a[5]:.0f}->{b[5]:.0f} m/s")
            print(f"{run} {names.get(item, item):9} {time:4.0f} s, {way:4.0f} m, fastest {max(r[5] for r in rows):4.1f} m/s, longest stand alone {longest:3.0f} s, crashes {crashes} {hits}, "
                  f"cars within 100 m {min(r[8] for r in rows)} to {max(r[8] for r in rows)}, health {rows[-1][6]:.2f} body {rows[-1][7]:.2f}, driver seated {sum(r[-1] for r in rows)}/{len(rows)}")


if __name__ == "__main__":
    main()
