"""Build several variants of one car for a side-by-side run, in a lab copy of the Forge workspace.

  lab.py BASE.vehicle OUT NAME[:FORGE_CLONE] ... < variants.json

variants.json maps each NAME to a merge patch for the project (objects merge, null deletes; the
source path is relative to BASE). Models become <model>a, <model>b, ... in the order given; the
startup set OUT holds the variants and the installed Phoenix GT. Run it with
PHOENIX_STARTUP=OUT run.py stage6-look-extra --no-stock --views eye,dash,seat --run.
"""
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = Path.home()/".local/share/vehicle-forge-linux"
LAB = Path.home()/".local/share/vehicle-forge-lab"
PY = ROOT/"build/forge-venv/bin/python"


def merge(base, patch):
    for k, v in patch.items():
        if v is None:
            base.pop(k, None)
        elif isinstance(v, dict) and isinstance(base.get(k), dict):
            merge(base[k], v)
        else:
            base[k] = v


def compile_py(*args, clone=None):
    # Forge keeps absolute workspace paths, so the lab copy is mounted in the real one's place.
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", **({"FORGE_CLONE": clone} if clone else {}))
    done = subprocess.run(["bwrap", "--dev-bind", "/", "/", "--bind", LAB, MAIN,
                           PY, ROOT/"forge-linux/compile.py", *args],
                          env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if done.returncode:
        sys.exit(done.stdout[-3000:])
    return done.stdout


def main():
    base, out, *names = sys.argv[1:]
    base, out, variants = Path(base).resolve(), Path(out).resolve(), json.load(sys.stdin)
    if LAB.exists():
        shutil.rmtree(LAB)
    subprocess.run(["cp", "-a", "--reflink=auto", MAIN, LAB], check=True)
    # Builds are only outputs, and the base car itself would take one of the four places.
    shutil.rmtree(LAB/"VehicleForge/Builds")
    (LAB/"VehicleForge/Builds").mkdir()
    project = json.loads(base.read_text())
    installed = LAB/"VehicleForge/Installed"/project["model"]
    if installed.exists():
        shutil.rmtree(installed)

    def build(item):
        letter, spec = item
        name, _, clone = spec.partition(":")
        p = json.loads(base.read_text())
        merge(p, variants[name])
        p["model"] += letter
        p["name"] = p["modelName"] = f"{p['modelName']} {letter.upper()} {name}"[:30]
        p["source"] = str((base.parent/p["source"]).resolve(strict=True))
        file = LAB/f"{p['model']}.vehicle"  # outside the build's own folders
        file.write_text(json.dumps(p, indent=2))
        log = compile_py("build", file, clone=clone or None)
        return p["model"], name, next(l.split(": ", 1)[1] for l in log.splitlines() if l.startswith("native package: "))

    with ThreadPoolExecutor(4) as pool:
        built = list(pool.map(build, zip("abcd", names, strict=False)))
    for model, name, native in built:
        compile_py("install", native)
        print(f"{model} = {name}")
    if out.exists():
        shutil.rmtree(out)
    compile_py("startup", out)
    subprocess.run([PY, "-B", ROOT.parent/"phoenix77gt/tools/raytrace.py", Path.home()/".cache/phoenix-rt", out],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("startup set", out)


if __name__ == "__main__":
    main()
