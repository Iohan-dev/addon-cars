"""Which slot each part of a car's looks fills, with the parts from the shared files (_common/...) that mods.py does not know. Read-only.
  slots.py CAR            slots of the car's looks: file that defines the part, how many looks fill it, parts
  slots.py --only TEXT CAR   only slots whose file or name contains the pattern"""
import collections, csv, itertools, re, sys
from locations import ROOT
from meta import Body, N, joaat, nm, startup
import mods, where


def named(slot, file):
    """the slot's name if it is the file's name with some plural s taken off, or in the published table"""
    if slot in KNOWN or not re.fullmatch("[0-9a-f]{8}", slot):
        return KNOWN.get(slot, slot)
    for w in itertools.product(*((x, x[:-1]) if x[-1:] == "s" else (x, x+"s") for x in file.split("_"))):
        for k in range(1, len(w)+1):
            for name in ("_".join(w[:k]), "_".join(w[-k:])):
                for full in (name, name+"_rear", "tyres", "tyres_rear"):
                    if "%08x" % joaat(full) == slot:
                        return full
    return slot


KNOWN = {"%08x" % joaat(r[3]): r[3] for r in csv.reader(open(ROOT/"tables/slots.tsv"), delimiter="\t") if len(r) > 3 and r[3]}


def shared():
    """part -> (slot, file) from every shared metadata file"""
    out = {}
    for name, line in where.files().items():
        m = re.match(r"row (\d+) off (0x\w+) stored (\d+)", line)
        if not name.startswith("_common/") or not m:
            continue
        try:
            b = Body(where.unpack(int(m[2], 16), int(m[3])))
            for o in b.rows(mods.kind_of("CVehicleModData")):
                r = {nm(N, f): v for f, v in b.record(mods.kind_of("CVehicleModData"), o).items()}; out[r["name"]] = r["slot"], name[8:]
        except Exception as e:
            print("not read:", name, type(e).__name__, file=sys.stderr)
    return out


if __name__ == "__main__":
    car = sys.argv[-1]; b = Body(startup(), [car]); parts, specs, looks = mods.tables([car], b)
    at = {**{p["name"]: (p["slot"], "own table") for p in parts}, **shared()}
    spec = next(s for s in specs if s["vehicleType"] == car); own = [p for p in looks if p["Spec"] == spec["name"]]
    use = collections.defaultdict(collections.Counter); lost = set()
    for l in own:
        for x in set(l["defaultMods"]):
            if x in at:
                use[at[x]][x] += 1
            else:
                lost.add(x)
    print(f"{car}: {len(own)} looks, {len(use)} slots, {len(lost)} parts without a definition")
    for (slot, f), c in sorted(use.items(), key=lambda t: (t[0][1], t[0][0])):
        if "--only" not in sys.argv or re.search(sys.argv[2], f+" "+named(slot, f)):
            print(f"  {named(slot, f):24s} {f:34s} in {sum(c.values()):3d} looks, {len(c)} parts: {' '.join(x for x, _ in c.most_common(4))}")
