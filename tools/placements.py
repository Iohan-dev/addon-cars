"""Where the world map itself puts a vehicle: placements.py CAR
Searches levels.rpf (76 GB, about 20 minutes, once per car; the result is kept in work/) and reads the placement files (resource type 73):
rows of 0x60 bytes with the model's 64-bit name, place and turn."""
import collections, re, struct, subprocess, sys
import mmh3
from locations import EXE, GAME, ROOT, WORK
from schema import joaat
RTREAD, LEVELS = ROOT/"tools/rtread/target/release/rtread", GAME/"levels.rpf"
car = sys.argv[1]; q = mmh3.hash64(car.encode(), signed=False)[0]; found = WORK/f"levels-{car}.grep"
if not found.is_file() or not found.stat().st_size:
    r = subprocess.run([RTREAD, EXE, LEVELS, "0", "grep", "%08x" % joaat(car), "%08x" % (q & 0xffffffff), "%08x" % (q >> 32)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr)
    found.write_text(r.stdout)
kinds, places, tmp = collections.Counter(), set(), WORK/"tmp-placement.bin"
for base, row, kind in re.findall(r'^base (\S+) row (\d+) .*?(?:Some\(\("\S+", (\d+)\)\)|None) counts', found.read_text(), re.M):
    kinds[kind or "plain file"] += 1
    if kind == "73":
        subprocess.run([RTREAD, EXE, LEVELS, base, "dump", row, tmp], capture_output=True, check=True); b, i = tmp.read_bytes(), -1
        while (i := b.find(struct.pack("<Q", q), i+1)) >= 0:
            places.add(tuple(round(x, 1) for x in struct.unpack_from("<3f", b, i+24)))
tmp.unlink(missing_ok=True)
print(f"{car}: named in {sum(kinds.values())} files of levels.rpf, by resource type {dict(kinds.most_common())}; {len(places)} places on the map")
if "--list" in sys.argv:
    print(*sorted(places), sep="\n")
