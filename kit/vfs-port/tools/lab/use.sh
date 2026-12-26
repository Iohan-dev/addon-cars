#!/bin/bash
# use.sh NATIVE_DIR: install an earlier build again and rebuild the startup set.
. "$(dirname "$0")/common.sh"; set -e -o pipefail; idle
fresh
{ forge install "$1"; startup startup-furai2; } > "$OUT/use.log" 2>&1 || { tail "$OUT/use.log"; exit 1; }
echo "in use: $1"
