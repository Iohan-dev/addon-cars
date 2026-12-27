#!/bin/bash
# queue.sh add NAME SET SECONDS VIEWS [VAR=VALUE...]   puts a game run in the queue (options as in go.sh, e.g. CMP= for no stock car)
# queue.sh work                                        runs the queue, one after another, until it is empty for 20 s
# queue.sh list                                        waiting runs, and one line per finished run
# Only one game may run at a time. Waiting runs are files in build/lab/queue; a finished one moves to queue/done.
. "$(dirname "$0")/common.sh"; Q=$OUT/queue; mkdir -p "$Q/done"
case ${1:-list} in
add) shift; [ ! -e "$OUT/runs/$1" ] || { echo "run $1 exists, take another name"; exit 1; }
  for v in ${4//,/ }; do grep -q "^    (\"$v\"," "$ROOT/phoenix77gt/drive/views.rs" || { echo "no view called $v (list: phoenix77gt/drive/views.rs)"; exit 1; }; done   # the mod stops at an unknown name, a run for nothing
  printf '%s\n' "$@" > "$Q/$(date +%s%N)-$1"; ls "$Q" | grep -vc '^done$';;
work) exec 9> "$Q.lock"; flock -n 9 || { echo "already at work"; exit 1; }; empty=0
  while [ $empty -lt 4 ]; do
    f=$(find "$Q" -maxdepth 1 -type f | sort | head -1); [ -n "$f" ] || { empty=$((empty+1)); sleep 5; continue; }
    empty=0; mapfile -t a < "$f"
    while pgrep -f "pengvin (run|title) " >/dev/null; do sleep 3; done
    echo "== $(date +%H:%M) ${a[*]}"
    env SET="${a[1]}" "${a[@]:4}" bash "$LAB/go.sh" "${a[0]}" "${a[2]}" "${a[3]}" 9>&-
    L=$(readlink -f "$OUT/runs/${a[0]}")
    grep -hoaE 'unhandled exception 0x[0-9a-f]+ at 0x[0-9a-f]+' "$L/logs/last.log" 2>/dev/null | tee -a "$OUT/runs/${a[0]}.out" || true
    if grep -q "CalledProcessError.*build" "$OUT/runs/${a[0]}.log" 2>/dev/null && [ ! -e "$OUT/runs/${a[0]}" ]; then     # a test mod doesn't compile: the run waits for the repair
      echo "${a[0]}: the test mods don't compile, next try in 30 s"; rm -f "$OUT/runs/${a[0]}.log" "$OUT/runs/${a[0]}.out"; sleep 30; continue; fi
    mv "$f" "$Q/done/"
  done;;
list) find "$Q" -maxdepth 1 -type f | sort | while read -r f; do tr '\n' ' ' < "$f"; echo; done;;
esac
