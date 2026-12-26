"""own_handling.py PACKAGE...: gives a package built before `own-handling-name.patch` its own name in the handling file.
Everything else stays as built. A package that has its own name already is left alone. Needed because a rebuild with a newer
Vehicle Forge would change the model too. Why the name matters: vehicle-research/findings, LOA-005."""
import hashlib, json, sys
from pathlib import Path
import mmh3

AT = 16+16312


def h64(name):
    return mmh3.hash64(name.encode(), signed=False)[0].to_bytes(8, "little")


for folder in map(Path, sys.argv[1:]):
    manifest = folder/"package.json"
    text = manifest.read_text(encoding="utf-8-sig"); info = json.loads(text)
    model = info["modelId"]; file = folder/f"{model}_handlinginfo.zmt"
    data = file.read_bytes(); old = hashlib.sha256(data).hexdigest()
    if data[AT:AT+8] == h64(model):
        print(folder, "has its own name"); continue
    if data[AT:AT+8] != h64(info.get("donor", "phoenix")) or info["files"][file.name] != old or text.count(old) != 1:
        sys.exit(f"{folder}: not the expected package")
    data = data[:AT]+h64(model)+data[AT+8:]
    file.write_bytes(data); manifest.write_text(text.replace(old, hashlib.sha256(data).hexdigest()), encoding="utf-8")
    print(folder, "changed")
