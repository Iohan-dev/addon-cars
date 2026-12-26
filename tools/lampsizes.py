"""The size each lamp joint has in the list at skeleton +0x50, beside the area of the glowing surface on that joint. Read-only but for --fix.
  lampsizes.py CAR... | all      stock cars, _hi and _mid: how many sizes are the area (all levels of the file added up, square metres)
  lampsizes.py -v CAR|FILE.zft   every lamp
  lampsizes.py --fix FILE.zft OUT.zft   a copy of a built model whose sizes are the areas of its own lenses; lamps without a surface keep theirs
  lampsizes.py --fix-set SET CAR   the same in place for a built set's _hi and _mid files, with its index (newcar.sh does this)
The game divides the light of a lens by this size (E052), so a lens much larger or smaller than the donor's is too bright or too dark."""
import collections, hashlib, json, struct, sys
from pathlib import Path
import numpy as np
import stations
from anatomy import joints
from bytemap import Map
from car import CARS
from checkcar import sections
from farshape import triangles
from locations import DONORS
from position_buffer import decode_positions

GLOW = {*stations.LAMPS, 0x476ac73a}  # the third one is the plain glow of the coarser level


def lamps(path):
    """[(joint, size in the list, area of its glowing surface, place of the size in the virtual section)]"""
    _, v, p = sections(path); m = Map(path.stem, v, p); at = m.ptr(m.ptr(m.ptr(0x18)+0x18)+0x50)
    if at is None:
        return []
    k, area = m.u("I", at+0x88), collections.Counter()
    for _, kind, count, ch, (vb, size) in stations.surfaces(v, p):
        if kind in GLOW:
            x, t = decode_positions(p, vb, size, count), triangles(m, vb)
            width = ch.get(stations.JOINT, (0, 0))[1]
            j = stations.take(p, count, ch[stations.JOINT], f"<u{width}", 1)[:, 0] if width in (1, 2) else np.zeros(count, int)
            each = np.linalg.norm(np.cross(x[t[:, 1]]-x[t[:, 0]], x[t[:, 2]]-x[t[:, 0]]), axis=1)/2
            for joint in np.unique(j):
                area[int(joint)] += float(each[j[t[:, 0]] == joint].sum())
    name = [x for x, _ in joints(m)]
    return [(name[i], m.u("f", at+0xb8+4*k+4*n), area[i], at+0xb8+4*k+4*n) for n, i in enumerate(struct.unpack_from(f"<{k}I", v, at+0xb8))]


def fix(src, dst):
    rows = lamps(src); d = bytearray(src.read_bytes())
    if d[:4] != b"RSC8" or any(struct.unpack_from("<f", d, 16+at)[0] != size for _, size, _, at in rows):
        sys.exit(f"{src.name}: not a stored model file")
    for name, size, area, at in rows:
        if area:
            struct.pack_into("<f", d, 16+at, area); print(f"{src.stem} {name}: {size:.4f} -> {area:.4f}")
    dst.write_bytes(d)


def main():
    a = sys.argv[1:]
    if a[0] == "--fix":
        return fix(Path(a[1]), Path(a[2]))
    if a[0] == "--fix-set":
        index = json.loads((Path(a[1])/"index.json").read_text())
        for tier in "_hi", "_mid":
            f = Path(a[1])/f"sdk_addons/{a[2]}{tier}.zft"; fix(f, f)
            index["stagedFiles"][f"sdk_addons/{f.name}"] = hashlib.sha256(f.read_bytes()).hexdigest()
        return (Path(a[1])/"index.json").write_text(json.dumps(index, indent=2))
    full = a[0] == "-v"; total = fit = 0
    for arg in a[1:] if full else CARS if a == ["all"] else a:
        for path in [Path(arg)] if arg.endswith(".zft") else [DONORS/f"{arg}{t}.zft" for t in ("_hi", "_mid")]:
            rows = lamps(path); lit = [r for r in rows if r[2]]
            good = sum(abs(r[1]-r[2]) <= max(.05*r[2], 1e-4) for r in lit); total += len(lit); fit += good
            print(f"{path.stem}: {len(rows)} lamps, {len(lit)} with a glowing surface, {good} sizes are its area")
            for r in rows if full else []:
                print(f"  {r[0]:20s} size {r[1]:.4f} area {r[2]:.4f}")
    print(f"together {fit} of {total}")


if __name__ == "__main__":
    main()
