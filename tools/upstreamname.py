"""Shows what an unpatched Vehicle Forge (pull request 29, 6834b780) leaves in a copied handling file: the donor's 64-bit name. Read-only."""
import struct
import subprocess

import mmh3

from locations import CLONE, GAME

code = subprocess.run(["git", "-C", CLONE, "show", "6834b780:compiler/handling_info.py"], capture_output=True, text=True, check=True).stdout
forge = {"__name__": "upstream"}
exec(code, forge)
for donor in ("phoenix", "deviant", "schafter3", "italirsx"):
    copy = forge["clone"](GAME/"packs.rpf", "testcar", donor)
    of = lambda name: copy.find(struct.pack("<Q", mmh3.hash64(name.encode(), signed=False)[0]))
    print(f"{donor}: donor's name at {of(donor)}, own name at {of('testcar')}")
