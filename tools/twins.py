"""Read-only: records of designs (kind b07176ab, the masks of stripes) that two cars' files carry under one name (LOA-011).
  twins.py            every copied stock car: how many records, and which cars share names
  twins.py SET        the same for the cars of a built set, compared with each other and with the copied stock cars"""
import itertools, sys
from pathlib import Path
from locations import DONORS
from meta import Body

KIND = "b07176ab"


def designs(path):
    """names of the design records in a car's vehicle info file"""
    b = Body(Path(path).read_bytes()); return {b.u("I", o+8)[0] for o in b.rows(KIND)}


def shared(files):
    """{name: file} -> [(one, other, names in common)], only pairs that have any"""
    d = {n: designs(p) for n, p in files.items()}
    return d, [(a, b, len(d[a] & d[b])) for a, b in itertools.combinations(d, 2) if d[a] & d[b]]


if __name__ == "__main__":
    files = {p.name.removesuffix("-info.bin"): p for p in sorted(DONORS.glob("*-info.bin"))}
    stock = set(files)
    if len(sys.argv) > 1:
        files.update({p.name.removesuffix("_vehicleinfostr.zmt"): p for p in sorted(Path(sys.argv[1]).glob("sdk_addons/*_vehicleinfostr.zmt"))})
    d, pairs = shared(files); own = [n for n in d if n not in stock]
    print(f"{len(stock)} stock cars, {sum(map(len, (d[n] for n in stock)))} records; {sum(a in stock and b in stock for a, b, _ in pairs)} pairs of them share a name")
    for n in own:
        print(f"{n}: {len(d[n])} records, "+(", ".join(f"{k} as in {b if a == n else a}" for a, b, k in pairs if n in (a, b)) or "none shared"))
