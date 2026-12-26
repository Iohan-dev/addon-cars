"""Keep the test game's window on its own Hyprland workspace, away from the user's mouse and keyboard.

The rule lives only in the running compositor: no config file changes, and it is off again after the run.
"""
import contextlib
import os
import shutil
import subprocess

WORKSPACE = os.environ.get("PHOENIX_WORKSPACE", "10")
# The game window; the launcher has the class "pengvin" and must not match.
# Hyprland keeps the first rule of a name: a change to this one needs a new name.
RULE = f"""
if PHOENIX_TEST_GAME == nil then
  PHOENIX_TEST_GAME = hl.window_rule({{ name = "phoenix-test-game", enabled = false,
    match = {{ class = "^(pengvin-title)$" }},
    workspace = "{WORKSPACE} silent", no_initial_focus = true, no_focus = true,
    render_unfocused = true, suppress_event = "activate activatefocus fullscreen maximize" }})
end
PHOENIX_TEST_GAME:set_enabled(%s)
"""


def _switch(on):
    done = subprocess.run(["hyprctl", "eval", RULE % str(on).lower()], capture_output=True, text=True)
    if done.returncode or done.stdout.strip() != "ok":
        raise RuntimeError(f"Hyprland refused the test window rule: {done.stdout}{done.stderr}")


@contextlib.contextmanager
def own_workspace():
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") or not shutil.which("hyprctl"):
        print("Not on Hyprland: the test window opens where the desktop puts it")
        yield
        return
    _switch(True)
    print("Test window goes to workspace", WORKSPACE, flush=True)
    try:
        yield
    finally:
        _switch(False)
