"""What the vertices of the breakable panes carry. Read-only.
  panes.py CAR... | all | --model FILE.zft...   per window: numbers in the first byte of channel 24, last byte of channel 25, whether channels 29 to 31 are in use"""
import sys
from pathlib import Path

import numpy as np

import car as cars, stations
from anatomy import joints
from bytemap import Map
from checkcar import sections
from locations import DONORS

GLASS = 0xfa9cc069


def panes(m):
    """for every joint with glass on it: (joint, {channel: bytes of its vertices})"""
    names = [n for n, _ in joints(m)]; out = {}
    for _, kind, n, ch, _ in stations.surfaces(m.v, m.p, [0]):
        if kind == GLASS and stations.JOINT in ch and 24 in ch:
            j = stations.joint_of(m.p, n, ch)
            for k in np.unique(j):
                out.setdefault(names[k], []).append({c: np.frombuffer(m.p, "u1", n*ch[c][1], ch[c][0]).reshape(n, -1)[j == k] for c in (24, 25, 26, 29, 30, 31) if c in ch})
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    files = [Path(f) for f in a[1:]] if a[0] == "--model" else [DONORS/f"{c}_hi.zft" for c in (cars.CARS+cars.TYPES if a == ["all"] else a)]
    seen = {}
    for f in files:
        _, v, g = sections(f); print(f.stem)
        for joint, parts in sorted(panes(Map(f.stem, v, g)).items()):
            first = sorted({int(x) for p in parts for x in np.unique(p[24][:, 0])}); last = sorted({int(x) for p in parts for x in np.unique(p[25][:, 3])}); rest = sorted({int(x) for p in parts for x in np.unique(p[24][:, 3])})
            used = [c for c in (26, 29, 30, 31) if any(c in p and p[c].any() for p in parts)]; seen.setdefault(joint, set()).update(first)
            print(f"  {joint}: channel 24 first {first} last {rest}, channel 25 last {last[:8]}, filled {used}")
    if len(files) > 1:
        print("first byte of channel 24 in all files:", ", ".join(f"{j} {sorted(x)}" for j, x in sorted(seen.items())))
