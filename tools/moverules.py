"""How often the rules for people's movements (file 147 of packs.rpf) make an exception for a car. Read-only.
  moverules.py CAR...     entries of each car; a car without one, like every add-on, takes the branch `default`"""
import collections
import struct
import subprocess
import sys

from locations import EXE, GAME, ROOT, WORK
from meta import Body, system
from schema import joaat

out = WORK/"moverules.bin"
subprocess.run([ROOT/"tools/rtread/target/release/rtread", EXE, GAME/"packs.rpf", "0", "dump", "147", out], check=True, capture_output=True)
b = Body(out.read_bytes()); out.unlink()
seen = collections.Counter()
for kind, size, at in b.t:
    if kind == 0x100:  # lists of (pointer to a branch, name of the branch)
        w = struct.unpack_from(f"<{size//4}I", b.b, system(at))
        seen.update(w[i] for i in range(2, len(w)-1) if not w[i+1] and 0 < w[i-2] & 0xfff <= len(b.t))
print(*(f"{c} {seen[joaat(c)]}" for c in sys.argv[1:] or ["default"]), sep=", ")
