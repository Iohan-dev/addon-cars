#!/bin/bash
# fields.sh SET NAME[:RECORD.PATH=VALUE]...: startup set build/startup-SET with one Vitello copy per NAME (7 letters), each with one or
# more metadata fields changed (see vehicle-research/tools/setfield.py). A bare NAME is a plain control copy.
. "$(dirname "$0")/common.sh"; set -e -o pipefail; S=${1:?set}; shift
LABWORK=$LABS/vehicle-forge-lab-$S bash "$LAB/control.sh" "$S-whole" $(printf '%s\n' "$@" | sed 's/:.*//' | sort -u)
rm -rf "$VFS/build/startup-${S:?}" "$LABS/vehicle-forge-lab-${S:?}"; c=()
for x in "$@"; do case $x in *:*) c+=("$x");; esac; done
"$PY" -B "$VR/tools/setfield.py" "$VFS/build/startup-$S-whole" "$VFS/build/startup-$S" "${c[@]}"
rm -rf "$VFS/build/startup-${S:?}-whole"
