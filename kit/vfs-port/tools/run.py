"""Run one vfs-port stage in an isolated PengVIn profile. Default: dry run only.

Mirrors phoenix77gt/tools/registration.py: own mods folder, scratch copy of the saves,
muted 1280x720 window, fixed scene. Refuses to launch unless the dry run shows every path
inside the run folder.
"""
import argparse
import contextlib
import ctypes
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

import background
from build import BUILD, ROOT, build

HOME = Path.home()
INSTALL = HOME/".local/share/PengVIn"
# PENGVIN_BIN (with PENGVIN_SOURCE for the SDK, see build.py): run another build, e.g. an update under test.
BIN = Path(os.environ.get("PENGVIN_BIN") or INSTALL/"current/pengvin")
# PENGVIN_DEPS: that build's own copy of the graphics files, so its setup cannot change the installed ones.
DEPS = os.environ.get("PENGVIN_DEPS")
CONFIG = HOME/".config/PengVIn/config.toml"
RESEARCH = ROOT.parent/"vehicle-research" if (ROOT.parent/"vehicle-research").is_dir() else ROOT.parent.parent  # or the one this kit lies in
AUDIT = ROOT.parent/"phoenix77gt/build/phoenix-audit"
DRIVE = ROOT.parent/"phoenix77gt/build/phoenix-drive"
STARTUP = Path(os.environ.get("PHOENIX_STARTUP") or BUILD/"startup-phoenix77gt")
REAL_SAVES = INSTALL/"saves"   # the person's own: only ever read
CLEAN_SAVES = BUILD/"saves-clean"   # saves given for tests; other stages can fall back to the person's own
SAVE_SUFFIXES = (".lock", ".log")


def file_sha256(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fingerprint(folder, files=None):
    """One hash over names, sizes and contents of a folder's files."""
    total = hashlib.sha256()
    for p in sorted(folder.rglob("*") if files is None else files) if folder.is_dir() else []:
        if p.is_file():
            total.update(f"{p.relative_to(folder)}\0{file_sha256(p)}\n".encode())
    return total.hexdigest()


def copy_saves(source, scratch, real=REAL_SAVES):
    """A writable copy of SOURCE in SCRATCH, never in or around the person's own saves, and with no link that leads there."""
    source, scratch, real = Path(source).resolve(), Path(scratch).resolve(), Path(real).resolve()
    if scratch == real or scratch in real.parents or real in scratch.parents or scratch.exists():
        raise RuntimeError(f"Refusing to use {scratch} as scratch saves")
    if any(p.is_symlink() for p in source.rglob("*")):
        raise RuntimeError(f"Links in {source}")
    shutil.copytree(source, scratch, ignore=shutil.ignore_patterns(*(f"*{suffix}" for suffix in SAVE_SUFFIXES)))
    for p in (scratch, *scratch.rglob("*")):  # the source may be write-protected
        p.chmod(p.stat().st_mode | (0o700 if p.is_dir() else 0o600))


def play_path(path, real):
    path, real = Path(path), Path(real).resolve()
    resolved = path.resolve()
    if path.is_symlink() or resolved == real or resolved in real.parents or real in resolved.parents:
        raise RuntimeError(f"Refusing to use {path} for play saves")
    return resolved


def play_folder(path, real, missing=False):
    path = play_path(path, real)
    if not path.is_dir() and (not missing or path.exists()):
        raise RuntimeError(f"Expected a save folder at {path}")
    if any(p.is_symlink() for p in path.rglob("*")):
        raise RuntimeError(f"Links in {path}")
    return path


@contextlib.contextmanager
def play_lock(build, real):
    path = play_path(build/".play.lock", real)
    path.parent.mkdir(exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_RDONLY | os.O_NOFOLLOW, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError(f"A play run is already in progress. Wait for it to finish ({path}).") from None
        yield fd
    finally:
        os.close(fd)


def save_files(folder):
    return [p for p in folder.rglob("*") if p.is_file()
            and not any(part.endswith(SAVE_SUFFIXES) for part in p.relative_to(folder).parts)]


def sync_paths(*paths):
    for path in paths:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def exchange_folders(first, second):
    # Linux renameat2(RENAME_EXCHANGE) swaps two nonempty folders in one operation.
    exchange = ctypes.CDLL(None, use_errno=True).renameat2
    if exchange(-100, os.fsencode(first), -100, os.fsencode(second), 2):  # AT_FDCWD, RENAME_EXCHANGE
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(first), None, str(second))


def play_swap_paths(progress, real):
    progress = play_folder(progress, real, missing=True)
    backup = play_folder(progress.with_name(progress.name + ".before"), real, missing=True)
    pending = play_folder(progress.with_name("." + progress.name + ".pending"), real, missing=True)
    return progress, backup, pending


def folder_id(path):
    stat = path.stat()
    return f"{stat.st_dev}-{stat.st_ino}"


def finish_play_swap(progress, real):
    progress, backup, pending = play_swap_paths(progress, real)
    if not pending.exists():
        return
    entries = list(pending.iterdir())
    if entries:
        if len(entries) != 1 or not entries[0].is_dir():
            raise RuntimeError(f"Unexpected save files in {pending}")
        staged = play_path(entries[0], real)
        # The staged name records the old active folder's identity. A match means the swap
        # happened and the previous progress is here. A partial copy or older backup is discarded.
        if staged.name == folder_id(staged):
            if backup.exists():
                exchange_folders(staged, backup)
            else:
                staged.rename(backup)
            sync_paths(pending, progress.parent)
    shutil.rmtree(pending)
    sync_paths(progress.parent)


def replace_play_saves(source, progress, real):
    source = play_path(source, real)
    progress, _, pending = play_swap_paths(progress, real)
    play_folder(source, real)
    pending.mkdir()
    staged = play_path(pending/(folder_id(progress) if progress.exists() else "first"), real)
    copy_saves(source, staged, real)
    if fingerprint(staged) != fingerprint(source, save_files(source)):
        raise RuntimeError(f"Could not verify the play save copy in {staged}")
    sync_paths(*sorted(staged.rglob("*"), key=lambda p: -len(p.parts)), staged, pending, progress.parent)
    if progress.exists():
        exchange_folders(staged, progress)
    else:
        staged.rename(progress)
    sync_paths(pending, progress.parent)
    finish_play_swap(progress, real)


def play_progress(stage, saves, build):
    return build/"saves-play" if stage == "play" and saves is None else None


def save_source(stage, saves, build, clean, real, fresh=False, launch=False):
    progress = play_progress(stage, saves, build)
    if fresh and progress is None:
        raise RuntimeError("--fresh requires play without --saves")
    if stage != "play":
        return Path(saves).resolve() if saves else clean if clean.is_dir() else real
    if progress is None:
        return play_folder(Path(saves).resolve(), real)
    progress = play_path(progress, real)
    if launch:
        finish_play_swap(progress, real)
    elif progress.exists():
        play_folder(progress, real)
    if progress.exists() and not fresh:
        return progress
    garage = play_folder(build/"saves-garage", real, missing=True)
    seed = garage if garage.is_dir() else play_folder(clean, real, missing=True)
    if not seed.is_dir():
        raise RuntimeError(f"No test saves found in {garage} or {clean}")
    if launch and not progress.exists():
        replace_play_saves(seed, progress, real)
        print(f"Initialized {progress} from {seed}")
        return progress
    return seed


def keep_play_saves(scratch, progress, count, real):
    scratch = play_folder(scratch, real, missing=True)
    remaining = len(save_files(scratch))
    if not remaining or remaining < count:
        print(f"Keeping previous saves in {progress}: the run left {remaining} save files and started with {count}.")
        return False
    replace_play_saves(scratch, progress, real)
    print(f"Saved progress in {progress}; previous saves are in {progress}.before")
    return True


def keep_run_saves(stage, scratch, archive, progress, count, real):
    if stage == "play":
        archive = play_path(archive, real)
        if progress is not None:
            keep_play_saves(scratch, progress, count, real)
            if not scratch.is_dir():
                return
        else:
            scratch = play_folder(scratch, real)
    shutil.copytree(scratch, archive, ignore=shutil.ignore_patterns("*.lock"))
    print("Saves kept in", archive)


def startup_index():
    if not (STARTUP/"resources.tsv").is_file():
        raise RuntimeError("Build the startup set first: forge-linux/compile.py startup " + str(STARTUP))
    return json.loads((STARTUP/"index.json").read_text())


def stage_addon(package, game, index):
    """Stage the startup set and the stock archive path next to the registrar."""
    # The changeset points the game's HANDLING_FILE at this catalog, so check it like
    # Vehicle Forge's reference host does before serving it.
    catalog = STARTUP/"sdk_addons"/"vehiclehandling.zmt"
    if index.get("handlingDigest") and file_sha256(catalog) != index["handlingDigest"]:
        raise RuntimeError("vehiclehandling.zmt does not match index.json handlingDigest")
    print("handling overrides:", index.get("handling"))
    shutil.copytree(STARTUP, package/"provider", ignore=shutil.ignore_patterns("index.json"))
    rt = [l.split("\t")[0] for l in (STARTUP/"resources.tsv").read_text().splitlines() if ".zbft\t" in l]
    if len(rt) not in ((3,) if "phoenix77gt" in index["models"] else (0, 3)):
        raise RuntimeError("Add the ray-tracing structures first: phoenix77gt/tools/raytrace.py")
    if os.environ.get("PHOENIX_RT") == "off":  # A/B switch: no ray-tracing structures
        tsv = package/"provider"/"resources.tsv"
        tsv.write_text("".join(l + "\n" for l in tsv.read_text().splitlines() if ".zbft\t" not in l))
        for name in rt:
            (package/"provider"/"sdk_addons"/name).unlink()
        print("Ray-tracing structures off for this run")
    else:
        print("ray-tracing structures:", ", ".join(rt))
    if os.environ.get("PHOENIX_TEXTURES") == "off":  # A/B switch: the title is not asked for the add-ons' textures
        (package/"provider"/"textures.tsv").unlink(missing_ok=True)
        print("Texture requests off for this run")
    else:
        subprocess.run(["python3", "-B", str(RESEARCH/"tools/texturelist.py"), str(package/"provider")], check=True)
    if os.environ.get("PHOENIX_DIALS") == "off":  # A/B switch: dead instruments, as before E047
        print("Live dials off for this run")
    else:
        subprocess.run([sys.executable, "-B", "-W", "ignore", str(RESEARCH/"tools/dialscreens.py"), str(package/"provider")], check=True)
    if os.environ.get("PHOENIX_LABELS") == "off":  # A/B switch: no vehicles.lang -> label service off
        (package/"provider"/"vehicles.lang").unlink()
        print("Label service off for this run")
    (package/"addon.cfg").write_text(
        f"packs={game/'packs.rpf'}\noverride_sha256={file_sha256(STARTUP/'startup.deflate')}\n"
        f"body_sha256={index['body']}\n" +
        # The Vitello's rear lid flaps once a crash broke its latch (stage3/lids.rs).
        ("" if os.environ.get("PHOENIX_LIDS") == "free" else  # A/B switch: lids as the game moves them
         "".join(f"relatch={m}\n" for m, donor in index.get("donors", {}).items() if donor == "vitello")) +
        # A stock car's sounds for an add-on (stage3/sound.rs).
        ("" if os.environ.get("PHOENIX_SOUNDS") == "off" else "".join(f"sound={m}={car}\n" for m, car in index.get("sounds", {}).items())) +
        left_out())


def left_out():
    """Files an experiment does not register or not name in the changeset (vehicle-research/tools/leaveout.py)."""
    path = STARTUP/"leaveout.json"
    rows = json.loads(path.read_text()) if path.is_file() else {}
    return "".join(f"{k}={name}\n" for k in ("unregistered", "undeclared") for name in rows.get(k, []))


SCENE = ("go airport -2860.3 -273.3 5.0 0\nclock 12:00\nweather am_sunny\n"
         "wait 20\nshot stage\nwait 3\n")
# Stage 4: the drive mod waits DRIVE_DELAY s, then runs the GT item and the stock control,
# each holding the moving car DRIVE_HOLD s so a 5 s shot lands inside it.
DRIVE_DELAY, DRIVE_HOLD = 25, 20
DRIVE_SCENE = ("go airport -2860.3 -273.3 5.0 0\nclock 12:00\nweather am_sunny\n"
               "wait 15\nshot start\n" + "".join(f"wait 5\nshot drive{i:02d}\n" for i in range(1, 41)) + "wait 5\n")


def build_drive():
    """Stage 4: build phoenix-audit and phoenix-drive with their own tests."""
    import sys
    tools = str(ROOT.parent/"phoenix77gt/tools")
    subprocess.run([sys.executable, "-B", "-c", "import probe; probe.build()"], cwd=tools, check=True)


# Stage 5 name check: GT only, a shot every second around the moment the player is seated,
# to catch the title's vehicle-name popup (it shows "IMPONTE / '77 PHOENIX" for the stock car).
NAME_SCENE = ("go airport -2860.3 -273.3 5.0 0\nclock 12:00\nweather am_sunny\n"
              + "".join(f"shot name{i:02d}\nwait 1\n" for i in range(1, 61)))

# Stage 6 look: GT or extra then stock, each seated and parked with its lamps on. The drive mod shows
# its review cameras (phoenix77gt/drive/views.rs: outside, cabin, lamps, doors) for LOOK_S s each and
# logs the seated player's offset and bones in the car frame, then drives a little. pick_views keeps
# one picture per camera in the run's views folder.
REPEAT = int(os.environ.get("PHOENIX_REPEAT", "1"))  # the whole row of extra cars again, to test loading and unloading
LOOK_S = int(os.environ.get("PHOENIX_LOOK_S", "3"))
# PHOENIX_PLACE=x,y,z: elsewhere than at the airport, for the look stages (the test mod reads it too).
PLACE = " ".join(str(float(v)) for v in os.environ.get("PHOENIX_PLACE", "-2860.3,-273.3,5.0").split(","))
LOOK_SCENE = (f"go place {PLACE} 0\n" "clock {clock}\nweather {weather}\n"
              + "{shots}")
VIEW_COUNT = 21  # views.rs DEFAULT
LOOK = {"stage6-look": ("12:00", "am_sunny"), "stage6-night": ("22:00", "am_sunny")}
EXTRA_LOOK = {f"{stage}-extra": scene for stage, scene in LOOK.items()}
LOOK.update(EXTRA_LOOK)
DRIVE_VARS = ("PHOENIX_DRIVE_AUTO_DIR", "PHOENIX_DRIVE_AUTO_SEQUENCE",
              "PHOENIX_DRIVE_AUTO_START_DELAY_S", "PHOENIX_DRIVE_AUTO_HOLD_S",
              "PHOENIX_DRIVE_AUTO_LOOK_S", "PHOENIX_DRIVE_EXTRA", "PHOENIX_DRIVE_VIEWS")

# Stage 5: extra mods that run next to the stage 3 registrar (or alone for save-load).
EXTRA = {"stage5-labels": "stage5-labels", "save-make": "stage5-save", "save-load": "stage5-save"}
SAVE_SCENE = ("go airport -2860.3 -273.3 5.0 0\nclock 12:00\nweather am_sunny\n"
              "wait 10\nshot start\n" + "".join(f"wait 10\nshot save{i:02d}\n" for i in range(1, 16)) + "wait 5\n")


def set_drive_extra(env, stage, models):
    """The startup set's other models: a button each in a manual run, one after another in the extra test."""
    others = [m for m in models if m != "phoenix77gt"]
    # PHOENIX_ONLY=a,b: only these, in this order; the others stay installed. A stock car's name works too.
    if only := os.environ.get("PHOENIX_ONLY"):
        others = only.split(",")
    # PHOENIX_COMPARE=vitello: also spawn these stock cars, after the add-ons, to compare the pictures.
    if stage != "play":
        others += [m for m in os.environ.get("PHOENIX_COMPARE", "").split(",") if m]
    if len(others) > 4:
        raise RuntimeError(f"{stage} supports fewer extra add-ons, found " + ", ".join(others))
    if not others:
        if stage != "play":
            raise RuntimeError(f"{stage} requires an extra add-on in the startup set")
        return
    sys.path.insert(0, str(ROOT.parent/"phoenix77gt/tools"))
    from identity import key
    env["PHOENIX_DRIVE_EXTRA"] = ",".join(f"{key(m):#018x}" for m in others)
    names = dict(line.split("\t", 1) for line in (STARTUP/"vehicles.lang").read_text().splitlines() if "\t" in line) if (STARTUP/"vehicles.lang").is_file() else {}
    env["PHOENIX_DRIVE_NAMES"] = ",".join(f"{names.get(f'vsdk_make_{m}', '')} {names.get(f'vsdk_name_{m}', m)}".strip().replace(",", " ") for m in others)
    print("extra add-ons:", ", ".join(f"extra{i or ''}={m}" for i, m in zip((0, 2, 3, 4), others)))


def pick_views(tsv, logs, out):
    """Copy each review camera's picture: the last shot taken while it was on screen, all for the blink and roll views."""
    shots = sorted((p.stat().st_mtime * 1000, p) for p in logs.glob("*.shots/look*.png"))
    out.mkdir()
    rounds = {}
    for line in tsv.read_text().splitlines():
        item, view, start, end = line.split("\t")
        rounds[item, view] = n = rounds.get((item, view), 0) + 1
        if n > 1:  # PHOENIX_REPEAT: extra, then extra-r2 and so on
            item += f"-r{n}"
        # A second for the cut and the lamps to settle; a file is written shortly after its frame.
        inside = [p for at, p in shots if int(start) + 1000 <= at <= int(end) + 50]
        if not inside:
            print(f"No picture of {item} {view}")
        for i, p in enumerate(inside if view.startswith(("blink", "roll", "spin", "gas", "crash", "wear", "bump", "chase", "first", "health", "hood", "nose", "out", "in", "try", "ride", "stop")) else inside[-1:]):
            shutil.copyfile(p, out/(f"{item}-{view}{i or ''}.png"))
    print("Views in", out)


def shrink(work):
    """Drop the bulky parts of a finished run: the staged car files and the raw pictures already copied to views/.
    Their hashes stay in files.sha256. PHOENIX_KEEP=1 keeps everything."""
    if os.environ.get("PHOENIX_KEEP") or not (work/"views").is_dir():
        return
    bulky = [*work.glob("mods/*/provider"), *work.glob("logs/*.shots")]
    files = [p for d in bulky for p in sorted(d.rglob("*")) if p.is_file()]
    (work/"files.sha256").write_text("".join(f"{file_sha256(p)}  {p.relative_to(work)}\n" for p in files))
    for d in bulky:
        shutil.rmtree(d)
    print(f"Removed {len(files)} staged files and raw pictures; hashes in files.sha256")


def run(stage, launch, saves=None, addon_on_load=False, views=None, stock=True, fresh=False):
    if fresh and play_progress(stage, saves, BUILD) is None:
        raise RuntimeError("--fresh requires play without --saves")
    with play_lock(BUILD, REAL_SAVES) if stage == "play" else contextlib.nullcontext() as lock:
        return run_stage(stage, launch, saves, addon_on_load, views, stock, fresh, lock)


def run_stage(stage, launch, saves, addon_on_load, views, stock, fresh, lock):
    # play: the user drives. Their own PengVIn settings, the add-on and the drive mod's manual
    # "Check and spawn Phoenix GT" button, no scene; saves are a scratch copy as in every run.
    play = stage == "play"
    drive = stage in ("stage4", "stage5-name", "play", *LOOK)
    addon = stage in ("stage3", "stage4", "stage5-name", "stage5-labels", "save-make", "play", *LOOK) or (stage == "save-load" and addon_on_load)
    if stage == "save-load" and saves is None:
        raise RuntimeError("save-load needs --saves <saves-after folder of a save-make run>")
    env = dict(os.environ)
    if addon and (STARTUP/"own-items.tsv").is_file() and env.get("PHOENIX_ITEMS") != "off":  # names and prices of the add-ons' own workshop parts (addparts.py, parts.rs)
        env["PHOENIX_ITEMS_FILE"] = str((STARTUP/"own-items.tsv").resolve())
    if addon and "PHOENIX_ITEM_AS" not in env and (shop := startup_index().get("shop")):
        # Shop items of our cars (shopitem.py). A save drops a car whose item nobody answers for, so every run with the set answers.
        env["PHOENIX_ITEM_AS"] = ",".join(f"{r['item']}={r['donor']}" for r in shop.values())
    for var in DRIVE_VARS:
        env.pop(var, None)
    index = startup_index() if addon else None
    if play or stage in EXTRA_LOOK:
        set_drive_extra(env, stage, index["models"])
    extra = build(EXTRA[stage]) if stage in EXTRA else None
    package = build("stage3") if addon else extra if extra else build(stage)
    if extra == package:
        extra = None
    if drive or addon and not AUDIT.is_dir():
        build_drive()
    mod_id = package.name
    game = Path(tomllib.loads(CONFIG.read_text())["game"])
    progress = play_progress(stage, saves, BUILD)
    saves = save_source(stage, saves, BUILD, CLEAN_SAVES, REAL_SAVES, fresh, launch)
    if not game.is_dir() or not saves.is_dir() or any(p.is_symlink() for p in saves.rglob("*")):
        raise RuntimeError("Check the game directory and save source first")
    work = Path(tempfile.mkdtemp(prefix=f"{stage}-", dir=BUILD))
    print("Run folder", work, flush=True)
    mods = work/"mods"
    shutil.copytree(package, mods/mod_id)
    meta = mods/".pengvin"
    (meta/"data"/mod_id).mkdir(parents=True)
    enabled = [mod_id]
    if addon:
        stage_addon(mods/mod_id, game, index)
        shutil.copytree(AUDIT, mods/AUDIT.name)
        (meta/"data"/AUDIT.name).mkdir()
        enabled.append(AUDIT.name)
        env["PHOENIX_SCAN_DIR"] = str(meta/"data"/AUDIT.name)
        env.pop("PHOENIX_STOCK_TEST_DIR", None)
    for var in ("PHOENIX_SAVE_DIR", "PHOENIX_SAVE_MODE"):
        env.pop(var, None)
    if extra:
        shutil.copytree(extra, mods/extra.name)
        (meta/"data"/extra.name).mkdir()
        enabled.append(extra.name)
    if stage in ("save-make", "save-load"):
        save_id = (extra or package).name
        env["PHOENIX_SAVE_DIR"] = str(meta/"data"/save_id)
        env["PHOENIX_SAVE_MODE"] = stage.split("-")[1]
        if not addon:
            shutil.copytree(AUDIT, mods/AUDIT.name)
            (meta/"data"/AUDIT.name).mkdir()
            enabled.append(AUDIT.name)
            env["PHOENIX_SCAN_DIR"] = str(meta/"data"/AUDIT.name)
    if drive:
        shutil.copytree(DRIVE, mods/DRIVE.name)
        (meta/"data"/DRIVE.name).mkdir()
        enabled.append(DRIVE.name)
    if drive and not play:
        env["PHOENIX_DRIVE_AUTO_DIR"] = str(meta/"data"/DRIVE.name)
        first = "extra" if stage in EXTRA_LOOK else "gt"
        env["PHOENIX_DRIVE_AUTO_SEQUENCE"] = "gt" if stage == "stage5-name" else f"{first},stock" if stock else ",".join([first]*REPEAT)
        env["PHOENIX_DRIVE_AUTO_START_DELAY_S"] = str(DRIVE_DELAY if stage in ("stage4", *LOOK) else 20)
        env["PHOENIX_DRIVE_AUTO_HOLD_S"] = str(DRIVE_HOLD if stage == "stage4" else 5 if stage in LOOK else 10)
        if stage in LOOK:
            env["PHOENIX_DRIVE_AUTO_LOOK_S"] = str(LOOK_S)
            if views:
                env["PHOENIX_DRIVE_VIEWS"] = views
    (meta/"state.toml").write_text("[enabled]\n" + "".join(f"{json.dumps(m)} = true\n" for m in enabled))
    scene = work/"scene.txt"
    # A picture a second (1.07 s with its writing): boarding, the views, the short drive and the way back.
    items = env.get("PHOENIX_DRIVE_EXTRA", "").count(",") + 1 + stock
    items *= REPEAT
    seconds = items*(LOOK_S*(len(views.split(",")) if views else VIEW_COUNT) + 16) + 6
    shots = "".join(f"shot look{i:02d}\nwait 1\n" for i in range(1, int(seconds/1.07) + 1))
    # save-load must not teleport: the restored position and vehicle are the evidence.
    load_scene = SAVE_SCENE.split("\n", 3)[3]
    scene.write_text(LOOK_SCENE.format(clock=os.environ.get("PHOENIX_CLOCK", LOOK[stage][0]), weather=LOOK[stage][1], shots=shots) if stage in LOOK
                     else DRIVE_SCENE if stage == "stage4" else NAME_SCENE if stage == "stage5-name" else SAVE_SCENE if stage == "save-make"
                     else load_scene if stage == "save-load"
                     else SCENE.replace("wait 20", "wait 30") if stage == "stage5-labels" else SCENE)
    with tempfile.TemporaryDirectory(prefix="vfs-port-save-", dir=work if play else None) as private:
        scratch = Path(private)/"saves"
        if play:
            scratch = play_path(scratch, REAL_SAVES)
        config = Path(private)/"test.toml"
        # PHOENIX_SOUND=1: the title's own sound goes to a file, taken before the muted output, so nothing is heard.
        wav = work/"sound.wav"
        sound = f"[dev]\naudio_capture = {json.dumps(str(wav))}\n" if os.environ.get("PHOENIX_SOUND") and not play else ""
        # PHOENIX_KEYS=150:Enter,153:Down: buttons PengVIn itself presses at these seconds after launch, for menus that ignore script calls.
        keys = f"[dev.keys]\nalways = {json.dumps(os.environ['PHOENIX_KEYS'])}\n" if os.environ.get("PHOENIX_KEYS") and not play else ""
        config.write_text(f"""game = {json.dumps(str(game))}
[paths]
saves = {json.dumps(str(scratch))}
logs = {json.dumps(str(work/'logs'))}
{f"deps = {json.dumps(DEPS)}" if DEPS else ""}
[title]
mods = {json.dumps(str(mods))}
[display]
output = "1280x720"
fullscreen = false
vsync = false
[discord]
status = false
[audio]
mute = true
{sound}{keys}[input]
background_gamepad = false
""")
        cmd = [str(BIN), "run", "--config", str(config), "--profile", "default",
               "--scene", str(scene), "--precompile", "off"]
        if play:
            # The user's own config for everything else, with this run's saves, logs and mods.
            cmd = [str(BIN), "run", "--config", str(CONFIG), "--profile", "default",
                   "--set", f"paths.saves={json.dumps(str(scratch))}",
                   "--set", f"paths.logs={json.dumps(str(work/'logs'))}",
                   "--set", f"title.mods={json.dumps(str(mods))}"]
            if DEPS:
                cmd += ["--set", f"paths.deps={json.dumps(DEPS)}"]
        dry = subprocess.run(cmd+["--dry-run"], stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True)
        (work/"dry-run.txt").write_text(dry.stdout)
        if dry.returncode or any(str(p) not in dry.stdout for p in (mods, scratch, work/"logs")):
            raise RuntimeError("Isolation check failed. Inspect dry-run.txt")
        print("Isolated profile verified", flush=True)
        if not launch:
            if play:
                print("Saves would come from", saves)
            if stage in EXTRA_LOOK:
                for var in DRIVE_VARS:
                    print(f"{var}={env.get(var)}")
            return work
        own = fingerprint(REAL_SAVES)   # read only, to show at the end that nothing touched them
        if play:
            saves = play_folder(saves, REAL_SAVES)
        copy_saves(saves, scratch)
        print("Saves from", saves, flush=True)
        count = len(save_files(scratch)) if progress is not None else 0
        before = file_sha256(game/"packs.rpf") if addon else None
        with (work/"launch.log").open("w") as log:
            # Tests stay off the user's workspace; "play" is the user's own window.
            with contextlib.nullcontext() if play else background.own_workspace():
                result = subprocess.run(cmd+["--json"], stdout=log, stderr=subprocess.STDOUT, env=env,
                                        pass_fds=() if lock is None else (lock,))
        print("Scene exit", result.returncode)
        if wav.is_file():
            # The file is written every 0.1 s until the end, so its last change minus its length is when it began (unix ms).
            stat = wav.stat()
            (work/"sound-start.txt").write_text(f"{stat.st_mtime*1000-(stat.st_size-44)/192:.0f}\n")
        # Keep this run's scratch saves; a later run can start from them with --saves.
        keep_run_saves(stage, scratch, work/"saves-after", progress, count, REAL_SAVES)
        print("own saves", "UNCHANGED" if fingerprint(REAL_SAVES) == own else "CHANGED")
        if before:
            after = file_sha256(game/"packs.rpf")
            print("packs.rpf sha256 before", before, "after", after,
                  "UNCHANGED" if before == after else "CHANGED")
    tsv = meta/"data"/DRIVE.name/"views.tsv"
    if tsv.is_file():
        pick_views(tsv, work/"logs", work/"views")
    reports = [mod_id] + ([DRIVE.name] if drive else []) + ([extra.name] if extra else [])
    for report in sorted(r for m in reports for r in (meta/"data"/m).glob("*.txt")):
        print(f"== {report.name}\n{report.read_text()}")
    for log in sorted((meta/"logs").glob("*.log")):
        text = log.read_text(errors="replace")
        for line in [x for x in text.splitlines() if "NOT ACTIVE" in x][:1]:
            print(f"error: the add-ons weren't active in this run, its result says nothing: {line}")
        print(f"== {log.name}\n{text[-4000:]}")
    if not play:
        shrink(work)
    return work


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("stage", nargs="?", default="stage1")
    cli.add_argument("--run", action="store_true", help="Start the muted, windowed test after the dry run")
    cli.add_argument("--saves", help="Start from this save folder. In play, keep the result only in the run folder")
    cli.add_argument("--fresh", action="store_true", help="play only: start from the test saves and back up previous progress")
    cli.add_argument("--addon", action="store_true", help="save-load only: keep the stage 3 add-on enabled")
    cli.add_argument("--views", help="look stages: only these review cameras, e.g. eye,dash,beside,seat,wheelfr")
    cli.add_argument("--no-stock", action="store_true", help="look stages: skip the stock Phoenix comparison")
    args = cli.parse_args()
    run(args.stage, args.run, args.saves, args.addon, args.views, not args.no_stock, args.fresh)
