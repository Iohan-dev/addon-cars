"""Gives the handling file of every add-on in a built startup set the add-on's own name (experiment E003).
Vehicle Forge leaves the donor's 64-bit name in it; the game then takes add-on and donor for the same handling file.
Usage: ownname.py SET NEWSET DONOR=NAME[,NAME...]...   e.g. ownname.py startup-control startup-ownname vitello=vitctrl"""
import hashlib, json, shutil, struct, sys
from pathlib import Path
import mmh3


def h64(s):
    return struct.pack("<Q", mmh3.hash64(s.encode(), signed=False)[0])


src, dst = Path(sys.argv[1]), Path(sys.argv[2])
if dst.exists():
    sys.exit(f"{dst} exists")
shutil.copytree(src, dst)
index = (dst/"index.json").read_text()
for spec in sys.argv[3:]:
    donor, names = spec.split("=")
    for name in names.split(","):
        f = dst/"sdk_addons"/f"{name}_handlinginfo.zmt"
        b = f.read_bytes(); at = b.find(h64(donor))
        if at < 0 and b.count(h64(name)) == 1:  # Forge with own-handling-name.patch
            print(name, "has its own name already"); continue
        if at < 0 or b.count(h64(donor)) != 1:
            sys.exit(f"{name}: donor name found {b.count(h64(donor))} times")
        new = b[:at]+h64(name)+b[at+8:]
        old, now = hashlib.sha256(b).hexdigest(), hashlib.sha256(new).hexdigest()
        if index.count(old) != 1:
            sys.exit(f"{name}: hash not found once in index.json")
        f.write_bytes(new); index = index.replace(old, now)
        print(name, "own name written at", hex(at))
json.loads(index); (dst/"index.json").write_text(index)
