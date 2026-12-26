#!/bin/bash
# next.sh N: waits until N more runs of the queue are finished (at most 9 minutes), then lists what happened.
. "$(dirname "$0")/common.sh"; Q=$OUT/queue; a=$(ls "$Q/done" | wc -l); for i in $(seq 105); do [ $(($(ls "$Q/done" | wc -l)-a)) -ge "${1:-1}" ] && break; sleep 5; done
for f in $(ls -t "$Q/done" | head -${1:-1}); do n=${f#*-}; echo "== $n"; grep -aE "extra add|auto_item_done|exception|CHANGED|No pic" "$OUT/runs/$n.out" | grep -v UNCHANGED | cut -c1-120; done; find "$Q" -maxdepth 1 -type f | wc -l
