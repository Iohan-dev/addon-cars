"""What a workshop asked and answered in a run with PHOENIX_SHOPLOG=1 (E076). Usage: shoplist.py RUN [RUN...]
Per car: number of questions, slots with parts and number of parts; then where two cars of the same run differ."""
import re, sys
from pathlib import Path

RUNS = Path(__file__).resolve().parents[2]/"build/lab/runs"
NAMES = {}
for where in Path(__file__).resolve().parents[3].glob("vehicle-research/tables/slots.tsv"):
    NAMES = {r[0]: r[3] for r in (l.split("\t") for l in where.read_text().splitlines()[1:]) if len(r) > 3 and r[3]}


def read(run):
    cars = {}
    for line in (RUNS/run/"mods/.pengvin/logs/phoenix-drive.log").read_text().splitlines():
        if m := re.search(r"shop asks car=(\w+) slot=(\w+) kinds=(\S+) n=\d+ parts=(\S*)", line):
            car, slot, kinds, parts = m.groups()
            cars.setdefault(car, {})[slot, kinds] = parts.split(",") if parts else []
    return cars


for run in sys.argv[1:]:
    cars = read(run)
    for car, asked in cars.items():
        full = {k: v for k, v in asked.items() if v}
        print(f"{run} car {car}: {len(asked)} questions, {len(full)} slots with {sum(map(len, full.values()))} parts, kinds {sorted({k for _, k in asked})}")
        print("   " + "  ".join(f"{NAMES.get(s, s)}:{len(v)}" for (s, _), v in full.items()))
    (a, x), (b, y) = list(cars.items())[:2] if len(cars) > 1 else (("", {}), ("", {}))
    if x:
        other = [k for k in x.keys() | y.keys() if x.get(k) != y.get(k)]
        print(f"   {a} and {b}: {'the same questions and answers' if not other else f'{len(other)} differ: ' + ', '.join(NAMES.get(s, s) for s, _ in other[:20])}")
