"""How many bytes a joint number takes in each section of a model, against the highest number in it. Read-only.
  widths.py CAR... | all      one line per vehicle and file, then the rule over all
and whether bit 17 of the first meshlet word, by which the game tells the two widths apart, agrees with the width.
A section either weights its vertices (4 to 16 bytes) or hangs each vertex on one joint (1 or 2 bytes)."""
import struct, sys
from pathlib import Path

import numpy as np

import car as cars
from edits import wide
from locations import DONORS
from reference_fragment import ReferenceFragment

PHYSICAL = 0x60000000


def sections(f):
    """(level, section, bytes per vertex, highest joint number) of each section with one joint per vertex"""
    for lod in range(4):
        if not struct.unpack_from("<Q", f.v, f.draw+80+8*lod)[0]:
            continue
        models = f.ptr(f.draw+80+8*lod); n = 0
        for k in range(struct.unpack_from("<H", f.v, models+8)[0]):
            model = f.ptr(f.ptr(models)+8*k)
            for s in range(struct.unpack_from("<H", f.v, model+16)[0]):
                vb = f.ptr(f.ptr(f.ptr(model+8)+8*s)+8); decl = f.ptr(vb+64); w = f.v[decl+208+20]
                if w in (1, 2):
                    count = struct.unpack_from("<Q", f.v, decl+312)[0] >> 10; start = struct.unpack_from("<Q", f.v, vb+24)[0]-PHYSICAL+struct.unpack_from("<I", f.v, decl+4*20)[0]
                    yield lod, n, w, int(np.frombuffer(f.p, f"<u{w}", count, start).max())
                n += 1


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    total, odd, flags = 0, 0, 0
    for c in ([*cars.CARS, *cars.TYPES] if sys.argv[1] == "all" else sys.argv[1:]):
        for t in ("", "_mid", "_hi"):
            f = ReferenceFragment(DONORS/f"{c}{t}.zft"); rows = list(sections(f)); wrong = [r for r in rows if (r[3] > 255) != (r[2] == 2)]
            print(f"{c}{t}: {sum(r[2] == 1 for r in rows)} sections with one byte, {sum(r[2] == 2 for r in rows)} with two"); total += len(rows); odd += len(wrong)
            flags += sum(bool(f.p[struct.unpack_from("<Q", f.v, at)[0]-PHYSICAL+2] & 2) != (w == 2) for at, w in wide(f.v) if w in (1, 2))
    print(f"{total} sections, {odd} break the rule: two bytes only when a number is above 255")
    print(f"{flags} sections whose flag disagrees with the width")
