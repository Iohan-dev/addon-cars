"""Leaves registration records of single cars out of a built startup set (study 1, experiment E007).
Usage: leaveout.py SET NEWSET CAR=WHAT[+WHAT...]...    WHAT is one of:
  type family body part look recipes object wheels   that record of the vehicle table is no longer listed in its root
  changeset                                          the car's three model files are not named in the changeset
  profile                                            no driving profile under the car's name (its key is changed)
  base hi mid info handling                          that file is not registered with the streaming system
       leaveout.py --list SET CAR                    the records the root lists for a car
The records stay in the file, only the root's list gets shorter; that is what an add-on adds to it.
Files are left out by the loader mod: run.py reads `leaveout.json`."""
import hashlib, json, shutil, struct, sys, zlib
from pathlib import Path
import mmh3
import locations
from late_vehicle_package import address, directory, hash32, model, system, u
from fastpack import pack

# structure of the record: (name here, where its owner is named, how)
KINDS = {0xe59aa857: "type", 0x78814510: "family", 0x77f2b89e: "body", 0x0caef606: "part", 0x51019114: "look",
         0xfc1c7000: "recipes", 0x35113883: "object", 0x06b510a2: "wheels"}
FILES = {"base": ".zft", "hi": "_hi.zft", "mid": "_mid.zft", "info": "_vehicleinfostr.zmt", "handling": "_handlinginfo.zmt"}


def h64(s):
    return mmh3.hash64(s.encode(), signed=False)[0]


def owned(body, car):
    """(kind, place in the root's list, reference) of every record that belongs to the car"""
    t = directory(body)
    _, root = address(u("I", body, 32), t, 56)
    n, _, vec = struct.unpack_from("<IIQ", body, root+40)
    _, at = address(vec, t, n*8)
    refs = struct.unpack_from(f"<{n}Q", body, at)
    known = [(i, r, KINDS.get(t[(r & 4095)-1][0])) for i, r in enumerate(refs)]
    rows = [(k, i, r, address(r, t, 1)[1]) for i, r, k in known if k]
    me = h64(car); out = []
    family = [u("I", body, a+8) for k, i, r, a in rows if k == "family" and u("Q", body, a+24) == me]
    bodies = [u("I", body, a+8) for k, i, r, a in rows if k == "body" and u("Q", body, a+32) == me]
    typ = model(body, t, car)[0]
    for k, i, r, a in rows:
        if k == "part":
            c, p = struct.unpack_from("<IQ", body, a+36)
            keys = struct.unpack_from(f"<{c}I", body, address(p, t, 4*c)[1]) if c else ()
            mine = any(b in keys for b in bodies)
        else:
            mine = {"type": a == typ, "family": u("Q", body, a+24) == me, "body": k == "body" and u("Q", body, a+32) == me,
                    "look": u("I", body, a+16) in family, "recipes": k == "recipes" and u("Q", body, a+24) == me,
                    "object": u("Q", body, a+8) == me, "wheels": u("Q", body, a+8) == me}[k]
        if mine:
            out.append((k, i, r))
    return out, (root, at, n)


def without(body, places):
    """the body with these places taken out of the root's list"""
    b = bytearray(body); t = directory(body)
    _, root = address(u("I", body, 32), t, 56)
    n, cap, vec = struct.unpack_from("<IIQ", body, root+40)
    _, at = address(vec, t, n*8)
    refs = [r for i, r in enumerate(struct.unpack_from(f"<{n}Q", body, at)) if i not in places]
    b[at:at+n*8] = struct.pack(f"<{len(refs)}Q", *refs)+bytes(8*len(places))
    struct.pack_into("<II", b, root+40, len(refs), cap-len(places))
    return bytes(b)


def main():
    if sys.argv[1] == "--list":
        body = zlib.decompressobj().decompress((Path(sys.argv[2])/"startup.deflate").read_bytes())
        for k, i, r in owned(body, sys.argv[3])[0]:
            print(f"{k:8} place {i} reference {r:#x}")
        return
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    if dst.exists():
        sys.exit(f"{dst} exists")
    index = json.loads((src/"index.json").read_text())
    body = zlib.decompressobj().decompress((src/"startup.deflate").read_bytes())
    meta = (src/"changesets/ccs_core_vehicle_nonrpf.meta").read_bytes()
    catalog = bytearray((src/"sdk_addons/vehiclehandling.zmt").read_bytes())
    places, files, undeclared, said = set(), [], [], {}
    for spec in sys.argv[3:]:
        car, what = spec.split("=")
        if car not in index["models"]:
            sys.exit(f"no {car} in the set")
        have = owned(body, car)[0]
        for w in what.split("+"):
            if w in FILES:
                files.append(car+FILES[w])
            elif w == "changeset":
                for s in ("", "_hi", "_mid"):
                    row = f"<Item><filename>common:/sdk_addons/{car}{s}.zft</filename><fileType>STREAMING_FILE</fileType></Item>".encode()
                    if meta.count(row) != 1:
                        sys.exit(f"{car}{s} not declared once")
                    meta = meta.replace(row, b""); undeclared.append(f"{car}{s}.zft")
            elif w == "profile":
                key = struct.pack("<I", hash32(car))
                if catalog.count(key) < 1:
                    sys.exit("no profile key")
                said["profile keys"] = catalog.count(key)
                catalog = catalog.replace(key, struct.pack("<I", hash32(car+"_none")))
            else:
                found = [i for k, i, _ in have if k == w]
                if not found:
                    sys.exit(f"{car} has no {w}")
                places.update(found); said[f"{car} {w}"] = len(found)
    shutil.copytree(src, dst)
    if places:
        body = without(body, places)
        (dst/"startup.deflate").write_bytes(pack(body))
        index["body"] = hashlib.sha256(body).hexdigest()
    (dst/"changesets/ccs_core_vehicle_nonrpf.meta").write_bytes(meta)
    (dst/"sdk_addons/vehiclehandling.zmt").write_bytes(catalog)
    index["handlingDigest"] = hashlib.sha256(catalog).hexdigest()
    index["stagedFiles"] = {p: hashlib.sha256((dst/p).read_bytes()).hexdigest() for p in index["stagedFiles"]}
    (dst/"index.json").write_text(json.dumps(index, indent=2))
    (dst/"leaveout.json").write_text(json.dumps({"unregistered": files, "undeclared": undeclared, "spec": sys.argv[3:]}, indent=1))
    print("left out:", ", ".join(sys.argv[3:]), said)


if __name__ == "__main__":
    main()
