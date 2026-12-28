"""publish.py: builds the folder for GitHub, gta6-addon-cars/, anew from the originals. It never pushes.
  publish.py            fill the folder (its .git and settings.toml stay), then check links and private data
  publish.py --commit ["what changed"]   the same, then commit; the first time it makes the repository
Sources: vehicle-research (root), kit.sh's copy (kit/), phoenix77gt (cars/phoenix-gt), publish/ (readme, history, credits, Furai page), the project's documents (docs/).
Links to files of this computer become plain text, links between the documents follow their new places."""
import os, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/"gta6-addon-cars"
VR = ROOT/"vehicle-research"
DOCS = {"README.md": "docs/plan.md", "vehicle-brief.md": "docs/car-brief.md", "store-integration.md": "docs/shops.md", "pengvin-feasibility.md": "docs/pengvin.md"}
GONE = r"https://github\.com/(?:larpcity|skuza-oss|CheatoOfficial|larp-more-better|TH-ScriptsOfficial)/[^\s)]*"   # taken down or removed


def tracked(repo, *paths):
    return [n for n in subprocess.run(["git", "-C", str(repo), "ls-files", "-z", *paths], check=True, capture_output=True, text=True).stdout.split("\0") if n]


def place(name):
    """a file of this project -> its place in the folder, or None if it isn't published"""
    if name in DOCS:
        return DOCS[name]
    if name == "CONTEXT.md":
        return "HISTORY.md"
    if name == "FURAI-CHECKLIST.md":
        return "cars/furai/CHECKLIST.md"
    if name.startswith("vehicle-research/"):
        name = name.removeprefix("vehicle-research/"); return "RESEARCH.md" if name == "README.md" else name
    if name.startswith(("phoenix77gt/drive", "phoenix77gt/probe", "vfs-port/")):
        return "kit/"+name
    if name.startswith("phoenix77gt"):
        return "cars/phoenix-gt"+name.removeprefix("phoenix77gt")
    return None


def relink(text, source, target):
    """text of the project's file source as it must read at target"""
    def link(m):
        label, goal = m[1], m[2]
        if goal.startswith(("http", "#", "mailto:")):
            return m[0] if not re.match(GONE, goal) else label
        path, hashed, mark = goal.partition("#")
        full = (ROOT/source).parent/path
        try:
            new = place(str(full.resolve().relative_to(ROOT))) if not path.startswith("/") else None
        except ValueError:
            new = None
        if new is None:
            return label
        if new == "HISTORY.md":
            mark = ""
        up = "../"*(len(Path(target).parts)-1); return f"[{label}]({up}{new}{'#'+mark if mark else ''})"
    text = re.sub(r"(?<!!)\[((?:[^\[\]]|!\[[^\]]*\]\([^)]*\))*)\]\(([^)\s]+)\)", link, text)
    text = re.sub(r"\]\("+GONE+r"\)", "]", text)
    text = re.sub(r"/home/[a-z]+/", "~/", text)
    return text


def put(name, data):
    p = OUT/name; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data if isinstance(data, bytes) else data.encode())


def fill():
    subprocess.run(["bash", str(ROOT/"vfs-port/tools/kit.sh")], check=True, stdout=subprocess.DEVNULL)
    OUT.mkdir(exist_ok=True)
    for old in OUT.iterdir():
        if old.name not in (".git", "settings.toml", "forge", "work"):
            shutil.rmtree(old) if old.is_dir() and not old.is_symlink() else old.unlink()
    for n in tracked(VR):
        put("RESEARCH.md" if n == "README.md" else n, (VR/n).read_bytes())
        (OUT/("RESEARCH.md" if n == "README.md" else n)).chmod((VR/n).stat().st_mode & 0o777)
    names = tracked(ROOT, "phoenix77gt", "vfs-port/stage1", "vfs-port/stage2", "vfs-port/stage2b", "vfs-port/README.md", "FURAI-CHECKLIST.md", *DOCS)
    for n in names:
        if n.startswith(("phoenix77gt/drive", "phoenix77gt/probe")) or n.endswith((".gitignore", "rust-toolchain.toml")) and "phoenix" in n:
            continue
        to = place(n); data = (ROOT/n).read_bytes()
        put(to, relink(data.decode(), n, to) if n.endswith(".md") else data)
    for f in (ROOT/"vfs-port/publish").rglob("*.md"):
        n = str(f.relative_to(ROOT/"vfs-port/publish")); put("cars/"+n if n.startswith("furai/") else n, f.read_bytes())
    note = "> History: written on 21 to 23 December 2026, before most of the work. What holds today is in [README.md](../README.md) and [OPEN.md](../OPEN.md).\n\n"
    for to in DOCS.values():
        p = OUT/to; p.write_text(note+p.read_text())
    p = OUT/"cars/furai/CHECKLIST.md"
    p.write_text("> The working list of the port, as it was kept. \"The user\" and \"you\" are the person who drives the car, \"I\" is the agent. Paths under `vfs-port/` are in `kit/`; anything under `build/` is private.\n\n"+p.read_text())


def broken():
    """links between files of the folder that lead nowhere"""
    bad = []
    for p in OUT.rglob("*.md"):
        if {"build", "work", "forge"} & set(p.relative_to(OUT).parts):
            continue
        heads = lambda q: {re.sub(r"[^\w\- ]", "", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h)).strip().lower().replace(" ", "-") for h in re.findall(r"^#+ (.*)$", q.read_text(), re.M)}
        for goal in re.findall(r"\]\(([^)\s]+)\)", re.sub(r"```.*?```|`[^`\n]*`", "", p.read_text(), flags=re.S)):
            if goal.startswith(("http", "mailto:")):
                bad += [f"{p.relative_to(OUT)}: link to a removed project: {goal}"] if re.match(GONE, goal) else []; continue
            path, _, mark = goal.partition("#"); q = (p.parent/path).resolve() if path else p
            if not q.exists() or not q.is_relative_to(OUT):
                bad.append(f"{p.relative_to(OUT)}: {goal}")
            elif mark and q.suffix == ".md" and mark not in heads(q):
                bad.append(f"{p.relative_to(OUT)}: no heading {goal}")
    return bad


# Author of every published commit. ".invalid" can never be a real address, so GitHub can't show somebody's account beside it.
AUTHOR = {"name": "gta6-addon-cars", "email": "gta6-addon-cars@example.invalid"}


def main():
    fill(); bad = broken(); print(*bad, sep="\n")
    git = lambda *a, **k: subprocess.run(["git", "-C", str(OUT), *a], check=True, **k)
    if not (OUT/".git").exists():
        git("init", "-q", "-b", "main")
    for k, v in AUTHOR.items():
        git("config", f"user.{k}", v)
    if not (OUT/"settings.toml").exists():
        shutil.copy(VR/"settings.toml", OUT/"settings.toml")         # ignored by git; names the words that must not get out
    git("add", "-A"); code = subprocess.run([sys.executable, "-B", "checks/check_public.py", "--all"], cwd=OUT).returncode
    if bad or code:
        raise SystemExit("not ready")
    if "--commit" in sys.argv:
        said = next(iter(sys.argv[sys.argv.index("--commit")+1:]), "Refresh from the working copy")
        first = subprocess.run(["git", "-C", str(OUT), "rev-parse", "-q", "--verify", "HEAD"], capture_output=True).returncode
        if git("status", "--porcelain", capture_output=True).stdout:
            git("commit", "-q", "-m", ("How GTA VI vehicles work, and how to make an add-on car" if first else said)+"\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>",
                env={k: v for k, v in os.environ.items() if not k.startswith(("GIT_AUTHOR_", "GIT_COMMITTER_"))} | {"TZ": "UTC"})   # no time zone of ours
    (OUT/"settings.toml").unlink()                                   # holds private paths; git ignores it, an upload by hand would not
    print(len(tracked(OUT)), "files,", subprocess.run(["du", "-sh", "--exclude=.git", str(OUT)], capture_output=True, text=True).stdout.split()[0])


if __name__ == "__main__":
    main()
