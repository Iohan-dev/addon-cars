#!/bin/bash
# ghidra.sh import            import the game file once, without automatic analysis; the game file is only read
# ghidra.sh decompile RVA...  C code and listing of the functions that contain these offsets, into work/decompiled/
# Analysing the whole 120 MB file is not needed: a function is analysed when a question calls for it.
# The output is game code. It stays in work/ and is never committed; findings describe it in words.
T=$(cd "$(dirname "$0")" && pwd); eval "$(python3 "$T/locations.py")"; P=$WORK/ghidra; mkdir -p "$P" "$WORK/decompiled"
export MAXMEM=${GHIDRA_MEM:-12G}; run(){ nice "$GHIDRA/support/analyzeHeadless" "$P" gta6 "$@" -scriptPath "$T" 2>&1; }
cmd=$1; shift; L=$P/$cmd.log; E=$(basename "$EXE")
case $cmd in
 import) run -import "$EXE" -noanalysis > "$L";;
 decompile) run -process "$E" -noanalysis -readOnly -postScript Decompile.java "$WORK/decompiled" "$@" > "$L";;
esac; s=$?; grep -E "ERROR|Exception|RESULT|REPORT: (Import|Save)" "$L" | cut -c1-240; exit $s
