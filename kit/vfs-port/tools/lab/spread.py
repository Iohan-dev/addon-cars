"""Does the place of impact explain the damage? Crash views wear1 to wear3, from the drive log. Usage: spread.py RUN...
One line per crash, then a straight-line fit of the lost engine health on left offset, angle and speed before the hit."""
import re, sys
from pathlib import Path

import numpy as np

ROW = re.compile(r"wheels=(\S+) step=(\d+) lids (wear\d)\S* (\d+) (\S+) .*pos=([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+) health=([-\d.]+)")


def crashes(run):
    folder = Path("build/lab/runs")/run; m = re.search(r"extra add-ons: (.*)", folder.with_name(run+".log").read_text(errors="replace"))
    names = dict(x.split("=") for x in m[1].split(", ") if "=" in x) if m else {}; part = []; last = None
    for line in (folder/"mods/.pengvin/logs/phoenix-drive.log").read_text(errors="replace").splitlines():
        if r := ROW.search(line):
            key = r[1], r[2]
            if key != last and part:
                yield names.get(last[0], last[0]), part; part = []
            last = key; part.append(tuple(map(float, r.group(4, 5, 6, 7, 9, 10))))  # ms, speed, ahead, left, angle, health
    if part:
        yield names.get(last[0], last[0]), part


def main():
    X, y, where = [], [], []
    for run in sys.argv[1:]:
        for car, p in crashes(run):
            hit = next((i for i in range(1, len(p)) if p[i-1][1] > 15 and p[i][1] < 0.6*p[i-1][1]), None)
            if hit is None:
                print(run, car, "no hit"); continue
            before, lost = p[hit-1], 1-min(q[5] for q in p[hit:])
            angle = (before[4]+np.pi) % (2*np.pi)-np.pi
            print(f"{run} {car:9} hit after {p[hit][2]:6.1f} m, left {before[3]:6.2f} m, angle {np.degrees(angle):6.2f}, {before[1]:.1f} m/s, engine lost {lost:.2f}")
            X.append((before[3], angle, before[1])); y.append(lost); where.append(p[hit][2])
    if len(y) < 8:
        return
    X, y, where = np.array(X), np.array(y), np.array(where); same = abs(where-np.median(where)) < 6; X, y = X[same], y[same]
    A = np.c_[np.ones(len(y)), (X-X.mean(0))/np.maximum(X.std(0), 1e-9)]; fit = A@np.linalg.lstsq(A, y, rcond=None)[0]; var = ((y-y.mean())**2).sum()
    out = [y[i]-A[i]@np.linalg.lstsq(np.delete(A, i, 0), np.delete(y, i), rcond=None)[0] for i in range(len(y))]
    print(f"{len(y)} of {len(same)} crashes at the same obstacle; lost health {y.min():.2f} to {y.max():.2f}; explained: {1-((y-fit)**2).sum()/var:.0%}, checked by leaving out one: {1-(np.array(out)**2).sum()/var:.0%}")
    for k, n in enumerate(("left", "angle", "speed")):
        print(f"  {n}: spread {np.ptp(X[:, k]):.3f}, correlation {np.corrcoef(X[:, k], y)[0, 1]:+.2f}")


if __name__ == "__main__":
    main()
