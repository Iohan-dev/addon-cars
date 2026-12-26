#!/bin/bash
# patches.sh SET NAME...: like edits.sh for edits that are too long for a command line, e.g. one per vertex of every pane.
# Stock Vitello copies NAME (7 letters) in build/startup-SET; the edit of each comes from the variable EDIT_NAME, "" = control. With FROM=SET2, cars of that set are edited instead.
. "$(dirname "$0")/common.sh"; set -e -o pipefail; S=startup-${1:?set}; shift; B=$VFS/build
[ -n "$FROM" ] && cur=$B/startup-$FROM || { a=(); for n in "$@"; do a+=("$n="); done; bash "$LAB/edits.sh" "${S#startup-}" "${a[@]}" > /dev/null; mv "$B/$S" "$B/$S-0"; cur=$B/$S-0; own=1; }
i=0; for n in "$@"; do e=EDIT_$n; [ -n "${!e}" ] || continue; i=$((i+1)); rm -rf "$B/${S:?}-$i"; "$PY" -B -W ignore "$VR/tools/patchset.py" "$cur" "$B/$S-$i" "$n" ${!e} | wc -l
  [ -z "$own" ] || rm -rf "${cur:?}"; cur=$B/$S-$i; own=1; done
rm -rf "$B/${S:?}"; mv "$cur" "$B/$S"; echo "$S"
