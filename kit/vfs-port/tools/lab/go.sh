#!/bin/bash
# go.sh NAME LOOK_S VIEWS: every add-on of the startup set ($SET, default startup-furai2) but the Phoenix GT,
# then the stock cars in $CMP (default vitello). Result: build/lab/runs/NAME (link to the run) and NAME.out.
# SAVES=FOLDER starts from the saves another run left (its saves-after).
# STOCK= STAGE=stage6-look runs the Phoenix GT and the stock Phoenix instead.
. "$(dirname "$0")/common.sh"; idle; D=$OUT/runs; cd "$ROOT"
[ ! -L "$D/$1" ] || { echo "run $1 exists, take another name"; exit 1; }
PHOENIX_STARTUP=$VFS/build/${SET:-startup-furai2} PHOENIX_COMPARE=${CMP-vitello} PHOENIX_LOOK_S=$2 timeout 580 \
  python3 -B vfs-port/tools/run.py "${STAGE:-stage6-look-extra}" --run --views "$3" ${SAVES:+--saves "$SAVES"} ${STOCK---no-stock} > "$D/$1.log" 2>&1; echo "exit=$?" > "$D/$1.out"
grep -E "^error|extra add-ons|auto_item_done|UNCHANGED|CHANGED|No pic|Views in|test result: F|rror:" "$D/$1.log" | cut -c1-220 >> "$D/$1.out"
R=$(sed -n 's/^Run folder //p' "$D/$1.log"); [ -n "$R" ] && ln -sfn "$R" "$D/$1"; cat "$D/$1.out"
