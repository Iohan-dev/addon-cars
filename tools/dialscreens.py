"""Live dials for the add-ons of a startup set: names their models in a render-target preset file of the set's own.
  dialscreens.py SET          writes SET/sdk_addons/rendertargetpresets.zmt and declares it in the changeset; run.py does it for every run
  dialscreens.py --stock      what the stock file says about the first seven stock cars
The game's own data/rendertargetpresets lists every stock vehicle with instruments by model name; the film of the dial set
(needles, gear, speed) is only drawn for a model in such a list (experiment E047). Each add-on gets a copy of the common entry.
Needs nothing but Python and DONORS/arch/data/95.bin, that file unpacked from data.rpf."""
import hashlib, json, struct, sys
from pathlib import Path
from locations import DONORS
ROOT, ENTRY, SIZE = 0x70906233, 0x69d5bf05, 56
NAME = "rendertargetpresets"
CARS = {0xb6d4dcd1e5accbe0: "vitello", 0x7d409a35dad5745b: "phoenix", 0xa6476a758597b199: "deviant", 0x503d4b6178ed53ff: "schafter3",
        0xfc18ef4cce88602d: "italirsx", 0x98616824b640027a: "thrax", 0x9132b1fa6b156c7c: "emerus"}


def stock():
    """the file, {kind: (number of its row, place, length)} and {model: entry}"""
    b = (DONORS/"arch/data/95.bin").read_bytes(); n = 0
    while struct.unpack_from("<Q", b, 16+16*n)[0] == 0xaaaaaaaaaaaaaaaa:
        n += 1
    at, place = {}, 8+16*n
    for i in range(n):
        kind, size = struct.unpack_from("<II", b, 8+16*i); place = (place+15) & ~15; at[kind] = i, place, size; place += size
    _, p, size = at[ENTRY]
    if place != struct.unpack_from(">I", b, 4)[0] or p+size != place or b[place:place+4] != b"LSCH":
        raise SystemExit("unexpected layout of the stock file")
    return b, at, {struct.unpack_from("<Q", b, i)[0]: b[i:i+SIZE] for i in range(p, p+size, SIZE)}


def summed(b):
    """the file with its length and checksum in the last block (Jenkins' one-at-a-time over signed bytes, start 3fac7125)"""
    at = len(b)-20
    if b[at:at+8] != b"CHKS\0\0\0\x14":
        raise SystemExit("no checksum block at the end")
    struct.pack_into(">II", b, at+8, 0, 0); h = 0x3fac7125
    for x in b:
        h = (h+(x ^ 128)-128)*1025 & 0xffffffff; h ^= h >> 6
    h = h*9 & 0xffffffff
    struct.pack_into(">II", b, at+8, len(b), (h ^ h >> 11)*32769 & 0xffffffff)
    return bytes(b)


def ours(models):
    """a file with one entry for each of these 64-bit names"""
    b, at, rows = stock(); (row, p, size), (_, root, _) = at[ENTRY], at[ROOT]
    common, = {r[8:] for m, r in rows.items() if m in CARS}
    new = b"".join(struct.pack("<Q", m)+common for m in models); pad = bytes(-len(new) % 16)
    out = bytearray(b[:p]+new+pad+b[p+size:])
    struct.pack_into(">I", out, 4, p+len(new+pad)); struct.pack_into("<I", out, 12+16*row, len(new)); struct.pack_into("<HH", out, root+8, len(models), len(models))
    return summed(out)


def main():
    if sys.argv[1] == "--stock":
        rows = stock()[2]
        print(len(rows), "models;", *(f"{c} {'yes' if h in rows else 'no'}" for h, c in CARS.items()), f"; {len({rows[h][8:] for h in CARS if h in rows})} different entry"); return
    s = Path(sys.argv[1]); path = f"sdk_addons/{NAME}.zmt"
    files = dict(x.split("\t") for x in (s/"resources.tsv").read_text().splitlines())
    cars = [f.removesuffix("_vehicleinfostr.zmt") for f in files if f.endswith("_vehicleinfostr.zmt")]  # parts have files too, but no such one
    (s/path).write_bytes(ours([int(files[c+".zft"], 16) for c in cars]))
    meta = s/"changesets/ccs_core_vehicle_nonrpf.meta"; x = meta.read_bytes()
    if NAME.encode() not in x:
        meta.write_bytes(x.replace(b"</fileList>", f"<Item><filename>common:/sdk_addons/{NAME}</filename><fileType>RENDER_TARGET_PRESET_FILE</fileType></Item></fileList>".encode()))
    if (s/"index.json").is_file():
        index = json.loads((s/"index.json").read_text())
        index["stagedFiles"] = {p: hashlib.sha256((s/p).read_bytes()).hexdigest() for p in [*index["stagedFiles"], path]}
        (s/"index.json").write_text(json.dumps(index, indent=2))
    print("live dials:", path, "for", *cars)


if __name__ == "__main__":
    main()
