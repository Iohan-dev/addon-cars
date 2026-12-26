"""Copies the ray-tracing files (.zbft, resource type 17) of the seven cars out of the game, read-only, to the donor folder.
They sit in pack/core_bvh4/core_bvh4.rpf, three per car, under the hash of the model name with "", "_mid" or "_hi"."""
import re
import struct
import subprocess
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor

import mmh3

from car import CARS
from locations import DONORS, EXE, GAME, ROOT, WORK

RTREAD, ARCHIVE = ROOT/"tools/rtread/target/release/rtread", GAME/"pack/core_bvh4/core_bvh4.rpf"
names = {f"{mmh3.hash64((c+t).encode(), signed=False)[0]:016x}": c+t for c in (sys.argv[1:] or CARS) for t in ("", "_mid", "_hi")}


def rtread(base, *args):
    return subprocess.run([RTREAD, EXE, ARCHIVE, base, *args], capture_output=True, text=True, check=True).stdout


def unpack(stored, size):
    """16 zero bytes, then one zlib stream or raw piece per 64 KiB, each starting at a multiple of 16."""
    out, at = bytearray(), 16
    while at < len(stored) and len(out) < size:
        if stored[at:at+2] == b"\x78\xda":
            d = zlib.decompressobj()
            out += d.decompress(stored[at:], size-len(out))
            at = len(stored)-len(d.unused_data)
        else:
            n = min(size-len(out), 0x10000)
            out += stored[at:at+n]
            at += n
        at = (at+15) & ~15
    if any(stored[:16]) or len(out) != size:
        raise ValueError(f"unpacked {len(out)} of {size}")
    return bytes(out)


def copy(row):
    base, number, name, q = row
    raw = WORK/f"{names[name]}.bft"
    rtread(base, "raw", number, raw)
    q = int(q, 16)
    v, p = q & 0xffffffff, q >> 32
    body = unpack(raw.read_bytes(), (v & ~15)+(p & ~15))
    raw.unlink()
    (DONORS/(names[name]+".zbft")).write_bytes(struct.pack("<4s4BII", b"RSC8", (v & 15) << 4 | p & 15, 0x1f, 0, 0, v, p)+body)
    return f"{names[name]}: {v & ~15} + {p & ~15} bytes"


found = re.findall(r"base (\S+) row (\d+) name (\S+) .*?\(\"(0x[0-9a-f]+)\", 17\)", rtread("0", "find", *names))
with ThreadPoolExecutor() as pool:
    print(*pool.map(copy, found), sep="\n")
print(len(found), "of", len(names))
