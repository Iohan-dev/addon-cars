"""crash.py RUN...: what the crash views of a run say in numbers (PHOENIX_DENTS=1): bends of the body, changed flags, parts that came off and the
places in the code they came from. Reads the test mod's log and the part table of the Vitello's file (all cars must be copies of it)."""
import collections, os, re, statistics, struct, sys
from pathlib import Path
sys.path.insert(0, os.environ["VR"]+"/tools")
from anatomy import Map, joints  # noqa: E402

RUNS = Path(os.environ["OUT"])/"runs"
CAGE = re.compile(r"wheels=(\S+) step=\d+ cage (wear\d) (\d+) .*? health=([\d.-]+) body=([\d.-]+)(?: off=(-?\d+))?")
SOFT = ("bumper_f", "bumper_r", "mirror_l", "mirror_r", "wing_lf", "wing_rf")
BLOCKS = 30  # cells of the Vitello's body


def part_names():
    m = Map("vitello")
    q = next(a for (s, a), c in m.claims.items() if s == "v" and c[1].startswith("parts (fragment groups)"))
    names = [n for n, _ in joints(m)]
    return [names[struct.unpack_from("<H", m.v, q+0x70*i+0x10)[0]] for i in range(m.groups)]


def crashes(run, parts):
    """One entry per crash. Bends and breaks are logged while it happens, the lines "cage wearN" with the car's name only at the end of the view."""
    log = RUNS/run/"mods/.pengvin/logs/phoenix-drive.log"
    named = dict(re.findall(r"(extra\d*)=(\w+)", (RUNS/f"{run}.out").read_text()))
    now, out = None, []
    for line in log.open(errors="replace"):
        if m := re.search(r"\] view=(\S+) ", line):
            now = None
            if m[1].startswith("wear"):
                now = dict(car="?", view=m[1], health=9., body=9., lost=-1, bends=[], breaks=[])
                out.append(now)
        elif now is None:
            continue
        elif m := CAGE.search(line):
            if m[2] == now["view"]:
                now["car"] = named.get(m[1], m[1])
                now["health"], now["body"] = min(now["health"], float(m[4])), min(now["body"], float(m[5]))
                now["lost"] = max(now["lost"], int(m[6] or -1))
        elif m := re.search(r"dents body=(\S+) blocks=(\d+) total=([\d.]+) (.*)", line):
            if int(m[2]) == BLOCKS:
                now["bends"].append((m[1], float(m[3]), m[4].split()))
        elif m := re.search(r"breaks (\w+) object=(\S+) part=(-?\d+)/(-?\d+) from=(\S*)", line):
            if int(m[4]) == len(parts):
                now["breaks"].append((m[1], m[2], int(m[3]), m[5].split(",")))
    return [c for c in out if c["car"] != "?"]


def way(places):
    """The first known station on the way to the break."""
    for at, name in (("3d51e98", "mounts of a soft part"), ("5c1aed0", "script call"), ("107dfdf", "collision queue"), ("1ce6a45", "event")):
        if at in places:
            return name
    return ">".join(places[:3])


if __name__ == "__main__":
    parts = part_names()
    for run in sys.argv[1:]:
        print("==", run)
        found, places = collections.defaultdict(list), collections.defaultdict(collections.Counter)
        for c in crashes(run, parts):
            most = max(c["bends"], key=lambda b: b[1], default=None)
            flags = {tuple(x.split("/")[2] for x in b[2]) for b in c["bends"] if b[0] == most[0]} if most else ()
            off = list(dict.fromkeys(parts[p] if p < len(parts) else str(p) for _, _, p, _ in c["breaks"]))
            soft = [p for p in off if p in SOFT]
            print(f"  {c['car']:9} {c['view']} health {c['health']:.2f} body {c['body']:.2f} bends {most[1] if most else 0:.2f}, {len(flags)} sets of flags, "
                  f"lost by count {c['lost']}, seen {len(off)}: {', '.join(off) or '-'}")
            found[c["car"]].append((most[1] if most else 0., len(soft), len(off), c["lost"], c["body"]))
            for what, _, p, w in c["breaks"]:
                places[what, way(w), "soft part" if parts[p] in SOFT else parts[p]][c["car"]] += 1
        for car, v in found.items():
            print(f"  {car}: {len(v)} crashes, bends median {statistics.median(x[0] for x in v):.2f} {sorted(round(x[0], 2) for x in v)}, "
                  f"body median {statistics.median(x[4] for x in v):.2f}, soft parts off {[x[1] for x in v]}, seen {sum(x[2] for x in v)} of {sum(max(x[3], 0) for x in v)}")
        for k, v in sorted(places.items(), key=lambda x: -sum(x[1].values())):
            print("  ", *k, dict(v), sep=" | ")
