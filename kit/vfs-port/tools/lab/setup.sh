#!/bin/bash
# setup.sh: after a fresh clone, makes what git does not hold, step by step; finished steps are skipped.
#   1 the Python environment   2 the patched Vehicle Forge clones (PR #29 at 6834b780 plus our patches)
#   3 the Forge workspace ($FORGE_WORK, outside every git folder) with the game's own reference data for the donor Vitello
# Needs git, Python, Rust (cargo) and the network once. The game folder is only read.
. "$(dirname "$0")/common.sh"; set -e; P=$VFS/forge-linux/patches; ANY=$VFS/build/vehicle-forge-any; mkdir -p "$VFS/build"
[ -x "$PY" ] || { python3 -m venv "$VFS/build/forge-venv"; "$VFS/build/forge-venv/bin/pip" install -q mmh3==5.3.2 numpy==2.5.5 pillow==13.0.0 \
  PySide6-Essentials==6.12.1 shiboken6==6.12.1 PyOpenGL==4.0.0 zopfli==0.4.3 zstandard==0.26.0; }
[ -d "$FORGE_CLONE" ] || { git clone -q https://github.com/zexrox/vehicle-forge "$FORGE_CLONE.part"; cd "$FORGE_CLONE.part"
  git fetch -q origin pull/29/head; git checkout -q 6834b780
  git apply "$P/furai-on-vitello.patch" "$P/exact-damage-records.patch" "$P/own-handling-name.patch" "$P/own-glass.patch" "$P/compact-when-omitting.patch" "$P/joint-width.patch" "$P/lamp-points.patch" "$P/hinge-in-cage.patch" "$P/far-model.patch" "$P/window-mover.patch" "$P/small-windows.patch" "$P/far-lenses.patch" "$P/small-pieces.patch" "$P/livery-seams.patch" "$P/livery-panels.patch"; cd "$VFS"; mv "$FORGE_CLONE.part" "$FORGE_CLONE"; }
[ -d "$ANY" ] || { git clone -q "$FORGE_CLONE" "$ANY.part"; cd "$ANY.part"; git checkout -q 6834b780
  git apply "$P/furai-on-vitello.patch" "$P/exact-damage-records.patch" \
    "$P/own-handling-name.patch" "$P/own-glass.patch" "$P/compact-when-omitting.patch" "$P/any-donor.patch" "$P/joint-width.patch" "$P/any-body.patch" "$P/lamp-points.patch" "$P/hinge-in-cage.patch" "$P/far-model.patch" "$P/window-mover.patch" "$P/small-windows.patch" "$P/far-lenses.patch" "$P/small-pieces.patch" "$P/livery-seams.patch" "$P/livery-panels.patch"; cd "$VFS"; mv "$ANY.part" "$ANY"; }
for c in "$FORGE_CLONE" "$ANY"; do (cd "$c/compiler/texture_dictionary" && cargo build --release -q); done
[ -d "$WORK/VehicleForge/References" ] || forge prepare --game "$GAME_DIR" --donor vitello
echo "ready: $FORGE_CLONE, $PY, $WORK"
