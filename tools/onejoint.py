"""Heads of the triangle lists of stock model files: does a mesh say that all its corners hang on one joint (MES-005)? Read-only.
  onejoint.py MODEL...     models as in the game (vitello, vitello_spoiler_01), each with its _mid and _hi file
Bit 31 is always set. Bit 29: one joint for all corners, its number in bits 16 to 28. Bit 30: set on both kinds. A mesh without bit 29 has a joint number at each corner."""
import struct, sys, tempfile
from collections import Counter
from pathlib import Path
from addparts import h64, model_file


def heads(fragment):
    """(level, head of the triangle list, word of its holder) of every mesh"""
    f = fragment
    for level in range(4):
        if struct.unpack_from("<Q", f.v, f.draw+80+8*level)[0]:
            lods = f.ptr(f.draw+80+8*level)
            for i in range(struct.unpack_from("<H", f.v, lods+8)[0]):
                m = f.ptr(f.ptr(lods)+8*i)
                for k in range(struct.unpack_from("<H", f.v, m+16)[0]):
                    h = f.ptr(f.ptr(f.ptr(m+8)+8*k)+64); at = struct.unpack_from("<Q", f.v, f.ptr(h)+24)[0]-0x60000000
                    yield level, struct.unpack_from("<I", f.p, at)[0], struct.unpack_from("<I", f.v, h+12)[0]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    from reference_fragment import ReferenceFragment
    for name in sys.argv[1:]:
        n = Counter()
        for tier in ("", "_mid", "_hi"):
            with tempfile.TemporaryDirectory() as t:
                p = Path(t)/(name+tier); p.write_bytes(model_file(f"{h64(name+tier):016x}")[3])
                n.update((f"{g >> 29:03b}", h >> 31, (g >> 16 & 0x1fff) if g >> 29 & 1 else None) for _, g, h in heads(ReferenceFragment(p)))
        one = sum(v for (b, _, _), v in n.items() if b[2] == "1"); print(f"{name}: {sum(n.values())} meshes, {one} on one joint ({len({j for b, _, j in n if b[2] == '1'})} joints); heads "+", ".join(f"{b}/{h}: {v}" for (b, h), v in sorted(Counter({k: sum(v for (b, h, _), v in n.items() if (b, h) == k) for k in {(b, h) for b, h, _ in n}}).items())))
