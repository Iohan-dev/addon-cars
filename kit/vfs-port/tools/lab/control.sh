#!/bin/bash
# control.sh SET [NAME[=copycar options]]...: startup set build/startup-SET with unmodified Vitello copies.
# Without names: one copy "vitctrl", the control car of every experiment. Names have 7 letters, like vitello.
# Uses its own workspace, so the installed Furai is not touched. DONOR picks another stock car (same name length).
. "$(dirname "$0")/common.sh"; set -e -o pipefail; SET=startup-${1:?set name}; shift; [ $# -gt 0 ] || set -- vitctrl
SRC=$WORK/VehicleForge; LABWORK=${LABWORK:-$LABS/vehicle-forge-lab}; T=$VR/tools; D=$OUT/copies/$SET
rm -rf "$LABWORK/VehicleForge/Installed" "$OUT/copies/${SET:?}" "$VFS/build/${SET:?}"; mkdir -p "$LABWORK/VehicleForge/Installed" "$D"
for x in GameData References catalog.json Compression; do [ ! -e "$SRC/$x" ] || [ -e "$LABWORK/VehicleForge/$x" ] || cp -a --reflink=auto "$SRC/$x" "$LABWORK/VehicleForge/"; done
[ ! -d "$SRC/Installed/phoenix77gt" ] || cp -a --reflink=auto "$SRC/Installed/phoenix77gt" "$LABWORK/VehicleForge/Installed/"
export WORK=$LABWORK LOCALAPPDATA=$LABWORK; fresh; cd "$FORGE_CLONE"; dirs=()
for spec in "$@"; do name=${spec%%=*}; opts=--wheels; [ "$spec" = "$name" ] || opts=${spec#*=}
  "$PY" -B -W ignore "$T/copycar.py" "${DONOR:-vitello}" "$name" "$D/$name" $opts > "$OUT/control.log" 2>&1 || { tail -5 "$OUT/control.log"; exit 1; }; dirs+=("$D/$name"); done
"$PY" -B -W ignore "$T/stagecopy.py" "$VFS/build/$SET" "${dirs[@]}" >> "$OUT/control.log" 2>&1 || { tail -5 "$OUT/control.log"; exit 1; }
"$PY" -B "$ROOT/phoenix77gt/tools/raytrace.py" ~/.cache/phoenix-rt "$VFS/build/$SET" | tail -1 | cut -c1-120
rm -rf "$OUT/copies/${SET:?}" "$OUT/copies/${SET:?}-fragments"
