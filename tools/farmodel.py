"""The coarse far-distance models of the stock vehicles (one small archive in levels.rpf) and the type-record field that names them. Read-only.
  farmodel.py CAR...     name in the record, whether the file exists, its box and switching distances
  farmodel.py            how many type records name a model of the archive"""
import re
import struct
import subprocess
import sys

import mmh3

from items import fields, of
from locations import EXE, GAME, ROOT, WORK
from meta import Body, cars, startup

RTREAD, ARCHIVE, BASE = ROOT/"tools/rtread/target/release/rtread", GAME/"levels.rpf", "0xfbc165000"  # build 1.0.2.1
FIELD = 576  # 5749bd29


def rtread(*args):
    return subprocess.run([RTREAD, EXE, ARCHIVE, BASE, *args], capture_output=True, text=True, check=True).stdout


files = {int(name, 16): row for row, name in re.findall(r"^row (\d+) .*? c0=([0-9a-f]{16})", rtread("list"), re.M)}
known = {mmh3.hash64(f"{c.lower()}_batchlod".encode(), signed=False)[0]: f"{c.lower()}_batchlod" for c in cars()}
b, k = Body(startup(), cars()), of("CVehicleTypeData")
records = [(b.name(b.u("I", o+fields(k)["gameName"])[0]), b.u("Q", o+FIELD)[0]) for o in b.rows(k)]

if __name__ == "__main__":
    if not sys.argv[1:]:
        print(f"{len(records)} type records, {len(files)} files; {sum(v in files for _, v in records)} records name a file, "
              f"{len({v for _, v in records})} different ones, {sum(v in known for _, v in records)} of them called <car>_batchlod")
    for car in sys.argv[1:]:
        v = dict(records)[car]
        print(f"{car}: {known.get(v, '%016x' % v)}", end="")
        if v not in files:
            print(", no such file"); continue
        out = WORK/"farmodel.bin"; rtread("dump", files[v], out); d = out.read_bytes(); out.unlink()
        low, high, far = (struct.unpack_from(f, d, at) for f, at in (("<3f", 0x30), ("<3f", 0x40), ("<2f", 0x70)))
        print(f", box {' '.join('%.2f' % (h-l) for l, h in zip(low, high))} m, distances {' '.join('%.0f' % x for x in far)} m, {len(d)} bytes")
