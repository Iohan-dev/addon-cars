#!/bin/bash
# newcar.sh --check DIR: only looks at the model and car.toml, under a minute; builds nothing.
# newcar.sh DIR [SET]: from a model in the agreed layout (vehicle-research/tools/newcar.py) to a checked startup set build/startup-SET.
# ALSO=FILE.vehicle: another car, built from its source into the same set (a finished package of an older compiler is refused). Run its own last steps afterwards (Furai: tools/blender/finish.sh).
# DIR holds car.toml and the model; SET: default the car's model name. About two minutes. Uses a workspace of its own.
. "$(dirname "$0")/common.sh"; set -e -o pipefail; ONLY=; [ "${1:-}" != --check ] || { ONLY=1; shift; set -- "$1" "check$$"; }; D=$(cd "${1:?folder}" && pwd); T=$VR/tools
CAR=$(sed -n 's/^model *= *"\([a-z0-9_]*\)".*/\1/p' "$D/car.toml"); export DONOR=$(sed -n 's/^donor *= *"\([a-z0-9]*\)".*/\1/p' "$D/car.toml"); S=${2:-${CAR:?no model in car.toml}}; L=$D/build.log
SRC=$WORK/VehicleForge; W=$LABS/vehicle-forge-lab-$S; rm -rf "${W:?}" "$VFS/build/startup-${S:?}"; mkdir -p "$W/VehicleForge/Installed"; trap 'rm -rf "${W:?}"' EXIT
for x in GameData References catalog.json Compression; do [ ! -e "$SRC/$x" ] || cp -a --reflink=auto "$SRC/$x" "$W/VehicleForge/"; done
[ ! -d "$SRC/Installed/phoenix77gt" ] || cp -a --reflink=auto "$SRC/Installed/phoenix77gt" "$W/VehicleForge/Installed/"
grep -rl "$SRC/" "$W/VehicleForge" --include=*.json | while read -r f; do sed -i "s|$SRC/|$W/VehicleForge/|g" "$f"; done
export VR_DRAFT=1   # the table is packed to its final size by the last step, shopitem.py
export WORK=$W LOCALAPPDATA=$W VR_FORGE_WORK=$W; case $DONOR in phoenix|vitello) fresh;; *)   # any other donor: what the compiler must know about it is read from the game's own files
  export FORGE_CLONE=$VFS/build/vehicle-forge-any VR_FORGE=$VFS/build/vehicle-forge-any VF_DONORS=$W/donors.json; echo "{}" > "$VF_DONORS"; DONOR=vitello fresh
  (cd "$VR"; VF_DONORS= "$PY" -B tools/donorfacts.py "$VF_DONORS" "$DONOR"; "$PY" -B -W ignore tools/donorfacts.py "$VF_DONORS" "$DONOR" --install) > "$D/donor.log" 2>&1 || { tail -5 "$D/donor.log"; exit 1; };; esac
export VF_LAMP_POINTS=${VF_LAMP_POINTS-$CAR:4000}  # glow points of the new car's lamps, if its donor has fewer
fail(){ echo "$1:"; tail -"${2:-12}" "$L"; exit 1; }
echo "1/5 project"; "$PY" -B -W ignore "$T/newcar.py" "$D"; [ -z "$ONLY" ] || exit 0
(cd "$T"; "$PY" -B -W ignore liverymap.py "$D/build.vehicle") || fail "picture coordinates for the liveries"   # E087
echo "2/5 compile"; forge build "$D/build.vehicle" > "$L" 2>&1 || fail "the compiler stopped"
grep -i "^warning\|unmatched\|no matching" "$L" || true; N=$(sed -n 's/^native package: //p' "$L" | tail -1)
if [ -n "${ALSO:-}" ]; then forge build "$(realpath "$ALSO")" > "$L.also" 2>&1 || { L=$L.also; fail "the compiler stopped at $ALSO"; }; forge install "$(sed -n 's/^native package: //p' "$L.also" | tail -1)" >> "$L.also" 2>&1; fi
echo "3/5 register"; { forge install "$N"; forge startup "$VFS/build/startup-$S"; "$PY" -B "$ROOT/phoenix77gt/tools/raytrace.py" ~/.cache/phoenix-rt "$VFS/build/startup-$S"; } >> "$L" 2>&1 || fail "registration failed"
echo "4/5 lamps"; cd "$VFS/build"; X=startup-$S; rm -rf "$X.a" "$X.b"; "$PY" -B -W ignore "$T/newcar.py" "$D" --lamps "$X" 2>> "$L" || fail "lamps"
if [ -s "$D/joints.txt" ] && grep -q rebind "$D/joints.txt"; then "$PY" -B -W ignore "$T/patchset.py" "$X" "$X.a" "$CAR" $(cat "$D/joints.txt") >> "$L" 2>&1 || fail "lens joints"; rm -rf "${X:?}"; mv "$X.a" "$X"; fi
"$PY" -B -W ignore "$T/patchset.py" "$X" "$X.a" "$CAR" $(cat "$D/lens.txt") >> "$L" 2>&1 || fail "lens shader"
again(){ rm -rf "$X.b"; "$PY" -B -W ignore "$T/patchset.py" "$X.a" "$X.b" "$CAR" $1 >> "$L" 2>&1 || fail "$2"; rm -rf "${X:?}.a"; mv "$X.b" "$X.a"; }
if [ "$(cat "$D/lenses.json")" != "{}" ]; then T1=$(mktemp -d); cp "$D/lenses.json" "$T1/l.json"; again "lenses $T1/l.json" "lamp strips"; rm -rf "${T1:?}"; fi  # long lenses, LAM-006
[ -z "$(tr -d '[:space:]' < "$D/floor.txt")" ] || again "$(cat "$D/floor.txt")" "trunk floor"                                                                 # DOO-005
B=$(sed -n 's/^body *= *"\(.*\)".*/\1/p' "$D/car.toml"); if grep -qa '"dial_film"' "$D/${B:-body.glb}"; then again "dials $DONOR" "dials"; fi              # INS-001
"$PY" -B -W ignore "$T/setfield.py" "$X.a" "$X.b" "@$D/points.txt" >> "$L" 2>&1 || fail "lamp points"
rm -rf "${X:?}" "$X.a"; mv "$X.b" "$X"
"$PY" -B -W ignore "$T/lampsizes.py" --fix-set "$X" "$CAR" >> "$L" 2>&1 || fail "lamp sizes"  # brightness of the lenses, LAM-004
"$PY" -B -W ignore "$T/glassmarks.py" "$X" "$CAR" >> "$L" 2>&1 || fail "windscreen stickers"  # E089
if grep -qE '^\[(\[part\]|wheels)\]' "$D/car.toml"; then mv "$X" "$X.a"; "$PY" -B -W ignore "$T/addparts.py" "$X.a" "$X" "$CAR" "$D/car.toml" "$D/build.vehicle" 2>> "$L" | tee -a "$L" || fail "workshop parts"; rm -rf "${X:?}.a"; fi   # E077
O=$(sed -n 's/^sound *= *"\([a-z0-9_]*\)".*/\1/p' "$D/car.toml"); [ -z "$O" ] || "$PY" -I -c 'import json, sys; p, c, o = sys.argv[1:]; i = json.load(open(p)); i.setdefault("sounds", {})[c] = o; json.dump(i, open(p, "w"), indent=2)' "$X/index.json" "$CAR" "$O"   # SOU-002
P=$(sed -n '/^\[/q; s/^price *= *\([0-9]*\).*/\1/p' "$D/car.toml"); VR_DRAFT=${ALSO:+1} "$PY" -B -W ignore "$T/shopitem.py" "$X" "$CAR${P:+=$P}" >> "$L" 2>&1 || fail "shop item"   # E086
echo "5/5 check"; "$PY" -B -W ignore "$T/checkcar.py" "$VFS/build/startup-$S" "$CAR" "$DONOR" | tee "$D/check.txt" | grep -v "^ok" || true
