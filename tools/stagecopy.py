"""Test only: build a startup set from unmodified donor copies (copycar.py) and compiled packages.

Run in the Forge clone with a separate LOCALAPPDATA: stagecopy.py OUT PACKAGEDIR...
Everything already installed in that workspace joins the set too.
Forge's fragment check describes cars its compiler wrote, so a stock fragment fails it. This script
skips that one check, and only for a package whose fragments equal the stock donor apart from the
name and the changes its package.json states (copycar.py --shuffle, --write). Every other check in compile_set still runs. Forge's own code is not changed."""
import json, shutil, sys
from pathlib import Path
from locations import CLONE, DONORS, GAME
import bytemap
import fastpack  # makes compile_set pack faster
import identity_text, native_preflight, reference_data
from project import HOME
from vehicle_runtime.library import installed
from vehicle_runtime.startup import compile_set


def plain(path, row):
    new, donor = row["modelId"], row["donor"]
    if len(new) != len(donor):
        return False
    for s in ("", "_hi", "_mid"):
        stock = reference_data.reference(donor+s+".zft")[0].read_bytes()
        end = 16+(int.from_bytes(stock[8:12], "little") & ~15)
        if "written" in row:
            section = bytearray(stock[16:end])
            bytemap.write(section, row["written"], s)
            graphics = bytearray(stock[end:]); bytemap.write(graphics, row["written"], s, True)
            stock = stock[:16]+bytes(section)+bytes(graphics)
        if "shuffled" in row:
            m = bytemap.Map(donor+s, stock[16:end], stock[end:])
            stock = stock[:16]+(bytemap.shuffled(m, row["shuffled"], s) or stock[16:end])+stock[end:]
        if (path/(new+s+".zft")).read_bytes().replace(new.encode(), donor.encode()) != stock:
            return False
    return True


full = native_preflight.check_package


def check(path, model):
    if not plain(path, json.loads((path/"package.json").read_text())):
        return full(path, model)
    native_preflight.check_handling(path, model)
    print("fragment check skipped for the stock copy", model)


out = Path(sys.argv[1]).resolve()
if out.exists():
    raise SystemExit(f"{out} exists")
for source in map(Path, sys.argv[2:]):
    row = json.loads((source/"package.json").read_text())
    target = installed(HOME)/row["modelId"]
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)
    if "labelVersion" in row and "localization" not in row:
        row["localization"] = {f"{k:08x}": v for k, v in identity_text.labels(row["modelId"], row["identity"]).items()}
        (target/"package.json").write_text(json.dumps(row, indent=2)+"\n")
native_preflight.check_package = check
out.mkdir(parents=True)
print("startup set", out, "body", compile_set(out))
