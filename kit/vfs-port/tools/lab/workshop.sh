#!/bin/bash
# workshop.sh NAME SECONDS KEYS: drives the first car of $SET ($ONLY) into Euroform Automotive $AT seconds after launch, presses KEYS
# (150:Enter,153:Down ... in seconds after launch; Enter A, Back B, arrows, Q LB, E RB, X, Y) and puts the log and a sheet of the pictures from then on into build/lab/runs/NAME (E076). Other settings as in go.sh.
. "$(dirname "$0")/common.sh"; R=$OUT/runs/$1
PHOENIX_KEEP=1 PHOENIX_ONLY=$ONLY PHOENIX_PLACE=-1157.8,-154,2.5 PHOENIX_SHOP=-1157.8,-146.5,2.8,0,12 PHOENIX_SHOPLOG=1 PHOENIX_SHOP_AT=${AT:-50} PHOENIX_KEYS=$3 \
  CMP=${CMP-} bash "$LAB/go.sh" "$1" "$2" shop
[ -L "$R" ] || { echo "no run"; exit 1; }
P=$(ls -d "$R"/logs/*.shots); mkdir -p "$R/views"; cp "$P"/look*.png "$R/views/" 2>/dev/null
# the raw pictures and the staged car files are not needed any more
rm -rf "${R:?}"/logs/*.shots "${R:?}"/mods/*/provider
grep -E "stopped|auto_item_done" "$R/mods/.pengvin/logs/phoenix-drive.log" | cut -c1-160
cd "$R/views" && magick montage $(ls look*.png | sort -V | tail -n +$(( ${AT:-50} + 1 ))) -tile 6x -geometry 480x270+2+2 "$OUT/sheet-$1.jpg" && echo "sheet $OUT/sheet-$1.jpg"
