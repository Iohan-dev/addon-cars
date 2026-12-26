"""Paths from settings.toml. Importing this puts Vehicle Forge's modules on the path, so tools run from any directory.
As a program it prints the settings as shell assignments."""
import os
import shlex
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_file = ROOT/"settings.toml"
SETTINGS = tomllib.loads(_file.read_text()) if _file.is_file() else {}


def _path(key, default=""):
    path = os.environ.get("VR_" + key.upper()) or SETTINGS.get(key) or default
    return ROOT/path if path else Path()    # a relative path counts from the repository's folder


GAME, DONORS, CLONE = _path("game"), _path("donors"), _path("forge")
WORK, GHIDRA, PYTHON = ROOT/"work", _path("ghidra"), _path("python", sys.executable)
LAB = _path("lab", WORK/"lab")
EXE = GAME/"game_scarlett_master.exe"
os.environ.setdefault("LOCALAPPDATA", str(_path("forge_work")))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path[:0] = [str(CLONE/p) for p in ("studio", "compiler", "research", ".")]

if __name__ == "__main__":
    for name in ("GAME", "DONORS", "CLONE", "WORK", "GHIDRA", "PYTHON", "LAB", "EXE"):
        print(f"{name}={shlex.quote(str(globals()[name]))}")
