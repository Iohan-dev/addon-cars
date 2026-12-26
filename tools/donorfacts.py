"""Everything Vehicle Forge must know about a stock vehicle to build on it, found in the game's own archives. Read-only for the game.

  donorfacts.py OUT.json MODEL...              model files, info, handling, component catalog, counts, year and make -> OUT.json
  donorfacts.py OUT.json MODEL... --install    also puts the files into the current Vehicle Forge workspace (LOCALAPPDATA) as references

Model files must have been copied before (copymodels.py). Vehicle Forge with forge/any-donor.patch reads OUT.json from VF_DONORS.
Donor data stays private."""
import hashlib, json, os, re, struct, subprocess, sys, zlib
from pathlib import Path
import mmh3
from locations import DONORS, EXE, GAME, ROOT
import startup_package as sp
import hingefacts
from late_vehicle_package import directory, hash32, model, system, u

RTREAD = ROOT/"tools/rtread/target/release/rtread"
h64 = lambda s: mmh3.hash64(s.encode(), signed=False)[0]
sha = lambda b: hashlib.sha256(b).hexdigest()


def streams(f, at, n, p=0):
    f.seek(at); b = f.read(n); out = []
    while p < n and b[p] == 0x78:
        d = zlib.decompressobj(); body = d.decompress(b[p:]); end = n-len(d.unused_data)
        out.append((at+p, end-p, body)); p = (end+15) & ~15
    return out


def packs():
    """name hash -> (place, stored size) of the entries of packs.rpf (packlist.txt, written by setup.sh)"""
    out = {}
    for l in open(DONORS/"packlist.txt"):
        if m := re.match(r"row (\d+) off (0x\w+) stored (\d+) unpacked (\d+).*? c1=(\w+)", l):
            out[int(m[5], 16)] = 0x8ac6000+int(m[2], 16), int(m[3])
    return out


def catalog(car):
    """The component catalog that names the car, from the archive its model files are in. Several cars can share one."""
    rt = lambda *a: subprocess.run([RTREAD, EXE, GAME/"levels.rpf", *a], capture_output=True, text=True, check=True).stdout
    base = re.search(r"base (0x\w+)", rt("0", "find", f"{h64(car):016x}"))[1]
    with open(GAME/"levels.rpf", "rb") as f:
        for m in re.finditer(r"row (\d+) off (0x\w+) stored (\d+) unpacked (\d+) .*res None", rt(base, "list")):
            at = int(base, 16)+int(m[2], 16); q = streams(f, at, int(m[3])); b = b"".join(x[2] for x in q)
            if b[:4] == b"PSIN" and struct.pack("<Q", h64(car)) in b:
                return at, len(q), b
    raise SystemExit(f"{car}: no component catalog")


def pools(cat):
    end, = struct.unpack_from(">I", cat, 4); rows = [struct.unpack_from("<IIQ", cat, 8+16*i) for i in range(16)]
    rows = rows[:next(i for i, x in enumerate(rows) if x[2] != 0xaaaaaaaaaaaaaaaa)]; at = 8+16*len(rows)+8; at = (at+15) & ~15; out = {}
    for kind, n, _ in rows:
        out[kind] = cat[at:at+n]; at = (at+n+15) & ~15
    assert at == end, (at, end)
    return out


def facts(car):
    with open(GAME/"packs.rpf", "rb") as f:
        rows = packs(); (at, n), (at2, n2) = rows[h64(car+"/vehicleinfostr")], rows[h64(car+"/handlinginfo")]
        info = b"".join(x[2] for x in streams(f, at, n, 16)); hand = streams(f, at2, n2, 16)
        f.seek(sp.ENTRY); table = zlib.decompress(f.read(sp.STORED))
    (DONORS/f"{car}-info.bin").write_bytes(info)
    t = directory(info); root = next(p for k, _, p in t if k == 0xd25ffb01); at3, count, cat = catalog(car); p = pools(cat)
    body, = (p[0x35113883][i:i+176] for i in range(0, len(p[0x35113883]), 176) if u("Q", p[0x35113883], i+8) == h64(car))
    d = directory(table); row, _ = model(table, d, car)
    return dict(pins=[sha((DONORS/f"{car}{s}.zft").read_bytes()) for s in ("_hi", "_mid", "")]+[sha(info), sha(hand[0][2])], handling=hand[0][:2], handlingSize=len(hand[0][2]),
                catalog=dict(at=(at3, count), sha256=sha(cat), short=0xccc5bbe5 not in p), counts=(u("I", info, system(root)+40), u("I", body, 112), u("I", body, 164)),
                hinges=hingefacts.table(car) if car not in hingefacts.NO_DOORS else {}, shortInfo=len(t) == 13, yearMake=(u("i", table, row+20), u("I", table, row+180)))


def install(cars):
    import reference_data, project
    index = reference_data.settings(project.HOME); obj = json.loads(index.read_text()); to = Path(obj["source"])
    for car in cars:
        for s in ("", "_hi", "_mid"):
            (to/f"{car}{s}.zft").write_bytes((DONORS/f"{car}{s}.zft").read_bytes()); obj["records"][f"{car}{s}.zft"] = reference_data.extract(to/f"{car}{s}.zft")
        (to/f"{car}-info.bin").write_bytes((DONORS/f"{car}-info.bin").read_bytes())
    index.write_text(json.dumps(obj)); print("references of", *cars, "put into", to)


if __name__ == "__main__":
    out, cars = Path(sys.argv[1]), [a for a in sys.argv[2:] if a[0] != "-"]; known = json.loads(out.read_text()) if out.is_file() else {}
    if "--install" not in sys.argv:
        known |= {c: facts(c) for c in cars}; out.write_text(json.dumps(known, indent=1)+"\n")
        for c in cars:
            print(c, {k: v for k, v in known[c].items() if k not in ("pins", "hinges")})
    else:
        install(cars)
