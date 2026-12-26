"""Read-only: direct calls, jumps and pointers to functions of the game file. Usage: callers.py RVA_HEX..."""
import struct, sys
import numpy as np
from locations import EXE

d = np.memmap(EXE, np.uint8, "r")
head = d[:0x1000].tobytes()
pe = struct.unpack_from("<I", head, 0x3c)[0]
count, opt = struct.unpack_from("<H", head, pe+6)[0], struct.unpack_from("<H", head, pe+20)[0]
base = struct.unpack_from("<Q", head, pe+24+24)[0]
targets = [int(x, 16) for x in sys.argv[1:]]
for i in range(count):
    h = pe+24+opt+40*i
    name, (vs, va, rs, ro), flags = head[h:h+8].rstrip(b"\0").decode(), struct.unpack_from("<4I", head, h+8), struct.unpack_from("<I", head, h+36)[0]
    if flags & 0x20000000:
        b = d[ro:ro+rs]
        for op, kind in ((0xe8, "call"), (0xe9, "jump")):
            k = np.nonzero(b[:-5] == op)[0]
            rel = sum(b[k+1+j].astype(np.int64) << 8*j for j in range(4))
            to = k+va+5+np.where(rel >= 1 << 31, rel-(1 << 32), rel)
            for x in targets:
                hit = k[to == x]+va
                if len(hit): print(f"{x:#x} {kind} x{len(hit)}", *map(hex, hit[:40].tolist()))
    elif ro % 8 == 0:
        b = d[ro:ro+rs//8*8].view("<u8")
        for x in targets:
            hit = np.nonzero(b == x+base)[0]
            if len(hit): print(f"{x:#x} pointer in {name}", *(hex(int(k)*8+va) for k in hit[:10]))
