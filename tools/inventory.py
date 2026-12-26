"""Every file outside the big world archive that names a car, and the fields that do: inventory.py CAR
Searches packs.rpf, data.rpf, script.rpf and the other small archives with `rtread grep` (32-bit name, both halves of the 64-bit name)."""
import re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import mmh3
import meta
from locations import DONORS, EXE, GAME, ROOT, WORK
from schema import joaat
RTREAD = ROOT/"tools/rtread/target/release/rtread"
car = sys.argv[1]; h, q = "%08x" % joaat(car), mmh3.hash64(car.encode(), signed=False)[0]
names = dict(re.findall(r"^\s*(\d+)\s+\d+\s+(\S+)", (WORK/"data.names").read_text(), re.M)) if (WORK/"data.names").is_file() else {}


def run(*a):
    r = subprocess.run([RTREAD, EXE, *map(str, a)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr)
    return r.stdout


def search(archive):
    return archive, re.findall(r"base (\S+) row (\d+) unpacked (\d+) .*counts \[(\d+), (\d+), (\d+)\]", run(GAME/(archive+".rpf"), 0, "grep", h, "%08x" % (q & 0xffffffff), "%08x" % (q >> 32)))


def fields(archive, base, row):
    out = WORK/f"tmp-{archive}-{base}-{row}.bin"; run(GAME/(archive+".rpf"), base, "dump", row, out)
    b = out.read_bytes(); out.unlink()
    try:
        return next(iter(meta.refs(meta.Body(b, [car]), [car]).values()))
    except Exception:
        return {}


for archive, hits in ThreadPoolExecutor(4).map(search, ("packs", "data", "common", "script", "anim", "shaders", "textures")):
    for base, row, size, a, b, c in hits:
        if int(a) or int(b) and b == c:
            f = fields(archive, base, row)
            print(f"{archive:7s} {base:>10s} row {row:>4s} {names.get(row, '') if archive == 'data' else '':40s} 32-bit {a:>3s} 64-bit {b:>3s}", "; ".join(f"{s}.{x} x{n}" for (s, x), n in f.items())[:120])
