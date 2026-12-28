"""Gives an add-on a workshop part of its own, with a model file of its own (experiment E040).
Usage: ownpart.py SET NEWSET CAR SPARE PART      CAR and SPARE are two copies in the set; PART is the hash of the stock part to follow.
The new part takes over the part, element and model record of SPARE (the last one names the three files; without it the game loads none), so SPARE can't be spawned any more. It gets slot, item, shop
flags, features, joint and hidden joints of PART, renamed copies of its three model files, and PART's place in CAR's own list of parts.
Prints the hash of the new part. The set holds stock game data, so it stays private."""
import hashlib, json, os, re, struct, subprocess, sys, zlib
from pathlib import Path
import donorfacts, mmh3
from locations import EXE, GAME, ROOT, WORK
from fragment_names import drawable_name_field, name_fields, name_pointer
from meta import N, S, Body, joaat, kind_of, startup
from schema import nm
from copymodels import fragment, rtread


def rows(b, kind):
    k = kind_of(kind)
    return {r["name"]: (o, r) for o in b.rows(k) for r in [{nm(N, f): v for f, v in b.record(k, o).items()}]}


def model_file(want):
    """(archive, row, name in the file, the unpacked file) of a stock model file"""
    base, row = re.search(r"base (\S+) row (\d+)", rtread("0", "find", want)).groups()
    raw = WORK/f"{want}.{os.getpid()}.part"
    try:
        rtread(base.removeprefix("0x"), "raw", row, raw); d = raw.read_bytes()
    finally:
        raw.unlink(missing_ok=True)
    f = bytearray(fragment(d, len(d))); sec = f[16:16+(struct.unpack_from("<I", f, 8)[0] & ~15)]; at = name_pointer(sec, 0xa8)   # the parts of a front lid have no second place with the name
    name = name_fields(sec)[0] if struct.unpack_from("<Q", sec, 16)[0] else bytes(sec[at:sec.index(0, at)]).decode()
    return base, row, name, f


def main():
    src, dst = Path(sys.argv[1]), Path(sys.argv[2]); car, spare, stock = sys.argv[3:]
    b = Body(startup()); parts, models = rows(b, "CVehicleModData"), rows(b, "CVehicleModElementData")
    at, part = parts[stock]; m, = part["7e5d1612"]; mat, model = models[m]; asset = model["Asset"].lstrip("#")
    # the model files, coarse, middle and fine as for a car: same names with the car's name in front, so nothing moves
    files = {}
    base, row, name, f = model_file(asset)
    if name[len(car)] != "_":
        sys.exit(f"{name}: the car's name must have the length of the donor's")
    stem, new = name, car+name[len(car):]
    c = Body(donorfacts.catalog(stem)[2], []); box = next(c.u("8f", r+0x50) for r in c.rows("35113883") if c.u("Q", r+8)[0] == int(asset, 16))
    for tier in ("", "_mid", "_hi"):
        want = f"{mmh3.hash64((stem+tier).encode(), signed=False)[0]:016x}"
        _, _, name, f = model_file(want)
        end = 16+(struct.unpack_from("<I", f, 8)[0] & ~15); sec = f[16:end]; _, field = drawable_name_field(sec)
        for p in {name_pointer(sec, 0xa8), name_pointer(sec, field)}:
            if sec[p:p+len(stem)] != stem.encode():
                sys.exit(f"{stem}{tier}: unexpected name in the file")
            sec[p:p+len(car)] = car.encode()
        f[16:end] = sec; files[new+tier] = bytes(f)
    # the records
    mine = Body(zlib.decompressobj().decompress((src/"startup.deflate").read_bytes()), [car, spare])
    el = next(k for k, (_, r) in rows(mine, "CVehicleModElementData").items() if r["Asset"] == spare)
    key = next(k for k, (_, r) in rows(mine, "CVehicleModData").items() if el in r["7e5d1612"])
    family = next(r for _, r in rows(mine, "CVehicleSpecData").values() if r["vehicleType"] == car)
    shops, = b.u("Q", at+64); flags, = b.u("I", mat+44)
    assert shops < 1 << 32
    todo = [f"part.slot={part['slot'] if re.fullmatch('[0-9a-f]{8}', part['slot']) else '%08x' % joaat(part['slot'].lower())}",
            f"part.itemId={part['itemId']}", f"part.Features=@@{stock}", f"part.modShopAvailability={shops}",
            f"body.079baba7={b.u('I', mat+12)[0]:08x}", f"body.hideBones=@@{m}", f"body.lodDistance={model['lodDistance']}",
            f"body.priority={model['priority']}", f"body.flags={flags}",
            *(f"object.Renderable.lods[{i}]={new}{t}" for i, t in enumerate(("_hi", "_mid", ""))), *(f"object.boundingBox.{e}=({','.join(map(repr, box[i:i+4]))})" for i, e in ((0, "min"), (4, "max"))),
            f"object.name={new}", f"body.Asset={new}"]  # the car is found by Asset, so that comes last
    subprocess.run([sys.executable, "-B", "-W", "ignore", Path(__file__).with_name("setfield.py"), src, dst,
                    f"{car}:family.usableMods[{family['usableMods'].index(stock)}]={key}", *(f"{spare}:{t}" for t in todo)], check=True)
    # the files join the set like a car's own files
    with open(dst/"resources.tsv", "a") as t:
        for n, f in files.items():
            (dst/"sdk_addons"/f"{n}.zft").write_bytes(f)
            t.write(f"{n}.zft\t{mmh3.hash64(n.encode(), signed=False)[0]:016x}\n")
    meta = dst/"changesets/ccs_core_vehicle_nonrpf.meta"; x = meta.read_bytes()
    items = "".join(f"<Item><filename>common:/sdk_addons/{n}.zft</filename><fileType>STREAMING_FILE</fileType></Item>" for n in files)
    meta.write_bytes(x.replace(b"</fileList>", items.encode()+b"</fileList>"))
    index = json.loads((dst/"index.json").read_text())
    index["stagedFiles"] = {p: hashlib.sha256((dst/p).read_bytes()).hexdigest() for p in [*index["stagedFiles"], *(f"sdk_addons/{n}.zft" for n in files)]}
    (dst/"index.json").write_text(json.dumps(index, indent=2))
    print("own part", key, "slot", todo[0][10:], "model", new, *(len(f) for f in files.values()), "bytes")


if __name__ == "__main__":
    main()
