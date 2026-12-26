"""Build a vfs-port stage as a PengVIn native mod against the locally installed SDK."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# PENGVIN_SOURCE: build against another PengVIn checkout (to test an update before installing it).
SOURCE = Path(os.environ.get("PENGVIN_SOURCE") or Path.home()/".local/share/PengVIn/current/source")
SDK = SOURCE/"crates/pengvin-mod/src/lib.rs"
BUILD = ROOT/"build"


def rustc(*args):
    subprocess.run(["rustc","--edition=2024",*map(str,args)],check=True,cwd=ROOT)


def build(stage):
    src = ROOT/stage
    lib = BUILD/"libpengvin_mod.rlib"
    BUILD.mkdir(exist_ok=True)
    rustc("--crate-type=rlib","--crate-name=pengvin_mod",SDK,"-o",lib)
    args = ["--extern",f"pengvin_mod={lib}",src/"lib.rs"]
    rustc("--test",*args,"-o",BUILD/f"{stage}-tests")
    subprocess.run([BUILD/f"{stage}-tests"],check=True)
    out = BUILD/stage
    out.mkdir(exist_ok=True)
    manifest = (src/"mod.toml").read_text()
    library = next(l.split('"')[1] for l in manifest.splitlines() if l.startswith("library"))
    rustc("--crate-type=cdylib","-O","-Cstrip=debuginfo",*args,"-o",out/library)
    shutil.copyfile(src/"mod.toml",out/"mod.toml")
    print("Built",out)
    return out


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv)>1 else "stage1")
