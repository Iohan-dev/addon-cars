#!/bin/bash
# cars.sh SET: both cars of our own in one startup set build/startup-SET, with their workshop parts: the i8 (folder i8) and the Furai as furai.sh last built it, without its stickers.
# The stickers, the wing flap, the splitter and the canards are parts for the workshop (furai/parts.toml, E085). About ten minutes. The set and the files of furai.sh stay as they are.
set -euo pipefail; cd "$(dirname "$0")/../.."; S=${1:?name of the set}; OUT=build/startup-$S; PY=$PWD/build/forge-venv/bin/python; VR=$PWD/../vehicle-research/tools; [ -d "$VR" ] || VR=$PWD/../../tools
export VF_LAMP_POINTS=dybmwi8:4000,dyfurai:3000
"$PY" -B -I tools/gta5/furai_stickers.py build/furai-vitello build/furai-clean
mkdir -p build/furai-livery; (cd "$VR"; "$PY" -B -W ignore liverymap.py "$OLDPWD/build/furai-clean/dyfurai.vehicle" "$OLDPWD/build/furai-livery/dyfurai.vehicle")   # E087
export VR_DRAFT=1   # the table gets its final size in the last step
ALSO=build/furai-livery/dyfurai.vehicle bash tools/lab/newcar.sh i8 "$S"
bash tools/blender/finish.sh build/furai-livery "$OUT"
rm -rf "${OUT:?}.bare"; mv "$OUT" "$OUT.bare"
(cd "$VR"; "$PY" -B -W ignore addparts.py "$OLDPWD/$OUT.bare" "$OLDPWD/$OUT" dyfurai "$OLDPWD/furai/parts.toml" "$OLDPWD/build/furai-vitello/dyfurai.vehicle"); rm -rf "${OUT:?}.bare"
(cd "$VR"; VR_DRAFT= "$PY" -B -W ignore shopitem.py "$OLDPWD/$OUT" dybmwi8 dyfurai)   # E086
(cd "$VR"; "$PY" -B -W ignore glassmarks.py "$OLDPWD/$OUT" dyfurai dybmwi8)   # windscreen stickers, E089
"$PY" -I - "$OUT/index.json" <<'P'
import json, sys
i = json.load(open(sys.argv[1])); print("cars:", ", ".join(sorted(i.get("sounds", {}))))
P
