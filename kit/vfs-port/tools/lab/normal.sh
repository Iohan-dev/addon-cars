#!/bin/bash
# normal.sh NAME [TIMES]: normal variation. The unmodified copy (startup-ownname: control car with its own name in the handling file) against the stock Vitello, TIMES times (3):
# A = undamaged car: driving, then both lids by prompt. B = three equal crashes, repaired in between. Results: runs/NAME{a,b}N.
cd "$(dirname "$0")"; export SET=${SET:-startup-ownname}
for i in $(seq "${2:-3}"); do
  PHOENIX_PRESS=0x47496305 bash go.sh "$1a$i" 20 gasturn,nose,hood; sleep 3
  bash go.sh "$1b$i" 20 wear1,wear2,wear3; sleep 3
done
