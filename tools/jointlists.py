"""Channel 20 holds the joint numbers of a vertex: 1 byte, 1 number of 2 bytes, or with weights (channel 16) 4 bytes, 4 or 8 numbers of 2 bytes.
The joints each mesh section says it may use (144 bytes, one bit per joint) against the joints its vertices name. Read-only.
  jointlists.py CAR... | all          stock vehicles, all three files
  jointlists.py --model FILE.zft...   built models; a vertex on an unlisted joint is not drawn (E026)"""
import struct
import sys
from pathlib import Path

import numpy as np

from bytemap import TIERS, Map
from car import CARS, TYPES
from stations import JOINT


def sections(m):
    """for every geometry: (level, model, geometry, listed joints, joints the vertices name or None)"""
    d = m.ptr(0x18)
    for level in range(4):
        top = m.ptr(d+0x50+8*level)
        for i in range(m.u("H", top+8) if top is not None else 0):
            x = m.ptr(m.ptr(top)+8*i)
            n, lists = m.u("H", x+0x36), m.ptr(x+0x28)
            for k in range(m.u("H", x+0x10)):
                vb = m.ptr(m.ptr(m.ptr(x+8)+8*k)+8)
                decl, off, count = m.ptr(vb+64), m.u("Q", vb+24)-0x60000000, m.u("Q", m.ptr(vb+64)+312) >> 10
                width = m.v[decl+208+JOINT]
                named = None
                if width:
                    raw = np.frombuffer(m.p, "u1", width*count, off+struct.unpack_from("<I", m.v, decl+4*JOINT)[0]).reshape(count, width)
                    wide = width not in (1, 4)
                    named = set(np.unique(raw.copy().view("<u2") if wide else raw).tolist())
                listed = None
                if n:
                    bits = np.unpackbits(np.frombuffer(m.v, "u1", 144, lists+144*min(k, n-1)), bitorder="little")
                    listed = set(np.flatnonzero(bits).tolist())
                yield level, i, k, n, m.u("H", x+0x10), listed, named


def main(args):
    if args[:1] == ["--model"]:
        from checkcar import sections as split
        models = [(Path(f).stem, Map(Path(f).stem, *split(Path(f))[1:])) for f in args[1:]]
    else:
        models = [(c+t, Map(c+t)) for c in ([*CARS, *TYPES] if args == ["all"] else args) for t in TIERS]
    total = same = more = bad = 0
    for name, m in models:
        for level, i, k, n, g, listed, named in sections(m):
            if named is None or listed is None:
                continue
            total += 1; same += named | {0} == listed | {0}; more += named | {0} < listed | {0}
            if named-listed:
                bad += 1; print(f"{name} level {level} model {i} section {k} of {g} ({n} lists): not listed {sorted(named-listed)[:12]}")
    print(f"{total} sections: {same} list exactly the joints their vertices name (and joint 0), {more} list more, {bad} lack one")


if __name__ == "__main__":
    main(sys.argv[1:]) if sys.argv[1:] else sys.exit(__doc__)
