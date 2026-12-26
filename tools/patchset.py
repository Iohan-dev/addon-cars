"""Test only: copies a startup set and edits the model files of one car in it, also of a foreign body. The set copied from stays as it is.
  patchset.py FROM TO CAR EDIT...     EDIT as in edits.py, several joined with --
stagecopy.py makes new sets from stock copies and checks them against the donor; this tool is for cars that a compiler built."""
import hashlib, json, os, shutil, sys
from pathlib import Path
import bytemap, edits
from checkcar import sections

source, target, car = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
if target.exists():
    raise SystemExit(f"{target} exists")
shutil.copytree(source, target, copy_function=lambda a, b: os.system(f"cp --reflink=auto '{a}' '{b}'"))
index = json.loads((target/"index.json").read_text())
for tier in ("", "_hi", "_mid"):
    path = target/"sdk_addons"/f"{car}{tier}.zft"; _, v, g = sections(path); m = bytemap.Map(car+tier, v, g); data = bytearray(path.read_bytes())
    if data[16:16+len(v)] != v:
        raise SystemExit(f"{path.name}: sections are not stored one after the other")
    for part in " ".join(sys.argv[4:]).split(" -- "):
        op, *args = part.split()
        for at, new in edits.edit(m, op, args):
            at = 16+(len(v)+int(at[1:], 16) if isinstance(at, str) else at); print(f"{path.name} {at:#x} {data[at:at+min(len(new), 12)].hex()} -> {new[:12].hex()}{f' ... ({len(new)} bytes)' if len(new) > 12 else ''}"); data[at:at+len(new)] = new
        if op == "rebind":                              # joints share a byte in the lists of a section, so the next edit needs this one's result
            v = bytes(data[16:16+len(v)]); g = bytes(data[16+len(v):16+len(v)+len(g)]); m = bytemap.Map(car+tier, v, g)
    path.unlink(); path.write_bytes(data)
    index["stagedFiles"][f"sdk_addons/{path.name}"] = hashlib.sha256(data).hexdigest()
(target/"index.json").write_text(json.dumps(index, indent=2))
