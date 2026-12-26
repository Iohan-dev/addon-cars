#!/bin/bash
# windows.sh RUN...: what the game says about windows 0 to 9 of each car (1 = whole; 0 left, 1 right, 2 to 5 other doors, 6 to 9 screens and small panes), each time it changes
cd "$(dirname "$0")/../../build/lab/runs"; for r in "$@"; do echo "== $r: $(grep -h '^extra add-ons' "$r.out") $(grep -oh UNCHANGED "$r.out")"
  awk '/windows=/{split($2,a,"=");w=$0; sub(/.*windows=/,"",w); w=substr(w,1,10); b=$0; sub(/.*body=/,"",b); k=a[2]" "w" body "substr(b,1,5); if(k!=p[a[2]]){print "  ",k,$5; p[a[2]]=k}}' "$r/mods/.pengvin/logs/phoenix-drive.log"; done
