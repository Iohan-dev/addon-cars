#!/bin/bash
# A GTA V car mod -> an ordinary .glb, for importcar.py (../../../IMPORT.md, step 1). Nothing from the mod is run.
#   mod.sh setup            once: clones CodeWalker at a pinned commit into build/codewalker and builds the reader (needs git and the .NET SDK 10)
#   mod.sh list MOD.rpf     the models in it
#   mod.sh convert MOD.rpf MODEL OUT    OUT/MODEL.glb and OUT/convert-info.json. MODEL: the name in the list, without .yft; several with commas, for a mod's workshop parts (then OUT/MODEL-info.json)
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); PORT=$(cd "$HERE/../.." && pwd); PIN=485d56bec00262ed7fa472261cce7bbc6202b96e
F=$PORT/build/vehicle-forge; [ -d "$F" ] || F=$PORT/build/vehicle-forge-furai; READER=$F/tools/gta5
say(){ sed -n '2,6s/^# *//p' "$0"; exit 1; }
[ -d "$READER" ] || { echo "Vehicle Forge is missing: run tools/lab/setup.sh first"; exit 1; }
case ${1:-} in
setup)
    C=$PORT/build/codewalker; [ -d "$C/.git" ] || git clone -q --no-checkout https://github.com/dexyfex/CodeWalker "$C"
    git -C "$C" checkout -q "$PIN"; dotnet build "$READER/Read.csproj" -c Release -p:CodeWalkerRoot="$C" -v quiet;;
list|convert)
    [ -f "$READER/bin/Release/net8.0/Read.dll" ] || { echo "The reader is missing: $0 setup"; exit 1; }
    MOD=$(realpath "${2:?}"); T=$(mktemp -d); trap 'rm -rf "${T:?}"' EXIT; mkdir "$T/bin" "$T/data"; ln -s "$HERE/dotnet-sandbox" "$T/bin/dotnet"
    OUT=; [ "$1" = list ] || { mkdir -p "${4:?}"; OUT=$(realpath "$4"); }
    export GTA5_READER=$READER/bin/Release/net8.0 PATH="$T/bin:$PATH" LOCALAPPDATA="$T/data"; cd "$F"
    if [ "$1" = list ]; then "$PORT/build/forge-venv/bin/python" -I -B "$HERE/convert.py" "$MOD"
    else "$PORT/build/forge-venv/bin/python" -I -B "$HERE/convert.py" "$MOD" "$3" "$OUT"; fi;;
*) say;;
esac
