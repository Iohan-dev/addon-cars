"""Stops private or protected material from being committed.
check_public.py            the staged files (used as the pre-commit hook)
check_public.py --all      every file git knows here
check_public.py --history  every file of every commit, plus authors and messages
Pictures must be listed in checks/pictures.txt with their SHA-256: only pictures of our own models, none from the game.
Models (.glb) and Vehicle Forge projects (.vadd, a zip) are opened and read too."""
import hashlib
import io
import json
import re
import struct
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = {".md", ".py", ".sh", ".toml", ".rs", ".java", ".json", ".csv", ".tsv", ".lock", ".txt", ".patch", ".vehicle", ""}
PICTURES = {".png", ".webp"}
MAX_TEXT, MAX_PICTURE, MAX_MODEL = 400_000, 1_500_000, 10_000_000
PLAIN = {b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS", b"gAMA", b"sRGB", b"cHRM", b"pHYs", b"bKGD", b"sBIT", b"VP8 ", b"VP8L", b"VP8X", b"ALPH"}
RULES = {
    "home folder": re.compile(r"/home/[a-z]|/Users/[A-Za-z]|[A-Z]:\\\\Users"),
    "email address": re.compile(r"(?<![\w.+-])(?!noreply@anthropic\.com\b)[\w.+-]+@(?!users\.noreply\.github\.com|example\.invalid(?![\w.-]*\w)|(?:np|unittest|slope)\.)[\w-]+\.[a-z]{2,}", re.I),
    "decompiled game code": re.compile(r"\bFUN_[0-9a-f]{8}|\bundefined[1248]\b|\bfunc_0x[0-9a-f]{8}"),
    "long data dump": re.compile(r"(?:[0-9a-f]{2}[ ,]?){200,}|[A-Za-z0-9+/]{600,}", re.I),
}


def git(*args, binary=False):
    out = subprocess.run(["git", "-C", str(ROOT), *args], check=True, stdout=subprocess.PIPE).stdout
    return out if binary else out.decode()


def words():
    f = ROOT/"settings.toml"
    return tomllib.loads(f.read_text()).get("private_words", []) if f.is_file() else []


def listed():
    f = ROOT/"checks/pictures.txt"
    return {line.split()[0] for line in f.read_text().splitlines() if line[:1] not in ("", "#")} if f.is_file() else set()


def chunks(data):
    """names of the pieces a PNG or WebP file is made of: comments, camera data and the like have pieces of their own"""
    png = data[:4] == b"\x89PNG"; at, found = (8, []) if png else (12, [])
    while at+8 <= len(data):
        size, kind = struct.unpack_from(">I4s", data, at) if png else struct.unpack_from("<4sI", data, at)[::-1]
        found.append(kind); at += size+(12 if png else 8+size % 2)
    return found


def picture(name, data):
    bad = [f"{name}: picture over {MAX_PICTURE} bytes"] if len(data) > MAX_PICTURE else []
    if data[:4] not in (b"\x89PNG", b"RIFF"):
        return bad+[f"{name}: not a PNG or WebP picture"]
    bad += [f"{name}: holds extra data {kind!r}" for kind in set(chunks(data))-PLAIN]
    return bad+([] if hashlib.sha256(data).hexdigest() in listed() else [f"{name}: picture not listed in checks/pictures.txt"])


def model(name, data, private):
    """the readable part of a .glb; pictures inside it count as pictures"""
    if len(data) > MAX_MODEL or data[:4] != b"glTF":
        return [f"{name}: no glTF model, or over {MAX_MODEL} bytes"]
    size = struct.unpack_from("<I", data, 12)[0]; doc = json.loads(data[20:20+size]); blob = data[28+size:]; bad = []
    for i, image in enumerate(doc.get("images", [])):
        view = doc["bufferViews"][image["bufferView"]] if "bufferView" in image else None; at = view.get("byteOffset", 0) if view else 0
        bad += picture(f"{name}, picture {i}", blob[at:at+view["byteLength"]]) if view else [f"{name}: picture {i} is outside the file"]
    return bad+problems(name+".json", " ".join(strings(doc)).encode(), private)


def strings(x):
    if isinstance(x, dict):
        for k, v in x.items():
            yield k; yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)
    elif isinstance(x, str):
        yield x


def problems(name, data, private):
    suffix = Path(name).suffix.lower()
    if suffix in PICTURES:
        return picture(name, data)
    if suffix == ".glb":
        return model(name, data, private)
    if suffix == ".vadd":
        box = zipfile.ZipFile(io.BytesIO(data))
        return ([f"{name}: zip comment"] if box.comment else [])+[p for i in box.infolist() for p in problems(f"{name}/{i.filename}", box.read(i), private)]
    if suffix not in TEXT or b"\0" in data:
        return [f"{name}: file type not allowed"]
    found = [f"{name}: text over {MAX_TEXT} bytes"] if len(data) > MAX_TEXT else []
    text = data.decode("utf-8", "replace")
    if name not in ("LICENSE", "kit/LICENSE", "checks/check_public.py", "checks/test_checks.py"):
        found += [f"{name}: {what}: {m[0][:60]}" for what, rule in RULES.items() if (m := rule.search(text))]
    return found + [f"{name}: private word {w!r}" for w in private if w.lower() in (name + "\n" + text).lower()]


def main():
    private, bad = words(), []
    if not private:
        bad.append("settings.toml lists no private_words")
    if "--history" in sys.argv:
        seen = set()
        for line in git("rev-list", "--all", "--objects").splitlines():
            sha, _, name = line.partition(" ")
            if name and sha not in seen and git("cat-file", "-t", sha).strip() == "blob":
                bad += problems(name, git("cat-file", "blob", sha, binary=True), private)
            seen.add(sha)
        log = git("log", "--all", "--format=%an %ae %cn %ce%n%B")
        bad += [f"commit record: private word {w!r}" for w in private if w.lower() in log.lower()]
        bad += [f"commit record: email {m[0]}" for m in RULES["email address"].finditer(log) if m[0] != "noreply@anthropic.com"]
    else:
        for name in git(*(["ls-files"] if "--all" in sys.argv else ["diff", "--cached", "--name-only", "--diff-filter=ACMR"])).splitlines():
            bad += problems(name, git("show", f":{name}", binary=True), private)
        who = git("var", "GIT_AUTHOR_IDENT")
        bad += [f"author {who.split('>')[0]}> holds private word {w!r}" for w in private if w.lower() in who.lower()]
    print("\n".join(bad) or "nothing private found")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
