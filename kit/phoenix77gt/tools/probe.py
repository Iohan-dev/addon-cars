"""Build the optional diagnostic against the user's local PengVIn SDK."""
import csv
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from identity import CAR, ROOT, key, check

SOURCE = Path(os.environ.get("PENGVIN_SOURCE") or Path.home()/".local/share/PengVIn/current/source")
PORTS = Path.home()/".cache/PengVIn/mod-browser/source"
BUILD = ROOT/"build"
TARGET = BUILD/"phoenix-audit"
DRIVE = BUILD/"phoenix-drive"


def catalog():
    sdk = (SOURCE/"crates/pengvin-mod/src/vehicles.rs").read_text()
    listed = ROOT/"tools/models.txt"  # names only, for a workspace without PengVIn's VISE source (made by vfs-port/tools/kit.sh)
    menu = "" if listed.is_file() else (PORTS/"vise/upstream/plugins/vise-menu/src/vehicle_catalog.hpp").read_text()
    models = {n: key(n) for n in listed.read_text().split()} if listed.is_file() else {}
    for name, raw in (re.findall(r'Vehicle \{ model: "([^"]+)".*?key: (0x[0-9a-fA-F_]+)',sdk)
                      + re.findall(r'\{"([^"]+)", *"[^"]+", *"veh_cat_[^"]+", *(0x[0-9a-fA-F]+)ULL',menu)):
        if not re.fullmatch("[a-z0-9_]+",name) or key(name)!=int(raw,16):
            raise ValueError(f"unexpected stock model {name}")
        models[name] = int(raw,16)
    if len(models)!=329 or set(("phoenix","blista2"))-models.keys():
        raise ValueError("catalog changed, review before building")
    name = CAR["model"]
    models[name] = check(models,name)
    return models


def build():
    models = catalog()
    TARGET.mkdir(parents=True, exist_ok=True)
    (BUILD/"models.rs").write_text('const MODELS: &[(&str,u64)] = &[\n' + ''.join(
        f'    ("{n}", 0x{k:016X}),\n' for n,k in models.items()) + '];\n')
    sdk = SOURCE/"crates/pengvin-mod/src/lib.rs"
    def compile_rs(*args):
        subprocess.run(["rustc","--edition=2024",*args],check=True,cwd=ROOT,
                       env=dict(os.environ,PHOENIX_BUILD=str(BUILD)))
    lib = BUILD/"libpengvin_mod.rlib"
    compile_rs("--crate-type=rlib","--crate-name=pengvin_mod",sdk,"-o",lib)
    args = ["--extern",f"pengvin_mod={lib}",ROOT/"probe/lib.rs"]
    compile_rs("--test",*args,"-o",BUILD/"probe-tests")
    subprocess.run([BUILD/"probe-tests"],check=True)
    compile_rs("--crate-type=cdylib","-O","-Cstrip=debuginfo",*args,"-o",TARGET/"libphoenix_audit.so")
    shutil.copyfile(ROOT/"probe/mod.toml",TARGET/"mod.toml")
    DRIVE.mkdir(parents=True,exist_ok=True)
    args[-1]=ROOT/"drive/lib.rs"
    compile_rs("--test",*args,"-o",BUILD/"drive-tests")
    subprocess.run([BUILD/"drive-tests"],check=True)
    compile_rs("--crate-type=cdylib","-O","-Cstrip=debuginfo",*args,"-o",DRIVE/"libphoenix_drive.so")
    shutil.copyfile(ROOT/"drive/mod.toml",DRIVE/"mod.toml")
    print(f"Checked {len(models)-1} stock identifiers. Diagnostic at {TARGET}")


def read(path,models):
    with open(path,newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows)!=len(models) or {r["model"] for r in rows}!=models.keys():
        raise ValueError("missing or duplicate model")
    for r in rows:
        if int(r["id"],16)!=models[r["model"]] or r["status"] not in ("vehicle","absent"):
            raise ValueError(f"uncertain result for {r['model']}")
    return {r["model"]:r["status"] for r in rows}


def compare(before,after,models):
    base, enabled = [read(p,models) for p in (before,after)]
    name = CAR["model"]
    if base[name]!="absent" or enabled[name]!="vehicle":
        raise ValueError("expected absent GT before and vehicle after")
    for n in models:
        if n==name:
            continue
        expected="absent" if n in {"annihilator","jetmax"} else "vehicle"
        if base[n]!=expected or enabled[n]!=base[n]:
            raise ValueError(f"{n} differs from the observed 1.0.2.1 baseline")


if __name__=="__main__":
    if len(sys.argv)==1:
        build()
    elif len(sys.argv)==3:
        compare(*sys.argv[1:],catalog())
        print("The GT changed to vehicle and all other sampled statuses match. Body and driving still need separate checks.")
    else:
        sys.exit("usage: probe.py [baseline.csv enabled.csv]")
