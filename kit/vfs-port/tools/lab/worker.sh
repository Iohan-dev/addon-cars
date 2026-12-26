#!/bin/bash
# worker.sh NAME [agy options...]   runs the Gemini worker (Antigravity CLI) on build/worker/NAME/brief.md, in a cage.
# It sees this project, the donors' data and the game folder read-only; it can write only to build/worker/NAME (also its home there).
# Not visible: the rest of the home folder, saves, keys, the git history, the system keyring. So it has a sign-in of its own:
# worker.sh --login                 the person signs in once; the sign-in stays in build/worker/.home
# It may run commands (rule in build/worker/.home/.gemini/antigravity-cli/settings.json, allowed by the user on 24 Dec); they stay in the cage.
# Network stays open, since the model runs at Google: what the worker reads is sent there. Never starts the game.
# CAGE="command ..." runs another command in the same cage, to look at what is visible.
. "$(dirname "$0")/common.sh"; set -e; N=${1:?name}; shift; W=$OUT/../worker/$N; [ "$N" != --login ] || W=$OUT/../worker/login; mkdir -p "$W" "$OUT/../worker/.home"; W=$(cd "$W" && pwd); H=$HOME
hide=(); for g in "$ROOT/.git" "$VR/.git"; do [ ! -d "$g" ] || hide+=(--tmpfs "$g"); done
for f in "$VFS"/build/play-* "$VFS"/build/stage* "$VFS"/build/save-*; do [ ! -d "$f" ] || hide+=(--tmpfs "$f"); done      # profiles with copies of saves
for f in ${HIDE:-}; do hide+=(--tmpfs "$VR/$f"); done      # HIDE="findings experiments": own notes the worker should not copy from
cage=(bwrap --ro-bind /usr /usr --ro-bind /etc /etc --symlink usr/lib /lib --symlink usr/lib /lib64 --symlink usr/bin /bin --symlink usr/bin /sbin
  --proc /proc --dev /dev --tmpfs /tmp --tmpfs /run --ro-bind-try /run/systemd/resolve /run/systemd/resolve --tmpfs /home --bind "$VFS/build/worker/.home" "$H"
  --ro-bind "$ROOT" "$ROOT" "${hide[@]}" --ro-bind "$DONOR_DIR" "$DONOR_DIR" --ro-bind "$GAME_DIR" "$GAME_DIR" --bind "$W" "$W"
  --ro-bind "$(readlink -f "$H/.local/bin/agy")" /tmp/agy
  --unshare-pid --unshare-ipc --unshare-uts --die-with-parent --chdir "$W" --clearenv --setenv HOME "$H" --setenv PATH /usr/bin --setenv LANG C.UTF-8
  --setenv GAME_DIR "$GAME_DIR" --setenv DONOR_DIR "$DONOR_DIR")
if [ -n "${CAGE:-}" ]; then exec "${cage[@]}" --new-session /bin/bash -c "$CAGE"; fi
[ "$N" != --login ] || exec "${cage[@]}" --setenv TERM "${TERM:-xterm}" /tmp/agy login --no-browser
exec "${cage[@]}" --new-session /tmp/agy --no-server --sandbox --mode accept-edits --settings '{"useG1Credits":false,"allowNonWorkspaceAccess":true}' --add-dir "$ROOT" \
  --model "${WORKER_MODEL:-gemini-4-neon-high}" --output-format stream-json "$@" -p "Read $W/brief.md and follow it. Write only inside $W."
