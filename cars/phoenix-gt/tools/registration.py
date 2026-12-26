"""One isolated PengVIn scene. The default invocation performs a dry run only."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib
from collections import Counter

from probe import TARGET, DRIVE, BUILD, SOURCE, catalog, read

HOME=Path.home()
INSTALL=SOURCE.parents[1]
BIN=SOURCE.parent/"pengvin"
CONFIG=HOME/".config/PengVIn/config.toml"


def launch(run,control):
    game=Path(tomllib.loads(CONFIG.read_text())["game"])
    saves=INSTALL/"saves"
    if not game.is_dir() or not saves.is_dir() or any(p.is_symlink() for p in saves.rglob("*")):
        raise RuntimeError("Check the game directory and save source first")
    work=Path(tempfile.mkdtemp(prefix="control-" if control else "baseline-",dir=BUILD))
    print("Run folder",work,flush=True)
    mods=work/"mods"
    shutil.copytree(TARGET,mods/TARGET.name)
    meta=mods/".pengvin"
    data=meta/"data"/TARGET.name
    data.mkdir(parents=True)
    env=dict(os.environ,PHOENIX_SCAN_DIR=str(data))
    env.pop("PHOENIX_STOCK_TEST_DIR",None)
    state='[enabled]\nphoenix-audit = true\n'
    scene=work/"check.txt"
    if control:
        shutil.copytree(DRIVE,mods/DRIVE.name)
        state+='phoenix-drive = true\n'
        env["PHOENIX_STOCK_TEST_DIR"]=str(meta/"data"/DRIVE.name)
        scene.write_text("go busybeach 2201.70 1547.74 2.58 0\nclock 12:00\nweather am_sunny\nwait 9\nshot control\nwait 6\n")
    else:
        scene.write_text("wait 12\n")
    (meta/"state.toml").write_text(state)
    with tempfile.TemporaryDirectory(prefix="phoenix-save-") as private:
        scratch=Path(private)/"saves"
        config=Path(private)/"test.toml"
        config.write_text(f"""game = {json.dumps(str(game))}
[paths]
saves = {json.dumps(str(scratch))}
logs = {json.dumps(str(work/'logs'))}
[title]
mods = {json.dumps(str(mods))}
[display]
output = "1280x720"
fullscreen = false
[discord]
status = false
[audio]
mute = true
[input]
background_gamepad = false
""")
        cmd=[str(BIN),"run","--config",str(config),"--profile","default",
             "--scene",str(scene),"--precompile","off"]
        dry=subprocess.run(cmd+["--dry-run"],stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT,text=True)
        (work/"dry-run.txt").write_text(dry.stdout)
        if dry.returncode or any(str(path) not in dry.stdout for path in (mods,scratch,work/"logs")):
            raise RuntimeError("Isolation check failed. Inspect dry-run.txt")
        print("Isolated profile verified",flush=True)
        if not run:
            return
        shutil.copytree(saves,scratch,ignore=shutil.ignore_patterns("*.lock","*.log"))
        with (work/"launch.log").open("w") as log:
            result=subprocess.run(cmd+["--json"],stdout=log,stderr=subprocess.STDOUT,
                                  env=env)
        print("Scene exit",result.returncode)
    reports=sorted(data.glob("phoenix-*.csv"))
    if not reports:
        raise RuntimeError("No registration report. Inspect scene logs.")
    models=catalog()
    for path in reports:
        results=read(path,models)
        print(path.name,Counter(results.values()),{k:results[k] for k in ("phoenix","blista2","phoenix77gt")})
    if result.returncode:
        raise SystemExit(f"Scene unfinished (exit {result.returncode}). Check the reports separately.")
    if control:
        log=(meta/"logs/phoenix-drive.log").read_text()
        print(log)
        if "spawn_event=ok pending_key=0x7d409a35dad5745b" not in log:
            raise SystemExit("No stock spawn acknowledgement")


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--run",action="store_true",help="Start the muted, windowed test after the dry run")
    cli.add_argument("--control",action="store_true",help="Check GT absence, then separately spawn the stock Phoenix")
    args=cli.parse_args()
    launch(args.run,args.control)
