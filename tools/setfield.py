"""Changes single metadata fields of single cars in a built startup set, to test one field at a time.
Usage: setfield.py SET NEWSET CAR:RECORD.PATH=VALUE... | @FILE
       setfield.py --show SET CAR RECORD [WORD]      paths and values, as meta.py prints them
RECORD: type, look, recipes (all of them), family, body, part, object, wheels (vehicle table) or handling (driving profile).
PATH uses the names of meta.py, e.g. type.dirtLevelMax=0  handling.Chassis.fMass=3000  handling.Suspension.a7494918[0].fSuspensionLowerLimit=-0.2
VALUE: number, (x,y,z) with commas, or a name: enum entry, or a text that is hashed; @CAR takes the value of that stock car.
CAR:surface.59,60=42725904 gives part numbers another material in the add-on's own vehicleinfostr (surfaces.py lists them).
CAR:lamp.taillight_l=221,8,0 sets first glow point, number of points and flag (0 bulb, 262144 strip) of a lamp (stations.py).
A list is emptied with []: type.b6b97572.Required=[]
A whole list can be taken from another record of the same kind: look.defaultMods=@@NAME (NAME is the hash of that look).
What an add-on shares with stock cars is copied first (driving profile) or refused (vehicle table), so stock cars keep their values."""
import hashlib, json, os, re, shutil, struct, sys, zlib
from pathlib import Path
import mmh3
import locations
import handling_catalog as hc
import surfaces
from fastpack import STORED, pack
from late_vehicle_package import address, model
from leaveout import owned
from meta import D, FMT, N, S, VEC, Body, joaat, kind_of, startup
from schema import nm
from locations import GAME


class At:
    def __init__(self, v, o, f, w, via):
        self.v, self.o, self.f, self.w, self.via = v, o, f, w, via


class Places(Body):
    """Body whose values remember where they are stored and through which pointers they were reached"""
    via = ()

    def value(self, f, o, depth=0, width=None):
        t, s = f["type"], f["sub"]
        if t == "struct" and not s or t == "array" and "len" in f and s not in (0, 10):
            return super().value(f, o, depth, width)
        if t == "struct" or t == "array" and s in (0, 10) and f["item"]:
            old = self.via
            size = f["n"] if t == "array" else 0
            count = 0
            if t == "array":
                cap, count, r = self.u("IIQ", o) if s == 10 else (lambda r, n, c: (c, n, r))(*self.u("QHH", o))
            elif self.u("Q", o)[0]:
                k, _ = address(self.u("Q", o)[0], self.t, 1); size, count = S.get("%08x" % k, {"size": 0})["size"], 1
            self.via = old+((o+(8 if t == "array" and s == 10 else 0), size*count),)
            try:
                return super().value(f, o, depth, width)
            finally:
                self.via = old
        return At(super().value(f, o, depth, width), o, f, width, self.via)


def leaves(r, pre=""):
    for h, v in r.items():
        if h == "#":
            continue
        n = pre+N.get(int(h, 16), h)
        if isinstance(v, dict):
            yield from leaves(v, n+".")
        elif isinstance(v, list):
            for i, x in enumerate(v):
                if isinstance(x, dict):
                    yield from leaves(x, f"{x['#'].removesuffix('HandlingData')}." if "#" in x and pre == "" else f"{n}[{i}].")
                elif isinstance(x, At):
                    yield f"{n}[{i}]", x
        elif isinstance(v, At):
            yield n, v


def coded(f, w, text):
    """the bytes of a value given as text"""
    t, s = f["type"], f["sub"]
    if t == "bool":
        return bytes([int(text)])
    if t in FMT:
        return struct.pack("<"+FMT[t], float(text) if t.startswith("float") or t == "double" else int(text, 0))
    if t in VEC:
        v = [float(x) for x in text.strip("()").split(",")]
        assert len(v) == VEC[t]; return struct.pack(f"<{len(v)}f", *v)
    h = lambda x, bits: int(x, 16) if re.fullmatch("[0-9a-f]{%d}" % (bits//4), x) else joaat(x) if bits == 32 else mmh3.hash64(x.encode(), signed=False)[0]
    if t == "string" and s in (7, 8, 11):
        return struct.pack("<I", h(text, 32) if text else 0)
    if t == "string" and s == 14:
        return struct.pack("<Q", h(text.lstrip("#"), 64) if text else 0)
    if t == "enum":
        rows = {nm(N, b): a for a, b in D["enums"].get(f["of"], [])}
        return (rows[text] if text in rows else int(text)).to_bytes(w or 4, "little", signed=True)
    if t == "bitset":
        rows = {nm(N, b): a for a, b in D["enums"].get(f["of"], [])}
        return struct.pack("<I", int(text, 0) if re.match("[0-9]", text) else sum(1 << rows[x] for x in text.split("|") if x))
    raise SystemExit(f"can't write a {t}.{s}")


ENTRY = kind_of("CHandlingEntry")


def coded_hash(text):
    return int(text, 16) if re.fullmatch("[0-9a-f]{8}", text) else joaat(text)


def handling_row(b, car):
    f = next(f for f in S[ENTRY]["fields"] if N.get(int(f["name"], 16)) == "HandlingName")
    return next(o for o in b.rows(ENTRY) if b.u("I", o+f["at"])[0] == joaat(car))


def rows(b, car, record):
    """(structure, offset) of the car's records of this kind"""
    if record == "handling":
        return [(ENTRY, handling_row(b, car))]
    if record == "object":  # by the name of the model alone: a workshop part has such a record too, but no vehicle
        me = mmh3.hash64(car.encode(), signed=False)[0]; return [("35113883", o) for o in b.rows("35113883") if b.u("Q", o+8)[0] == me]
    have = [r for k, _, r in owned(b.b, car)[0] if k == record]
    out = []
    for r in have:
        k, at = address(r, b.t, 1); out.append(("%08x" % k, at))
    return out


def grown(data, pool, extra):
    """the handling file with these bytes at the end of a pool (numbered from 1), and their place in the pool"""
    blocks = hc.split(data); at = len(blocks[pool]); blocks[pool] += extra
    end = struct.unpack_from(">I", data, 4)[0]
    out = bytearray(data[:0x790])
    for i, block in blocks.items():
        struct.pack_into("<I", out, 12+(i-1)*16, len(block)); out += bytes(-len(out) % 16)+block
    struct.pack_into(">I", out, 4, len(out))
    return bytes(out+data[end:]), at


def set_handling(data, car, path, text):
    while True:  # one turn per shared level on the way to the value
        b = Places(data); at = dict(leaves(b.record(ENTRY, handling_row(b, car)))).get(path)
        if at is None:
            raise SystemExit(f"{car} has no handling.{path}")
        shared = None
        for where, size in at.via[2:]:  # the list of parts and the parts are the add-on's own already
            ref, = b.u("Q", where)
            if size and data.count(struct.pack("<Q", ref)) > 1:
                shared = where, size, ref; break
        if not shared:
            break
        where, size, ref = shared
        k, src = address(ref, b.t, size); pool = ref & 4095
        base = b.pool(pool)[1]; owner = next(i for i, (_, n, p) in enumerate(b.t, 1) if b.pool(i)[1] <= where < b.pool(i)[1]+n)
        inside = where-b.pool(owner)[1]
        data, new = grown(data, pool, data[src:src+size])
        b = Places(data); out = bytearray(data)
        struct.pack_into("<Q", out, b.pool(owner)[1]+inside, pool | new << 20)
        data = bytes(out)
    new = coded(at.f, at.w, text)
    return data[:at.o]+new+data[at.o+len(new):], at.v


def main():
    if sys.argv[1] == "--show":
        s, car, record = Path(sys.argv[2]), sys.argv[3], sys.argv[4]
        b = Places((s/"sdk_addons/vehiclehandling.zmt").read_bytes() if record == "handling" else
                   zlib.decompressobj().decompress((s/"startup.deflate").read_bytes()), [car])
        for i, (k, o) in enumerate(rows(b, car, record)):
            for p, a in leaves(b.record(k, o)):
                if len(sys.argv) < 6 or sys.argv[5].lower() in p.lower():
                    print(f"{record}[{i}] {p} = {a.v}")
        return
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    if dst.exists():
        sys.exit(f"{dst} exists")
    index = json.loads((src/"index.json").read_text())
    body = zlib.decompressobj().decompress((src/"startup.deflate").read_bytes()); old = body
    catalog = (src/"sdk_addons/vehiclehandling.zmt").read_bytes(); said = []; files = {}
    specs = [s for a in sys.argv[3:] for s in (Path(a[1:]).read_text().split() if a[0] == "@" else [a])]  # @FILE: one option per line
    for spec in specs:
        car, record, path, text = re.fullmatch(r"(\w+):(\w+)\.([^=]+)=(.*)", spec).groups()
        if car not in index["models"] and not (record == "object" and (src/f"sdk_addons/{car}.zft").is_file()):
            sys.exit(f"no {car} in the set")
        if record == "surface":
            p = src/f"sdk_addons/{car}_vehicleinfostr.zmt"; b = files.setdefault(p.name, bytearray(p.read_bytes())); at, _ = surfaces.place(bytes(b[16:]))
            for i in map(int, path.split(",")):
                was, = struct.unpack_from("<I", b, 16+at+12*i); struct.pack_into("<I", b, 16+at+12*i, coded_hash(text)); said.append(f"{car} surface.{i}: {was:08x} -> {text}")
                print(said[-1])
            continue
        if record == "lamp":  # row of the lamp table; the compiler puts the table (banks of 272 bytes) where the record points
            b = Places(body); out = bytearray(body); (k, o), = rows(b, car, "object")
            field = next(f for f in S[k]["fields"] if N.get(int(f["name"], 16), f["name"]) == "coronaLUT")
            start = address(b.u("Q", o+field["at"]+8)[0], b.t, 1)[1]; at = body.find(struct.pack("<II", joaat(path), 0), start, start+272*b.u("I", o+field["at"])[0])
            if at < 0:
                sys.exit(f"{car} has no lamp {path}")
            was = struct.unpack_from("<HHI", body, at+8); struct.pack_into("<HHI", out, at+8, *map(int, text.split(","))); body = bytes(out)
            said.append(f"{car} lamp.{path}: {was} -> {text}"); print(said[-1]); continue
        if text == "[]":  # pointer and count to zero; the path may go through structures that lie in the record itself
            b = Places(body); out = bytearray(body); (k, at), = rows(b, car, record)
            for i, word in enumerate(steps := path.split(".")):
                f = next(f for f in S[k]["fields"] if N.get(int(f["name"], 16), f["name"]) == word); at += f["at"]
                if i < len(steps)-1:
                    assert f["type"] == "struct" and not f["sub"], f"{word} is no structure in the record"
                    k = f["of"]
            assert f["type"] == "array" and f["sub"] in (0, 10), f"{word} is no list"
            out[at:at+16] = bytes(16); body = bytes(out); said.append(f"{car} {record}.{path}: emptied"); print(said[-1]); continue
        if text.startswith("@@"):  # the list of another look, by its place
            b = Places(body); out = bytearray(body); (k, o), = rows(b, car, record)
            f = next(f for f in S[k]["fields"] if N.get(int(f["name"], 16), f["name"]) == path)
            name = next(f for f in S[k]["fields"] if N.get(int(f["name"], 16)) == "name")
            other = next(x for x in b.rows(k) if b.u("I", x+name["at"])[0] == int(text[2:], 16))
            out[o+f["at"]:o+f["at"]+16] = body[other+f["at"]:other+f["at"]+16]; body = bytes(out)
            said.append(f"{car} {record}.{path}: list of {text[2:]}"); print(said[-1]); continue
        if text.startswith("@"):  # the value a stock car has there
            donor = text[1:]
            if record == "handling":
                b = Places(hc.original(GAME/"data.rpf")); r = [(ENTRY, handling_row(b, donor))]
            else:
                b = Places(startup())
                r = [("e59aa857", model(b.b, b.t, donor)[0])] if record == "type" else rows(b, donor, record)
            a = dict(leaves(b.record(*r[0])))[path]
            raw = b.b[a.o:a.o+len(b.b[a.o:a.o+(b.size(a.f) if a.f["type"] != "enum" else a.w or 4)])]
            text = f"{donor}'s {a.v}"
        else:
            raw = None
        if record == "handling":
            if raw is not None:
                sys.exit("@CAR is for the vehicle table only")
            catalog, was = set_handling(catalog, car, path, text)
        else:
            b = Places(body); out = bytearray(body); was = None
            for k, o in rows(b, car, record):
                a = dict(leaves(b.record(k, o))).get(path)
                if a is None:
                    continue
                # a list whose address stands only once in the table belongs to this record alone
                if a.via and record not in ("object", "wheels") and any(size and body.count(body[at:at+8]) > 1 for at, size in a.via):
                    sys.exit(f"{path} is shared with stock cars")
                new = raw if raw is not None else coded(a.f, a.w, text)
                out[a.o:a.o+len(new)] = new; was = a.v
            if was is None:
                sys.exit(f"{car} has no {record}.{path}")
            body = bytes(out)
        said.append(f"{car} {record}.{path}: {was} -> {text}"); print(said[-1])
    shutil.copytree(src, dst)
    for name, b in files.items():
        (dst/"sdk_addons"/name).write_bytes(b)
    if body != old or not os.environ.get("VR_DRAFT") and (src/"startup.deflate").stat().st_size != STORED:   # a draft gets its final size
        (dst/"startup.deflate").write_bytes(pack(body)); index["body"] = hashlib.sha256(body).hexdigest()
    catalog = hc.framed(bytearray(catalog))
    (dst/"sdk_addons/vehiclehandling.zmt").write_bytes(catalog); index["handlingDigest"] = hashlib.sha256(catalog).hexdigest()
    index["stagedFiles"] = {p: hashlib.sha256((dst/p).read_bytes()).hexdigest() for p in index["stagedFiles"]}
    (dst/"index.json").write_text(json.dumps(index, indent=2)); (dst/"setfield.json").write_text(json.dumps(said, indent=1))


if __name__ == "__main__":
    main()
