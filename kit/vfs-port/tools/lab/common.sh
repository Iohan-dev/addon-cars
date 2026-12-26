# Shared paths of the lab tools. Everything they write goes to $OUT (build/lab), which survives a reboot.
LAB=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); VFS=$(cd "$LAB/../.." && pwd); ROOT=$(cd "$VFS/.." && pwd)
VR=$ROOT/vehicle-research; [ -d "$VR" ] || VR=$(cd "$ROOT/.." && pwd)  # the research folder, or the one this kit lies in
OUT=$VFS/build/lab; mkdir -p "$OUT/runs"
export WORK=${FORGE_WORK:-$HOME/.local/share/vehicle-forge-linux-vitello}
LABS=${LABS:-$(dirname "$WORK")}  # throwaway workspaces of the test cars lie next to the real one
export FORGE_CLONE=${FORGE_CLONE:-$VFS/build/vehicle-forge-furai}
export GAME_DIR=${GAME_DIR:-$(sed -n 's/^game *= *"\(.*\)"/\1/p' ~/.config/PengVIn/config.toml)}
export DONOR_DIR=${DONOR_DIR:-$HOME/.cache/donors}
export LOCALAPPDATA=$WORK QT_QPA_PLATFORM=offscreen PY=$VFS/build/forge-venv/bin/python
forge(){ (cd "$FORGE_CLONE" && "$PY" -B -W ignore "$VFS/forge-linux/compile.py" --workspace "$WORK" "$@"); }
idle(){ ! pgrep -f "pengvin (run|title) " >/dev/null || { echo "A game is running"; exit 1; }; }
# Startup set $1 from the installed packages, with ray-tracing structures.
startup(){ rm -rf "$VFS/build/${1:?}"; forge startup "$VFS/build/$1"; "$PY" -B "$ROOT/phoenix77gt/tools/raytrace.py" ~/.cache/phoenix-rt "$VFS/build/$1"; }
# Vehicle Forge remembers the disk's device number, which Linux can change at a reboot. It then reports "Original game
# files changed" although nothing did. Its own prepare step verifies them again; it takes a second when nothing changed.
fresh(){ forge prepare --game "$GAME_DIR" --donor "${DONOR:-vitello}" > "$OUT/prepare.log" 2>&1 || { tail -5 "$OUT/prepare.log"; exit 1; }; }
