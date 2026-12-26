"""Gives an add-on a far-distance shape of its own: the coarse model a car shows in its first second and from far away (experiment E055).
Usage: ownfar.py SET NEWSET CAR STOCK     STOCK is the car whose shape is copied, or a .zdr file; its name must be as long as CAR's
Adds CAR_batchlod.zdr to the set, with CAR_batchlod.ztyp that makes it a model, and names it in the car's type record. The set holds stock game data, so it stays private."""
import hashlib
import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import mmh3

from copymodels import fragment
from farmodel import EXE, RTREAD, files, rtread
from locations import GAME, WORK
from meta import joaat


VERSION = 0xb1  # of a plain model; a car's own model files have 0x62
ONE_MODEL = "0x10a27d4520", "0"  # levels.rpf: the smallest stock definition file, one plain model
SEEN_TO = 2000.0  # metres, as every stock car's far shape


def h64(name):
    return mmh3.hash64(name.encode(), signed=False)[0]


def stock_file(car):
    raw = WORK/"far.raw"; rtread("raw", files[h64(f"{car}_batchlod")], raw); d = raw.read_bytes(); raw.unlink()
    f = fragment(d, len(d)); virtual, physical = (x & ~15 for x in struct.unpack_from("<II", f, 8))
    return struct.pack("<4s4BII", b"RSC8", VERSION, 0x1f, 0, 0, virtual | VERSION >> 4, physical | VERSION & 15)+f[16:]


def definition(name, shape):
    """The stock one-model file with the name, size and own numbers of this shape."""
    raw = WORK/"one.raw"; subprocess.run([RTREAD, EXE, GAME/"levels.rpf", ONE_MODEL[0], "raw", ONE_MODEL[1], raw], capture_output=True, check=True)
    d = raw.read_bytes(); raw.unlink(); z = zlib.decompressobj(); v = z.decompress(d[16:])
    at = (len(d)-len(z.unused_data)+15) & ~15; v = bytearray(v+d[at:])
    if len(v) != 0x5d0 or struct.unpack_from("<2I", v, 0x190) != (0x82d6fc83, 184) or struct.unpack_from("<2H", v, 0x140) != (1, 1):
        sys.exit("the stock one-model file is another one than expected")
    e, box = 0x60, shape[16:]
    struct.pack_into("<2Q", v, e+8, h64(name), h64(name+"/model")); struct.pack_into("<Q", v, e+0x20, h64(name))
    struct.pack_into("<f", v, e+0x38, SEEN_TO)
    v[e+0x40:e+0x4c], v[e+0x4c:e+0x58], v[e+0x58:e+0x68] = box[0x30:0x3c], box[0x40:0x4c], box[0x20:0x30]
    for o in 0x74, 0x78, 0x80, 0x88:
        struct.pack_into("<I", v, e+o, joaat(name))
    struct.pack_into("<2Q", v, e+0xa0, *[h64(name+"/entry")]*2)
    v[0x5b4:0x5c4] = hashlib.md5(name.encode()).digest()
    return struct.pack("<4s4BII", b"RSC8", 3, 0x1f, 0, 0, len(v), 3)+v


def main():
    src, dst, car, stock = Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:]
    f = bytearray(Path(stock).read_bytes() if stock.endswith(".zdr") else stock_file(stock))
    old, new = (f"{c}_batchlod.#dr".encode() for c in (Path(stock).stem.removesuffix("_batchlod"), car))
    if len(old) != len(new) or f.count(old) != 1:
        sys.exit(f"{stock}: the name in the file must stand there once and be as long as the car's")
    f = bytes(f.replace(old, new)); name = f"{car}_batchlod"
    subprocess.run([sys.executable, "-B", "-W", "ignore", Path(__file__).with_name("setfield.py"), src, dst, f"{car}:type.5749bd29={name}"], check=True)
    new = {f"{name}.zdr": f, f"{name}.ztyp": definition(name, f)}
    with open(dst/"resources.tsv", "a") as t:
        for file, data in new.items():
            (dst/"sdk_addons"/file).write_bytes(data); t.write(f"{file}\t{h64(name):016x}\n")
    meta = dst/"changesets/ccs_core_vehicle_nonrpf.meta"; x = meta.read_bytes()
    meta.write_bytes(x.replace(b"</fileList>", f"<Item><filename>common:/sdk_addons/{name}.zdr</filename><fileType>STREAMING_FILE</fileType></Item></fileList>".encode()))
    index = json.loads((dst/"index.json").read_text())
    index["stagedFiles"] = {p: hashlib.sha256((dst/p).read_bytes()).hexdigest() for p in [*index["stagedFiles"], *(f"sdk_addons/{n}" for n in new)]}
    (dst/"index.json").write_text(json.dumps(index, indent=2))
    print(f"{name}.zdr: {len(f)} bytes, sections {struct.unpack_from('<II', f, 8)}")


if __name__ == "__main__":
    main()
