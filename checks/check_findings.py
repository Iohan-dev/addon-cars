"""Checks every finding and repeats its commands.
check_findings.py [--fast] [ID...]    --fast: format and links only. Also rewrites findings/INDEX.md.

A finding is findings/<ID>-<name>.md: TOML between +++ lines, then the explanation.
  claim, system, build, vehicles, scope   what is said, and about which vehicles
  level       verified | consistent | inferred | unknown   (README.md, "Levels")
  depends_on, affects   IDs of other findings
  unknown     what is still open
  [[evidence]] kind = "command": run (in tools/) must print text matching expect (regular expression)
               kind = "game":    experiment = file in experiments/, runs = at least 2 for level "verified"
               kind = "code":    rva = [...] functions of the game file, says = what they do
               kind = "record":  source = where it was written down, for older claims not repeated yet"""
import os
import re
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
LEVELS = ("verified", "consistent", "inferred", "unknown")
NEED = {"command": ("run", "expect"), "game": ("experiment", "runs"), "code": ("rva", "says"), "record": ("source",)}


def load(root=ROOT):
    out, bad = {}, []
    for p in sorted((root/"findings").glob("*.md")):
        if p.name in ("README.md", "INDEX.md"):
            continue
        parts = p.read_text().split("+++\n")
        try:
            f = tomllib.loads(parts[1])
        except (IndexError, tomllib.TOMLDecodeError) as e:
            bad.append(f"{p.name}: {e}")
            continue
        f["text"], key = "+++\n".join(parts[2:]), "-".join(p.stem.split("-")[:2])
        if key in out:
            bad.append(f"{p.name}: ID used twice")
        out[key] = f
    return out, bad


def check(key, f, all_, root=ROOT):
    bad = [f"{key}: no {k}" for k in ("claim", "system", "build", "vehicles", "scope", "level") if not f.get(k)]
    ev = f.get("evidence", [])
    if f.get("level") not in LEVELS:
        bad.append(f"{key}: level {f.get('level')!r}")
    for e in ev:
        bad += [f"{key}: evidence {e.get('kind')} lacks {k}" for k in NEED.get(e.get("kind"), ("a known kind",)) if k not in e]
        if e.get("kind") == "game" and not (root/"experiments"/str(e.get("experiment"))).is_file():
            bad.append(f"{key}: experiment file {e.get('experiment')} missing")
    kinds = {e.get("kind") for e in ev}
    if f.get("level") == "verified" and not any(e.get("kind") == "game" and e.get("runs", 0) >= 2 for e in ev):
        bad.append(f"{key}: verified needs a game experiment seen twice")
    if f.get("level") == "consistent" and not kinds & {"command", "code"}:
        bad.append(f"{key}: consistent needs a command or code")
    if f.get("level") == "unknown" and not f.get("unknown"):
        bad.append(f"{key}: unknown needs the open question")
    return bad + [f"{key}: {k} names missing {x}" for k in ("depends_on", "affects") for x in f.get(k, []) if x not in all_]


def repeat(job):
    from locations import PYTHON
    key, e = job
    run = e["run"].replace("python ", f"'{PYTHON}' -B -W ignore ", 1) if e["run"].startswith("python ") else e["run"]
    try:
        r = subprocess.run(run, shell=True, cwd=ROOT/"tools", capture_output=True, text=True, timeout=300, env=os.environ | {"PUBLIC_NAMES": "1"})
    except subprocess.TimeoutExpired:
        return f"{key}: timed out: {e['run']}"
    return None if re.search(e["expect"], r.stdout, re.S) else f"{key}: {e['run']} did not print {e['expect']!r}: {(r.stdout or r.stderr)[-300:]}"


def index(all_, root=ROOT):
    lines = ["# Findings", "", "Written by `checks/check_findings.py`; do not edit."]
    for system in sorted({f.get("system", "") for f in all_.values()}):
        lines += ["", f"## {system}", "", "| ID | Level | Claim | Still open |", "|---|---|---|---|"]
        for key, f in all_.items():
            if f.get("system") == system:
                name = next((root/"findings").glob(key + "-*.md")).name
                lines.append(f"| [{key}]({name}) | {f.get('level')} | {f.get('claim')} | {'; '.join(f.get('unknown', []))} |")
    (root/"findings/INDEX.md").write_text("\n".join(lines) + "\n")


def gaps(all_, root=ROOT):
    """OPEN.md must say for every open question what it means for production, and for nothing else."""
    text = (root/"OPEN.md").read_text() if (root/"OPEN.md").exists() else ""
    rows = set(re.findall(r"[A-Z]{3}-\d{3}", "\n".join(l.split("|")[1] for l in text.splitlines() if l.startswith("|") and l.count("|") > 2)))
    asked = {k for k, f in all_.items() if f.get("unknown")}
    return [f"{k}: open question missing in OPEN.md" for k in sorted(asked-rows)]+[f"{k}: in OPEN.md, but nothing is open" for k in sorted(rows-asked)]


def main(args):
    all_, bad = load()
    index(all_)
    only = {a for a in args if not a.startswith("-")}
    for key, f in all_.items():
        bad += check(key, f, all_)
    bad += gaps(all_)
    jobs = [(k, e) for k, f in all_.items() if not only or k in only for e in f.get("evidence", []) if e.get("kind") == "command"]
    if "--fast" not in args:
        with ThreadPoolExecutor(8) as ex:
            bad += filter(None, ex.map(repeat, jobs))
    print("\n".join(bad))
    count = {l: sum(f.get("level") == l for f in all_.values()) for l in LEVELS}
    print(len(all_), "findings", count, len(jobs), "commands", "not run" if "--fast" in args else "repeated;", len(bad), "problems")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
