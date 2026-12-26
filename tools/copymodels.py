"""Copies the model files (.zft: base, _mid, _hi) of any stock vehicle out of levels.rpf, read-only, to the donor folder, with the
skeleton of the _hi file as MODEL.json. Usage: copymodels.py MODEL... ; copymodels.py --check compares with files already there.
The stored form is 16 zero bytes, then zlib streams at multiples of 16; the first ones are the virtual section."""
import hashlib, json, re, struct, subprocess, sys, zlib
from concurrent.futures import ThreadPoolExecutor
import mmh3
from locations import CLONE, DONORS, EXE, GAME, ROOT, WORK
from resource_packer import ResourcePacker
import reference_data as rd
RTREAD, ARCHIVE = ROOT/"tools/rtread/target/release/rtread", GAME/"levels.rpf"
rtread = lambda base, *a: subprocess.run([RTREAD, EXE, ARCHIVE, base, *map(str, a)], capture_output=True, text=True, check=True).stdout


def fragment(b, size):
    at, q = 16, []
    while at < len(b) and b[at] == 0x78:
        d = zlib.decompressobj(); body = d.decompress(b[at:]); assert d.eof
        q.append(body); at = (len(b)-len(d.unused_data)+15) & ~15
    for v in range(1, len(q)):  # the block map in the virtual section says how many streams belong to it
        s = b"".join(q[:v]); root, p = struct.unpack_from("<QQ", s); m = p & 0xfffffff
        if not root and p >> 28 == 5 and m+10 <= len(s) and s[m+8] == v and s[m+9] == len(q)-v:
            return ResourcePacker.stored_vehicle_fragment(s, b"".join(q[v:]))
    raise ValueError("no block map")


def copy(row):
    base, number, name, size = row; raw = WORK/f"{names[name]}.fragment"
    rtread(base, "raw", number, raw); f = fragment(raw.read_bytes(), int(size)); raw.unlink(); to = DONORS/(names[name]+".zft")
    if check:
        return f"{names[name]}: {'same as the copy' if to.read_bytes() == f else 'DIFFERENT'}"
    to.write_bytes(f)
    return f"{names[name]}: {len(f)} bytes, {hashlib.sha256(f).hexdigest()[:16]}"


if __name__ == "__main__":
    check = "--check" in sys.argv; cars = [a for a in sys.argv[1:] if a[0] != "-"]
    names = {f"{mmh3.hash64((c+t).encode(), signed=False)[0]:016x}": c+t for c in cars for t in ("", "_mid", "_hi")}
    found = re.findall(r"base (\S+) row (\d+) name (\S+) off \S+ stored (\d+)", rtread("0", "find", *names))
    with ThreadPoolExecutor() as pool:
        print(*sorted(pool.map(copy, found)), sep="\n")
    print(len(found), "of", len(names), "files")
    if not check:
        src = (CLONE/"compiler/reference_data.py").read_text()  # its wheel tolerance is pinned per known donor; try wider ones
        for c in cars:
            for tol in ("2e-6", "1e-5", "5e-5", "3e-4", "3e-3", "3e-2"):
                ns = {"__name__": "rdx", "__file__": rd.__file__}
                exec(compile(src.replace('.get(path.stem.split("_")[0],2e-6)', '.get("",%s)' % tol), "rd", "exec"), ns)
                try:
                    e = ns["extract"](DONORS/(c+"_hi.zft")); (DONORS/(c+".json")).write_text(json.dumps(e))
                    print(c, "joints", len(e["drawable"]["skeleton"]), "wheel tolerance", tol); break
                except Exception as x:
                    err = f"{type(x).__name__}: {x}"
            else:
                print(c, "skeleton not readable by Vehicle Forge:", err)
