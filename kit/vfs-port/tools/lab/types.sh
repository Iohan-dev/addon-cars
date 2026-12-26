#!/bin/bash
# types.sh SET DONOR=NAME...: startup set build/startup-SET with unmodified copies of any stock vehicles (NAME as long as DONOR).
# Uses the Forge clone with forge-linux/patches/any-donor.patch and the donor facts that tools/donorfacts.py finds in the game.
. "$(dirname "$0")/common.sh"; set -e -o pipefail; S=${1:?set}; shift; T=$VR/tools; D=$OUT/copies/startup-$S
export FORGE_CLONE=$VFS/build/vehicle-forge-any VR_FORGE=$VFS/build/vehicle-forge-any VF_DONORS=$OUT/donors-$S.json
SRC=$WORK/VehicleForge; W=$LABS/vehicle-forge-lab-$S; rm -rf "${W:?}" "$OUT/copies/startup-${S:?}" "$VFS/build/startup-${S:?}" "$VF_DONORS"; mkdir -p "$W/VehicleForge/Installed" "$D"
for x in GameData References catalog.json Compression; do [ ! -e "$SRC/$x" ] || cp -a --reflink=auto "$SRC/$x" "$W/VehicleForge/"; done
[ ! -d "$SRC/Installed/phoenix77gt" ] || cp -a --reflink=auto "$SRC/Installed/phoenix77gt" "$W/VehicleForge/Installed/"
echo "{}" > "$VF_DONORS"
grep -rl "$WORK/" "$W/VehicleForge" --include=*.json | while read -r f; do sed -i "s|$WORK/|$W/|g" "$f"; done
export WORK=$W LOCALAPPDATA=$W VR_FORGE_WORK=$W; fresh; donors=(); dirs=(); for x in "$@"; do donors+=("${x%%=*}"); done
(cd "$VR"; VF_DONORS= "$PY" -B tools/donorfacts.py "$VF_DONORS" "${donors[@]}" > "$OUT/types-$S.log"; "$PY" -B -W ignore tools/donorfacts.py "$VF_DONORS" "${donors[@]}" --install >> "$OUT/types-$S.log")
cd "$FORGE_CLONE"
for x in "$@"; do n=${x#*=}; "$PY" -B -W ignore "$T/copycar.py" "${x%%=*}" "$n" "$D/$n" --wheels >> "$OUT/types-$S.log" 2>&1 || { tail -7 "$OUT/types-$S.log"; exit 1; }; dirs+=("$D/$n"); done
"$PY" -B -W ignore "$T/stagecopy.py" "$VFS/build/startup-$S" "${dirs[@]}" >> "$OUT/types-$S.log" 2>&1 || { tail -9 "$OUT/types-$S.log"; exit 1; }
"$PY" -B "$ROOT/phoenix77gt/tools/raytrace.py" ~/.cache/phoenix-rt "$VFS/build/startup-$S" | tail -1 | cut -c1-120
rm -rf "$OUT/copies/startup-${S:?}"
