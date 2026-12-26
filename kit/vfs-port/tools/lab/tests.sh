#!/bin/bash
# tests.sh [NAMES]: Vehicle Forge test files, 12 at a time, each in its own process. Prints failures only and
# compares them with the known ones. FORGE_CLONE picks the clone.
. "$(dirname "$0")/common.sh"; O=$OUT/tests-$(basename "$FORGE_CLONE"); mkdir -p "$O"; export O
KNOWN="test_fragment_streams test_game_environment test_glb_geometry test_package_status test_position_buffer test_progress test_projects test_studio_launcher"
ref(){ dirname "$(ls "$1"/VehicleForge/References/*/"$2" | head -1)"; }
export FORGE_TEST_VITELLO_DIR=$(ref "$WORK" vitello.zft) FORGE_TEST_PHOENIX_DIR=$(ref ~/.local/share/vehicle-forge-linux phoenix.zft) FORGE_TEST_DATA_ARCHIVE=$GAME_DIR/data.rpf
cd "$FORGE_CLONE"; [ $# -gt 0 ] || set -- $(ls tests/test_*.py | xargs -n1 basename -s .py)
printf '%s\n' "$@" | xargs -P 12 -I{} sh -c 'PYTHONPATH=compiler:studio:research:.:tests timeout 110 "$PY" -B -m unittest tests.{} > "$O/{}" 2>&1; echo "{} $? $(grep -E "^Ran|^OK|^FAILED" "$O/{}" | tr "\n" " ")"' | sort > "$O.txt"
echo "passed $(grep -c ' 0 ' "$O.txt") of $#"; bad=0
while read -r n rest; do case " $KNOWN " in *" $n "*) echo "known  $n $rest";; *) echo "NEW    $n $rest"; bad=1;; esac; done < <(grep -v ' 0 ' "$O.txt")
exit $bad
