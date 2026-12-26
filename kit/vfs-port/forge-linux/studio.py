"""Start Vehicle Forge Studio on Linux, sharing compile.py's workspace.

    vfs-port/build/forge-venv/bin/python vfs-port/forge-linux/studio.py

Studio is used to import, edit, preview and compile. Installing and testing in the
game stay on the command line (compile.py install/startup, tools/run.py): Studio's
runner and launcher are Windows-only and must not be used here.
"""
import os
import runpy
import subprocess
import sys
from pathlib import Path

FORGE = Path(__file__).resolve().parents[1] / "build" / "vehicle-forge"
WORKSPACE = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "vehicle-forge-linux"

os.environ.setdefault("LOCALAPPDATA", str(WORKSPACE))
os.environ.setdefault("APPDATA", str(WORKSPACE))
# The GTA V reader targets .NET 8; this PC has the .NET 10 runtime.
os.environ.setdefault("DOTNET_ROLL_FORWARD", "Major")
# Build workers are new processes, so pass the import paths through the environment too.
paths = [str(FORGE / p) for p in ("compiler", "research", "studio", ".")]
os.environ["PYTHONPATH"] = os.pathsep.join(paths + [os.environ.get("PYTHONPATH", "")]).rstrip(os.pathsep)
sys.path[:0] = paths
# Studio's "open folder" and help links use a Windows-only call.
if not hasattr(os, "startfile"):
    os.startfile = lambda target, *_: subprocess.Popen(["xdg-open", str(target)])
WORKSPACE.mkdir(parents=True, exist_ok=True)
os.chdir(FORGE)
sys.argv = [str(FORGE / "studio" / "main.py"), *sys.argv[1:]]
runpy.run_path(sys.argv[0], run_name="__main__")
