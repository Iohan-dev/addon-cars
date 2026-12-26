#!/usr/bin/env python3
"""Headless Vehicle Forge compile on Linux.

    compile.py prepare --game DIR          scan + prepare references (once per game build)
    compile.py build PROJECT.vehicle       compile a native package from a project
    compile.py install NATIVE_DIR          add a compiled package to the workspace library
    compile.py startup OUT_DIR             build the startup set for every installed package:
                                           OUT/changesets, OUT/sdk_addons, OUT/startup.deflate, ...

Uses the patched clone in build/vehicle-forge (branch linux-port) and the
Linux helper built from compiler/texture_dictionary. Workspace data lives
outside any git tree (Vehicle Forge refuses reference data inside one).
Never writes to the game folder or to the user's mods/saves.
"""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORGE = Path(os.environ.get("FORGE_CLONE") or HERE.parent / "build" / "vehicle-forge")
HELPER = FORGE / "compiler/texture_dictionary/target/release/vehicle-texture-dictionary"
WORKSPACE = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "vehicle-forge-linux"
PROFILE = "PengVIn"


def setup(workspace):
    workspace.mkdir(parents=True, exist_ok=True)
    os.environ["LOCALAPPDATA"] = str(workspace)
    # Vehicle Forge looks for tools/vehicle-texture-dictionary.exe; on Linux the
    # name is only a path, the ELF runs as-is. *.exe is gitignored upstream.
    if not HELPER.is_file():
        sys.exit(f"Build the helper first: cargo build --release in {HELPER.parents[2]}")
    target = FORGE / "tools" / "vehicle-texture-dictionary.exe"
    if not target.is_file() or target.read_bytes() != HELPER.read_bytes():
        shutil.copy2(HELPER, target)
    sys.path[:0] = [str(FORGE / p) for p in ("compiler", "research", "studio", ".")]


def prepare(game, donor="phoenix"):
    import game_resources as resources
    from reference_data import prepare as prepare_refs
    title = resources.detect_title(game, require_complete=True)
    print("title:", title, flush=True)
    progress = lambda m: print("  ", m, flush=True)
    # The protected read decrypts the user's own common.rpf in memory with the
    # game's routines; nothing is written back to the game folder.
    row, notes = resources.discover(game, authorized_protected_read=True,
                                    progress=progress, title_hint=title)
    for note in notes:
        print("note:", note)
    if not row.get("catalog") or not row.get("changeset"):
        sys.exit("Missing catalog or startup changeset; cannot prepare a full profile.")
    prepare_refs(row["title"], row["catalog"], row["changeset"], profile=row,
                 allow_partial=False, reuse=True, donor=donor, progress=progress)
    resources.save(PROFILE, row)
    for note in resources.diagnostics(row):
        print("check:", note)
    print("profile ready:", json.dumps(row, indent=2))


def build(vehicle):
    import project
    import build_events  # noqa: F401  (stage printing)
    vehicle = vehicle.resolve()
    p = project.load(vehicle)
    src = Path(p["source"])
    if not src.is_absolute():
        p["source"] = str((vehicle.parent / src).resolve(strict=True))
    out = project.compile_project(p)
    print("native package:", out)
    return out


def install(native):
    from vehicle_runtime.library import publish
    from project import load
    native = native.resolve(strict=True)
    model = load(native / "package.json")["modelId"]
    publish(model, native)
    print("installed", model)


def startup(out):
    from vehicle_runtime.startup import compile_set
    out = out.resolve()
    if out.exists():
        sys.exit(f"{out} exists; choose a new folder")
    out.mkdir(parents=True)
    checksum = compile_set(out)
    print("startup set", out, "body", checksum)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", type=Path, default=WORKSPACE)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("prepare")
    sp.add_argument("--game", type=Path, required=True)
    sp.add_argument("--donor", default="phoenix", help="also prepare this stock car (needs the donor patches)")
    sb = sub.add_parser("build")
    sb.add_argument("vehicle", type=Path)
    sub.add_parser("install").add_argument("native", type=Path)
    sub.add_parser("startup").add_argument("out", type=Path)
    args = ap.parse_args()
    setup(args.workspace)
    if args.cmd == "prepare":
        prepare(args.game, args.donor)
    elif args.cmd == "build":
        build(args.vehicle)
    elif args.cmd == "install":
        install(args.native)
    else:
        startup(args.out)


if __name__ == "__main__":
    main()
