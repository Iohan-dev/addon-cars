"""seen.py AREA RUN...   which cars the game set up in these runs (lines "soundrecord" of the test mod), counted by the street groups of a map area's schedule"""
import collections, re, subprocess, sys
from pathlib import Path
import mmh3
from layout import types
stock = {mmh3.hash64(x[1].lower().encode(), signed=False)[0]: x[1] for x in types()}
area = subprocess.run([sys.executable, "-B", "-W", "ignore", "schedule.py", "--area", sys.argv[1]], capture_output=True, text=True).stdout
groups, kind = {}, None
for line in area.splitlines():
    if m := re.match(r"(\w+)\s+weight", line):
        kind = m[1]
    elif m := re.match(r"\s+group (\w+)\s+(\d+): (.*)", line):
        groups[m[1]] = kind, [x.rsplit(" ", 1)[0].lstrip("#") for x in m[3].split(", ")]
for run in map(Path, sys.argv[2:]):
    mine = {mmh3.hash64(m.encode(), signed=False)[0]: m for m in re.findall(r"=(\w+)", re.search(r"extra add-ons: (.*)", Path(f"{run}.log").read_text())[1])}
    n = collections.Counter((mine | stock).get(int(m, 16), m) for m in re.findall(r"soundrecord \d+ model=(\w+)", (run/"mods/.pengvin/logs/phoenix-drive.log").read_text(errors="replace")))
    print(f"== {run.name}: {sum(n.values())} cars, {len(n)} models")
    for g, (kind, models) in groups.items():
        print(f"  {kind:14}{g} {sum(n[m] for m in models):4}  " + " ".join(f"{m} {n[m]}" for m in models))
    of = {m for _, ms in groups.values() for m in ms}
    print("  in none of these groups:", " ".join(f"{m} {k}" for m, k in n.most_common() if m not in of))
