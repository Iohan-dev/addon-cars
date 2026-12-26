"""Makes finished test runs small. Usage: tidy.py [--go] [--keep RUN,RUN...]   (without --go: only counts)
Per run folder in build/: copied car files and raw pictures go (their hashes stay in files.sha256), chosen pictures become JPEG
(hash of the PNG kept), the scratch saves of a picture run go. Logs, results, save tests and test drives stay as they are.
--keep names lab runs whose pictures stay PNG. A PNG goes only after its JPEG opens, has the same size and looks the same."""
import hashlib, os, shutil, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

BUILD = Path(__file__).resolve().parents[2]/"build"
SAVES = ("stage6-",)  # only runs that take pictures; every other kind may be a save test


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def convert(p):
    """Hash line of the PNG that was replaced, or the reason why it was kept."""
    q = p.with_suffix(".jpg")
    if q.exists():
        return None, f"{q} exists already"
    old = Image.open(p).convert("RGB"); part = q.with_suffix(".part")
    old.save(part, "JPEG", quality=90)
    with Image.open(part) as new:
        new.load()
        if new.size != old.size or np.abs(np.asarray(new, np.int16)-np.asarray(old, np.int16)).mean() > 6:
            part.unlink(); return None, f"{p}: the copy differs"
    line = f"{sha(p)}  {p.relative_to(p.parents[1])}\n"; stamp = p.stat()
    os.utime(part, ns=(stamp.st_atime_ns, stamp.st_mtime_ns)); part.rename(q); p.unlink()
    return line, None


def plain(d): return d.is_dir() and not d.is_symlink()


def main(args):
    go = "--go" in args; names = args[args.index("--keep")+1].split(",") if "--keep" in args else []
    keep = {(BUILD/"lab/runs"/n).resolve(strict=True) for n in names}
    if subprocess.run(["pgrep", "-f", "pengvin (run|title) "], stdout=subprocess.DEVNULL).returncode == 0:
        sys.exit("A game is running")
    runs = [d for k in ("stage*-*", "play-*", "save-*") for d in sorted(BUILD.glob(k)) if plain(d) and (d/"dry-run.txt").is_file() and time.time()-d.stat().st_mtime > 600]
    total = dict.fromkeys(("bulky", "saves", "pictures"), 0); pictures = {}
    for d in runs:
        bulky = [b for b in (*d.glob("mods/*/provider"), *d.glob("logs/*.shots")) if plain(b)] if d not in keep else []
        saves = d/"saves-after"
        files = [p for b in bulky for p in sorted(b.rglob("*")) if p.is_file() and not p.is_symlink()]
        total["bulky"] += sum(p.stat().st_size for p in files)
        if go and files:
            with open(d/"files.sha256", "a") as f: f.writelines(f"{sha(p)}  {p.relative_to(d)}\n" for p in files)
        if go:
            for b in bulky: shutil.rmtree(b)
        if d.name.startswith(SAVES) and plain(saves):
            total["saves"] += sum(p.stat().st_size for p in saves.rglob("*") if p.is_file())
            if go: shutil.rmtree(saves)
        if d not in keep and plain(d/"views"):
            pictures[d] = [p for p in sorted((d/"views").glob("*.png")) if not p.is_symlink()]
    total["pictures"] = sum(p.stat().st_size for v in pictures.values() for p in v)
    print(f"{len(runs)} runs, {sum(map(len, pictures.values()))} PNG;", ", ".join(f"{k} {v/1e9:.2f} GB" for k, v in total.items()))
    if not go: return
    with ProcessPoolExecutor(8) as pool:
        jobs = {d: pool.map(convert, v, chunksize=8) for d, v in pictures.items() if v}; bad = 0
        for d, found in jobs.items():
            found = list(found)
            with open(d/"files.sha256", "a") as f: f.writelines(a for a, _ in found if a)
            for _, why in found:
                if why: bad += 1; print("kept:", why)
    print("JPEG now:", f"{sum(p.stat().st_size for d in pictures for p in (d/'views').glob('*.jpg'))/1e9:.2f} GB;", bad, "kept as PNG")


if __name__ == "__main__":  # the converting processes load this file too
    main(sys.argv[1:])
