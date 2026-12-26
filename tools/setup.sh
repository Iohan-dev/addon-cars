#!/bin/bash
# setup.sh: link Vehicle Forge, build the archive reader, list the vehicle metadata archive, install the commit check.
# Afterwards tools/stock.py all copies the stock vehicles the findings use.
set -e; T=$(cd "$(dirname "$0")" && pwd); eval "$(python3 "$T/locations.py")"; cd "$T/.."
mkdir -p "$WORK" "$DONORS"; ln -sfn "$CLONE" forge
(cd tools/rtread && cargo build --release -q)
"$T/rtread/target/release/rtread" "$EXE" "$GAME/packs.rpf" 0x8ac6000 list > "$DONORS/packlist.txt"; wc -l < "$DONORS/packlist.txt"
printf '#!/bin/sh\nexec python3 checks/check_public.py\n' > .git/hooks/pre-commit; chmod +x .git/hooks/pre-commit
# layouts (seats and entry points), read by layout.py
mkdir -p "$DONORS/arch/layouts"; "$T/rtread/target/release/rtread" "$EXE" "$GAME/packs.rpf" 0x8a4a000 list > "$WORK/layouts.list"
"$T/rtread/target/release/rtread" "$EXE" "$GAME/packs.rpf" 0x8a4a000 dumpall "$DONORS/arch/layouts"
# traffic groups and other game data, read by traffic.py and arch.py (0.5 GB)
for a in data common; do mkdir -p "$DONORS/arch/$a"; "$T/rtread/target/release/rtread" "$EXE" "$GAME/$a.rpf" 0 list > "$WORK/$a.list"; "$T/rtread/target/release/rtread" "$EXE" "$GAME/$a.rpf" 0 dumpall "$DONORS/arch/$a"; done
"$PYTHON" "$T/arch.py" data > "$WORK/data.names"
# the two sound tables (soundrec.py), the traffic schedule (schedule.py) and the item files (catalog.py)
RT="$T/rtread/target/release/rtread"; mkdir -p "$DONORS/arch/audio" "$DONORS/arch/named"
"$RT" "$EXE" "$GAME/audio.rpf" 0x2000 dump 3 "$DONORS/arch/audio/game_common.rel"; "$RT" "$EXE" "$GAME/audio.rpf" 0x2000 dump 15 "$DONORS/arch/audio/sounds_common.rel"
"$RT" "$EXE" "$GAME/levels.rpf" 0 dump 2077 "$DONORS/arch/named/popcycle.bin"
"$PYTHON" "$T/catalog.py" --unpack
# names of fields and files that occur as words in the game's own clear text, kept in work/names.txt (private)
[ -s "$WORK/names.txt" ] || "$PYTHON" -W ignore "$T/addnames.py" --harvest > "$WORK/harvest.txt"
