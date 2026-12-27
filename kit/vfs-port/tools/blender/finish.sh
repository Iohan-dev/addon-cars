#!/bin/bash
# finish.sh DIR SET   what a built Furai still needs, in this order: its lamps, their sizes, a lower trunk floor, a distant shape of its own, ray-tracing files, its sounds.
# DIR: folder of dyfurai.glb and dyfurai.vehicle. SET: the startup set, changed in place. furai.sh build runs it; so do test builds.
# FURAI_SOUND=<stock car>: whose sounds it takes (default furia, chosen by ear on 24 Dec 2026); "none" leaves the general car's.
set -euo pipefail
PORT=$(cd "$(dirname "$0")/../.." && pwd); DIR=$(realpath "$1"); SET=$(realpath "$2"); NAME=dyfurai
PY="$PORT/build/forge-venv/bin/python"; VR="$PORT/../vehicle-research/tools"; [ -d "$VR" ] || VR="$PORT/../../tools"; export FORGE_CLONE=${FORGE_CLONE:-$PORT/build/vehicle-forge-furai}
py() { "$PY" -B -W ignore "$@"; }
py "$PORT/tools/gta5/furai_lamps.py" "$DIR" "$SET"
cd "$VR"
py lampsizes.py --fix-set "$SET" $NAME
# The collision body is the Vitello's, and so is its trunk floor, 5 to 8 cm above the car's origin. The Furai's trunk lies 27 cm lower
# (STORAGE in furai_fit.py): without this step the items lie below that floor, and the trunk looks empty.
rm -rf "${SET:?}-floor"; py patchset.py "$SET" "$SET-floor" $NAME lift -0.6,0.6,1.6,2.1,0.04,0.085 0,0,-0.269; rm -rf "${SET:?}"; mv "$SET-floor" "$SET"
# The dials of furai_dials.py, if the model has them: the game's own picture (needles, gear, speed) in place of ours.
if grep -qa '"dial_film"' "$DIR/$NAME.glb"; then rm -rf "${SET:?}-dials"; py patchset.py "$SET" "$SET-dials" $NAME dials vitello; rm -rf "${SET:?}"; mv "$SET-dials" "$SET"; fi
# The stock file only gives the frame; its name must be as long as the car's, and the file is called after it.
SHAPE=$(mktemp -d); trap 'rm -rf "${SHAPE:?}"' EXIT
py farshape.py "$SET/sdk_addons/$NAME.zft" "$SHAPE/vitello_batchlod.zdr" vitello
rm -rf "${SET:?}-far"; py ownfar.py "$SET" "$SET-far" $NAME "$SHAPE/vitello_batchlod.zdr"; rm -rf "${SET:?}"; mv "$SET-far" "$SET"
"$PY" -B "$PORT/../phoenix77gt/tools/raytrace.py" ~/.cache/phoenix-rt "$SET"
"$PY" -I - "$SET/index.json" $NAME "${FURAI_SOUND:-furia}" <<'P'
import json, sys
path, car, donor = sys.argv[1:]; index = json.load(open(path)); sounds = index.setdefault("sounds", {}); sounds.pop(car, None)
if donor != "none": sounds[car] = donor
json.dump(index, open(path, "w"), indent=2)
P
