#!/bin/bash
# garage.sh SET [CAR...]: buys our cars in the game, one run per car, and keeps the result as the test save build/saves-garage, from which "run.py play" starts (E086).
# CAR: default every car of the set with a shop item of its own (shopitem.py). Starts from build/saves-clean, or from FROM=FOLDER, e.g. FROM=build/saves-garage to add a car.
# A last run loads the save again and counts the cars. Only then does it replace the old build/saves-garage, which stays as saves-garage.before. About 3 minutes a car. Nobody's own saves are read or written.
set -euo pipefail; . "$(dirname "$0")/common.sh"; idle; cd "$VFS"
S=${1:?name of the set, e.g. startup-both}; shift; FROM=$(realpath "${FROM:-build/saves-clean}"); N=$(date +%m%d%H%M); I=build/$S/index.json
[ $# -gt 0 ] || set -- $("$PY" -I -c 'import json, sys; print(*json.load(open(sys.argv[1]))["shop"])' "$I")
items(){ "$PY" -I - "$I" "$1" <<'P'   # the pairs for PHOENIX_ITEM_AS, this car's first, then its price
import json, sys
shop = json.load(open(sys.argv[1]))["shop"]; car = sys.argv[2]
print(",".join(f"{shop[c]['item']}={shop[c]['donor']}" for c in sorted(shop, key=lambda c: c != car)), shop[car]["price"] or "")
P
}
said(){ grep -a " $2" "$OUT/runs/$1/mods/.pengvin/logs/phoenix-drive.log" | cut -c1-240; }
for c; do
  R=ga$N-$c; read -r as price <<< "$(items "$c")"
  env SET="$S" SAVES="$FROM" CMP= PHOENIX_ONLY="$c" PHOENIX_BUY=buy PHOENIX_ITEM_AS="$as" ${price:+PHOENIX_PRICE="$price"} bash "$LAB/go.sh" "$R" 7 front,left,rear,right,top,eye,front,left > /dev/null
  said "$R" "buy done" || true; said "$R" "buy save accepted=1" > /dev/null && said "$R" "buy done parked=true" > /dev/null || { echo "$c was not bought: $OUT/runs/$R"; said "$R" "buy" | tail -5; exit 1; }
  FROM=$(readlink -f "$OUT/runs/$R")/saves-after
done
R=ga$N-check; read -r as price <<< "$(items "$1")"
env SET="$S" SAVES="$FROM" CMP= PHOENIX_ONLY="$1" PHOENIX_BUY=owned PHOENIX_ITEM_AS="$as" bash "$LAB/go.sh" "$R" 5 front,left,rear,eye > /dev/null
for c; do said "$R" "buy car $("$PY" -I -c 'import json, sys; print(json.load(open(sys.argv[1]))["shop"][sys.argv[2]]["item"])' "$I" "$c") " || { echo "$c is gone after loading: $OUT/runs/$R"; exit 1; }; done
G=build/saves-garage; rm -rf "$G.new"; cp -r "$FROM" "$G.new"; rm -rf "$G.before"; [ ! -d "$G" ] || mv "$G" "$G.before"; mv "$G.new" "$G"; echo "in $G: $*"
