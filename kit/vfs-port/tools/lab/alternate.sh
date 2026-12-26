#!/bin/bash
# alternate.sh NAME SET ROUNDS: spawns every car of the set and the stock donor in turn, ROUNDS times in one run, each car cleared
# away before the next one. Shows whether unloading an add-on harms its donor (vehicle-research E003). Result: runs/NAME.
cd "$(dirname "$0")"; export SET=$2 PHOENIX_REPEAT=${3:-4} PHOENIX_DRIVE_CLEAR_EACH=1
bash go.sh "$1" 3 right
R=../../build/lab/runs/$1; L="$(readlink -f "$R")"
echo "cars spawned: $(grep -c "^\[INFO\] seated=" "$L/mods/.pengvin/logs/phoenix-drive.log") of $(($(sed -n 's/^extra add-ons: //p' $R.out | tr ',' '\n' | wc -l)*PHOENIX_REPEAT))," \
  "$(grep -hoaE 'unhandled exception 0x[0-9a-f]+ at 0x[0-9a-f]+' "$L"/logs/last.log || echo no crash)" | tee -a "$R.out"
