#!/bin/bash
# The Furai from Blender into the game. See README.md.
#   furai.sh new     make furai.blend (only if there is none)
#   furai.sh build   saved furai.blend -> game files (about 3 minutes)
#   furai.sh play    start the game with it
#   FURAI_DIALS=1 furai.sh build   the same with the Vitello's working dials behind the wheel (E067)
#   FURAI_COPY=NAME furai.sh build   the same from furai/furai-NAME.blend into build/startup-furai-NAME, beside the car you play
set -euo pipefail
PORT=$(cd "$(dirname "$0")/../.." && pwd)
BLEND="$PORT/furai/furai.blend"; DIR="$PORT/build/furai-vitello"; SET="$PORT/build/startup-furai2"
CLONE="$PORT/build/vehicle-forge-furai"; WORK=~/.local/share/vehicle-forge-linux-vitello
PY="$PORT/build/forge-venv/bin/python"; TOOLS="$PORT/tools"; LOG="$PORT/build/furai-build.log"
export LOCALAPPDATA=$WORK FORGE_CLONE=$CLONE QT_QPA_PLATFORM=offscreen
[ -z "${FURAI_COPY:-}" ] || { BLEND="$PORT/furai/furai-$FURAI_COPY.blend"; SET="$PORT/build/startup-furai-$FURAI_COPY"; LOG="$PORT/build/furai-$FURAI_COPY.log"; }
export VF_LAMP_POINTS=dyfurai:3000                          # the lines of light need a point every 10 mm (E068)
forge() { "$PY" -B -W ignore "$PORT/forge-linux/compile.py" --workspace "$WORK" "$@"; }
fit() { (cd "$CLONE" && "$PY" -I -B -W ignore "$TOOLS/gta5/furai_fit.py" "$1" "$DIR" 2> >(grep -v "frozen site" >&2)); }
case ${1:-} in
new)
    [ ! -e "$BLEND" ] || { echo "$BLEND exists. Move it away first to start over."; exit 1; }
    mkdir -p "$(dirname "$BLEND")"
    fit prepare
    blender -b --factory-startup --python-exit-code 1 -P "$TOOLS/blender/new_blend.py" -- "$DIR/furai.edit.glb" "$BLEND" "$DIR/dyfurai.import.vehicle" | grep "^saved";;
build)
    if [ -n "${FURAI_COPY:-}" ]; then                       # a folder and a Forge workspace of its own; the car you play stays as it is
        [ -e "$BLEND" ] || { echo "$BLEND is missing"; exit 1; }
        MAIN=$WORK; WORK=$WORK-$FURAI_COPY; export LOCALAPPDATA=$WORK; rm -rf "${WORK:?}"; mkdir -p "$WORK/VehicleForge/Installed"; trap 'rm -rf "${WORK:?}"' EXIT
        for x in GameData References catalog.json Compression; do [ ! -e "$MAIN/VehicleForge/$x" ] || cp -a --reflink=auto "$MAIN/VehicleForge/$x" "$WORK/VehicleForge/"; done
        grep -rl "$MAIN/" "$WORK/VehicleForge" --include=*.json | while read -r f; do sed -i "s|$MAIN/|$WORK/|g" "$f"; done
        rm -rf "${DIR:?}-$FURAI_COPY"; cp -a --reflink=auto "$DIR" "$DIR-$FURAI_COPY"; DIR=$DIR-$FURAI_COPY
    elif pgrep -f "pengvin (run|title) " > /dev/null; then echo "The game is running. Close it first."; exit 1; fi
    # A reboot can change the disk's device number, which Forge takes for changed game files. This verifies them again.
    GAME=$(sed -n 's/^game *= *"\(.*\)"/\1/p' ~/.config/PengVIn/config.toml)
    forge prepare --game "$GAME" --donor vitello > "$LOG" 2>&1 || { tail -5 "$LOG"; exit 1; }
    echo "1/5 export from Blender"
    # Only the saved file counts. A failed export must not leave the old car in place.
    rm -f "$DIR/furai.edit.new.glb"
    blender -b "$BLEND" --python-exit-code 1 -P "$TOOLS/blender/export_blend.py" -- "$DIR/furai.edit.new.glb" > "$LOG" 2>&1 || { tail -20 "$LOG"; exit 1; }
    mv "$DIR/furai.edit.new.glb" "$DIR/furai.edit.glb"
    echo "2/5 fit"; fit fit
    if [ -n "${FURAI_DIALS:-}" ]; then
        (cd "$([ -d "$PORT/../vehicle-research" ] && echo "$PORT/../vehicle-research/tools" || echo "$PORT/../../tools")" && "$PY" -B -W ignore dials.py vitello "$DIR/dials.glb" 2> >(grep -v "frozen site" >&2))
        (cd "$CLONE" && "$PY" -I -B -W ignore "$TOOLS/gta5/furai_dials.py" "$DIR" "$DIR/dials.glb" 2> >(grep -v "frozen site" >&2))
    fi
    echo "3/5 compile (about a minute)"
    forge build "$DIR/dyfurai.vehicle" > "$LOG" 2>&1 || { tail -20 "$LOG"; exit 1; }
    grep "^Warning" "$LOG" || true
    NATIVE=$(sed -n 's/^native package: //p' "$LOG" | tail -1)
    echo "4/5 install"
    { forge install "$NATIVE"; rm -rf "$SET"; forge startup "$SET"; } >> "$LOG" 2>&1 || { tail -20 "$LOG"; exit 1; }
    echo "5/5 lamps, distant shape, sounds"
    bash "$TOOLS/blender/finish.sh" "$DIR" "$SET" >> "$LOG" 2>&1 || { tail -20 "$LOG"; exit 1; }
    echo "done: $NATIVE";;
play)
    PHOENIX_STARTUP="$SET" python3 "$TOOLS/run.py" play --run;;
*) sed -n '2,8s/^# *//p' "$0"; exit 1;;
esac
