"""Test only: puts one or more models into a street group, for the in-memory override of one entry of data.rpf (street groups, row 101).
Usage: streets.py GROUP MODEL[,MODEL] CHANCE OUT        MODEL: name of a registered add-on; CHANCE: the stock models have 1 each
The archive is read, never written. The entry keeps its size, as the archive's table fixes it: the longer list takes the place of a
list that no schedule uses, and the changed 64 KiB parts are packed again into exactly the room they had."""
import ctypes, ctypes.util, hashlib, struct, subprocess, sys, tempfile, zlib
from pathlib import Path
import mmh3
import meta
import schedule
from locations import DONORS, EXE, GAME, ROOT

ROW, AT, STORED, PLAIN = 101, 0x1acbd000, 69520, 1705008
STOCK = "e1aa4747074689e48a56cbf3125afb94b228e4c2ea83413ecc23dc8edb4bbabe"
KIND, LIST, WIDTH, MODEL, CHANCE = meta.kind_of("CAmbientVehicleModelSet"), 16, 72, "acec22be", "18514390"
PART = 1 << 16
r16 = lambda n: (n+15) & ~15


def parts(packed):
    """[(place, length)] of the zlib streams the entry is made of, and the data"""
    p, out, rows = 0, b"", []
    while len(out) < PLAIN:
        z = zlib.decompressobj(); out += z.decompress(packed[p:]); n = len(packed)-p-len(z.unused_data); rows.append((p, n)); p = r16(p+n)
    assert p == len(packed) and len(out) == PLAIN
    return rows, out


def pack(data, room):
    """zlib stream of data that fills `room` bytes when rounded up to 16; None if it takes more"""
    lib = ctypes.CDLL(ctypes.util.find_library("deflate")); lib.libdeflate_alloc_compressor.restype = ctypes.c_void_p  # packs tighter than zlib and 7-Zip
    lib.libdeflate_zlib_compress.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t]; lib.libdeflate_zlib_compress.restype = ctypes.c_size_t
    buf = ctypes.create_string_buffer(room+4096); n = lib.libdeflate_zlib_compress(lib.libdeflate_alloc_compressor(12), data, len(data), buf, len(buf)); best = buf.raw[:n]
    if not n or r16(n) > room:
        return None
    # empty stored blocks (5 bytes each) in front lengthen the stream without changing the data
    k = 0
    while r16(len(best)+5*k) < room:
        k += 1
    s = b"\x78\xda"+b"\x00\x00\x00\xff\xff"*k+best[2:]
    assert r16(len(s)) == room and zlib.decompress(s) == data
    return s+bytes(room-len(s))


def main():
    group, models, chance, out = sys.argv[1], sys.argv[2].split(","), float(sys.argv[3]), Path(sys.argv[4]); k = len(models)
    with open(GAME/"data.rpf", "rb") as f:
        f.seek(AT); stored = f.read(STORED)
    assert hashlib.sha256(stored).hexdigest() == STOCK, "another game version"
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([ROOT/"tools/rtread/target/release/rtread", EXE, GAME/"data.rpf", "0", "raw", str(ROW), t+"/raw"], check=True, capture_output=True)
        packed = Path(t+"/raw").read_bytes()
    rows, plain = parts(packed); b = meta.Body(plain); f = {x["name"]: x["at"] for x in meta.S[meta.S[KIND]["fields"][1]["item"]["of"]]["fields"]}
    at = {b.record(KIND, o)["acec22be"]: o for o in b.rows(KIND)}
    place = lambda o: (lambda r, n: (meta.address(r, b.t, n*WIDTH)[1], n))(*b.u("QH", o+LIST)); mine, n = place(at[group])
    named = {f"{g:08x}" for r in schedule.cycle().values() for _, _, gs in r for g, _ in gs}; free = [g for g, o in at.items() if g not in named and g != group and b.u("H", o+LIST+8)[0] >= n+k]
    for spare in free:  # the first whose part still fits when packed again
        there, room = place(at[spare]); new = bytearray(plain); extra = there+n*WIDTH
        new[there:extra] = plain[mine:mine+n*WIDTH]
        new[mine:mine+n*WIDTH] = bytes(n*WIDTH)  # nothing points to the old list any more; empty, it leaves room for the packed bytes
        for i, model in enumerate(models):
            row = extra+i*WIDTH; new[row:row+WIDTH] = plain[mine:mine+WIDTH]
            struct.pack_into("<Q", new, row+f[MODEL], mmh3.hash64(model.encode(), signed=False)[0]); struct.pack_into("<f", new, row+f[CHANCE], chance)
        for o in (at[group], at[spare]):
            new[o+LIST:o+LIST+8] = plain[at[spare]+LIST:at[spare]+LIST+8]; struct.pack_into("<HH", new, o+LIST+8, n+k, room)
        done, changed = bytearray(packed), [i for i in range(len(rows)) if new[i*PART:(i+1)*PART] != plain[i*PART:(i+1)*PART]]
        again = {i: pack(bytes(new[i*PART:(i+1)*PART]), r16(sum(rows[i]))-rows[i][0]) for i in changed}
        if all(again.values()):
            break
    else:
        sys.exit("no list to spare that fits")
    for i, z in again.items():
        done[rows[i][0]:rows[i][0]+len(z)] = z
    print(f"list of {spare} used, parts packed again: {changed}")
    assert parts(bytes(done))[1] == new
    # the game deciphers what it reads: the same mask goes over our bytes
    ours = bytes(d ^ a ^ c for d, a, c in zip(done, stored, packed)); assert len(ours) == STORED; out.write_bytes(ours)
    B = meta.Body(bytes(new), models); r = B.record(KIND, at[group]); total = sum(m[CHANCE] for m in r["b6b16457"])
    print(f"group {group}:", *(f"{m[MODEL]} {m[CHANCE]/total:.0%}" for m in r["b6b16457"])); print("sha256", hashlib.sha256(ours).hexdigest())


if __name__ == "__main__":
    main()
