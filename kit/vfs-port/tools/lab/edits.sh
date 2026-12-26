#!/bin/bash
# edits.sh SET "NAME=EDIT"...: startup set build/startup-SET with one Vitello copy per NAME (7 letters), each with one edit of its model
# files, e.g. "vitnoex=hide exhaust -- hide engine" (see vehicle-research/tools/edits.py). "NAME=" is a plain control copy.
. "$(dirname "$0")/common.sh"; set -e -o pipefail; S=${1:?set}; shift; a=()
for x in "$@"; do e=${x#*=}; [ -n "$e" ] && e=" $("$PY" -B "$VR/tools/edits.py" "${DONOR:-vitello}" $e)"; a+=("${x%%=*}=--wheels$e"); done
LABWORK=$LABS/vehicle-forge-lab-$S bash "$LAB/control.sh" "$S" "${a[@]}"
rm -rf "$LABS/vehicle-forge-lab-${S:?}"
