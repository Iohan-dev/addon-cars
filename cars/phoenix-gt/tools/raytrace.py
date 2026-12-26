"""Ray-tracing structures (type 17, `.#bft`) for the GT, served from our add-on device.

Every stock vehicle has three: `<model>`, `<model>_hi`, `<model>_mid` in
`pack/core_bvh4/core_bvh4.rpf`. They hold the geometry the game ray traces
(shadows, reflections, lighting). First pass: the stock Phoenix structures,
whose proportions match the GT (wheelbase 2.73 vs 2.76 m), are converted from
their stored archive form to loose RSC8 files under the GT names. The game
archive is only read (by `vehicle-research/tools/rtread`); nothing is written to it.

    python3 -B tools/raytrace.py <stock dir> <startup set>

`<stock dir>` holds `phoenix{,_hi,_mid}.stored` from `rtread ... raw`.
"""
import hashlib
import json
import struct
import sys
import zlib
from pathlib import Path

SUFFIXES = ("", "_hi", "_mid")
# Measured in core_bvh4.rpf, nested archive c43d6c99825575e2 (rows 81, 24, 53):
# stored size, sha256 of the stored bytes, and the resource descriptor q
# (low word virtual, high word physical; size in the bits above the low four).
STOCK = {
    "": (9072, 0x00020006000000d0),
    "_hi": (467440, 0x006f000600000160),
    "_mid": (327840, 0x004e000600000220),
}
EXTENSION = ".zbft"  # `.#bft` with the platform letter Forge uses for `.zft`.
TYPE = 17


def mmh3_64(name):
    import mmh3
    return mmh3.hash64(name.encode(), signed=False)[0]


def unpack(stored, size):
    """The 16-byte prefix, then one zlib member or raw chunk per 64 KiB block."""
    if stored[:16] != bytes(16):
        raise ValueError("unexpected stored prefix")
    out, p = bytearray(), 16
    while p < len(stored) and len(out) < size:
        if stored[p:p + 2] == b"\x78\xda":
            d = zlib.decompressobj()
            out += d.decompress(stored[p:], size - len(out))
            if not d.eof:
                raise ValueError("damaged zlib member")
            p += len(stored) - p - len(d.unused_data)
        else:
            n = min(size - len(out), 0x10000)
            out += stored[p:p + n]
            p += n
        p = (p + 15) & ~15
    if len(out) != size or p != len(stored):
        raise ValueError(f"unpacked {len(out)} of {size}, used {p} of {len(stored)}")
    return bytes(out)


def loose(stored, q):
    v, p = q & 0xffffffff, q >> 32
    vs, ps = v & ~15, p & ~15
    body = unpack(stored, vs + ps)
    version = ((v & 15) << 4) | (p & 15)
    return struct.pack("<4s4BII", b"RSC8", version, 0x1f, 0, 0, v, p) + body


def build(stock_dir, out_dir, model="phoenix77gt", stock="phoenix"):
    rows = []
    for suffix in SUFFIXES:
        size, q = STOCK[suffix]
        stored = (Path(stock_dir) / f"{stock}{suffix}.stored").read_bytes()
        if len(stored) != size:
            raise ValueError(f"{stock}{suffix}: stored size {len(stored)} differs from 1.0.2.1")
        data = loose(stored, q)
        name = f"{model}{suffix}{EXTENSION}"
        (Path(out_dir) / "sdk_addons" / name).write_bytes(data)
        rows.append((name, mmh3_64(model + suffix), len(data), hashlib.sha256(data).hexdigest()))
    return rows


if __name__ == "__main__":
    stock_dir, startup = map(Path, sys.argv[1:3])
    if "phoenix77gt" not in json.loads((startup / "index.json").read_text())["models"]:
        sys.exit(print("no Phoenix GT in this set, no ray-tracing structures added"))
    rows = build(stock_dir, startup)
    tsv = startup / "resources.tsv"
    lines = [l for l in tsv.read_text().splitlines() if not l.split("\t")[0].endswith(EXTENSION)]
    lines += [f"{name}\t{h:016x}" for name, h, _, _ in rows]
    tsv.write_text("\n".join(lines) + "\n")
    for name, h, n, sha in rows:
        print(f"{name} {h:016x} {n} bytes sha256 {sha[:16]}")
