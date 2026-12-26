"""Read-only: stock handling values for every catalogued vehicle, from the game's own catalog.

Uses Vehicle Forge's pinned reader (`compiler/handling_catalog.py`) on `<game>/data.rpf`, so it
reads exactly what the compiler clones. Prints the five fields Forge can override, for the
Phoenix and per category, so GT settings can follow stock values instead of invented ones.

    QT_QPA_PLATFORM=offscreen ../../vfs-port/build/forge-venv/bin/python -I tools/handling.py
"""
import json
import statistics
import struct
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORGE = ROOT.parent/"vfs-port/build/vehicle-forge"
sys.path[:0] = [str(FORGE/"compiler"), str(FORGE/"research"), str(FORGE/"studio"), str(Path(__file__).parent)]
import handling_catalog as hc  # noqa: E402
from late_vehicle_package import hash32  # noqa: E402


def profiles(stock):
    """{hash32(name): {field: value}} for every root profile."""
    blocks = hc.split(stock)
    refs, profiles = blocks[7], blocks[79]
    out = {}
    for i in range(len(profiles)//72):
        row = profiles[i*72:i*72+72]
        key = struct.unpack_from("<I", row, 8)[0]
        n, used, child = struct.unpack_from("<IIQ", row, 16)
        if (n, used, child & 0xfffff) != (8, 8, 7):
            continue
        comps = {}
        for ref in struct.unpack_from("<8Q", refs, child >> 20):
            comps[ref & 0xfffff] = ref >> 20
        values = {}
        for field, (target, offset, *_rest) in hc.FIELDS.items():
            if target == 105:  # per-axle values live in the suspension pool via component 96
                if 96 not in comps:
                    continue
                axle = struct.unpack_from("<Q", blocks[96], comps[96] + 8)[0]
                base = axle >> 20
                values[field] = [struct.unpack_from("<f", blocks[105], base + k*240 + offset)[0] for k in (0, 1)]
            elif target in comps:
                values[field] = struct.unpack_from("<f", blocks[target], comps[target] + offset)[0]
        out[key] = values
    return out


def main():
    game = Path(tomllib.loads((Path.home()/".config/PengVIn/config.toml").read_text())["game"])
    stock = hc.original(game/"data.rpf")
    by_key = profiles(stock)
    from probe import catalog
    sdk = (Path.home()/".local/share/PengVIn/current/source/crates/pengvin-mod/src/vehicles.rs").read_text()
    import re
    cats = dict(re.findall(r'model: "([^"]+)".*?category: VehicleCategory::(\w+)', sdk))
    rows = {}
    for name in catalog():
        if name == "phoenix77gt":
            continue
        v = by_key.get(hash32(name))
        if v:
            rows[name] = (cats.get(name, "?"), v)
    print(f"{len(rows)} stock profiles read from data.rpf")
    def show(label, names):
        print(f"\n{label} ({len(names)})")
        for f in hc.FIELDS:
            vals = [rows[n][1][f] for n in names if f in rows[n][1]]
            vals = [x[0] if isinstance(x, list) else x for x in vals]
            if vals:
                print(f"  {f:18s} min {min(vals):8.3f}  median {statistics.median(vals):8.3f}  max {max(vals):8.3f}")
    for name in ("phoenix", "deviant", "ruiner", "dominatorclassic", "vamos", "stallion"):
        if name in rows:
            print(name, rows[name][0], json.dumps({k: (round(v, 4) if not isinstance(v, list) else [round(x, 4) for x in v])
                                                   for k, v in rows[name][1].items()}))
    for cat in ("Muscle", "SportsClassics"):
        show(cat, [n for n, (c, _) in rows.items() if c == cat])
    show("All cars", [n for n, (c, _) in rows.items() if c not in ("Boats", "Helicopters", "Planes", "TrailersTrains", "Bicycles", "Motorcycles")])


if __name__ == "__main__":
    main()
