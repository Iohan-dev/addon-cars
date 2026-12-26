#!/bin/bash
# leaveout.sh SET NAME=WHAT...: startup set build/startup-SET with one Vitello copy per NAME (7 letters), each without WHAT
# (see vehicle-research/tools/leaveout.py; "all" leaves nothing out). Run it with SET=startup-SET go.sh ...
. "$(dirname "$0")/common.sh"; set -e -o pipefail; S=${1:?set}; shift
bash "$LAB/control.sh" "$S-whole" $(printf '%s\n' "$@" | sed 's/=.*//')
rm -rf "$VFS/build/startup-${S:?}"
"$PY" -B "$VR/tools/leaveout.py" "$VFS/build/startup-$S-whole" "$VFS/build/startup-$S" $(printf '%s\n' "$@" | grep -v '=all$')
