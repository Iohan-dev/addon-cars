"""Read-only: the game's sound records of vehicles, in the table audio.rpf keeps for them (stock.py-style copy: DONORS/arch/audio/game_common.rel).
Usage: soundrec.py                 the table in numbers, and which field of a vehicle's type record leads to a sound record
       soundrec.py CAR...          record, slots and engine recordings of these cars (a name or a hash)
       soundrec.py --compare A B   slots in which two cars differ
       soundrec.py --way CAR...   from a car's engine down to the recordings in audio.rpf (second table: sounds_common.rel)
       soundrec.py --run DIR...    which record the game gave each car in these runs (lines "soundrecord" of the test mod)
       soundrec.py --set DIR CAR... the names an add-on in a built startup set gives, and what they lead to
Layout after public notes (Puyodead1/gta6-reverse-engineering docs/audio_rel_format.md, DVS-code/Vice-City-Studio sounds.rs), checked here."""
import collections, functools, struct, sys, zlib
from pathlib import Path
import numpy as np
from locations import DONORS
from schema import joaat, names

CAR, ALIAS = 9, 218
CARS = 0xfe43d92c  # the object that lists every car
NOTHING = 0x04d1d670  # what a silent slot holds
PARTS = ("engine under load", "exhaust under load", "engine coasting", "exhaust coasting", "engine idling", "exhaust idling")  # byte +5 of an engine's groups
GROUP = 68
BANKS = ("sfx/core.vehicles.engines", "sfx/core.vehicles", "sfx/core.resident")
SLOTS = ("engine horn siren alarm brakes doors wheels suspension collision damage transmission turbo supercharger wind rain water interior clatter windows lights "
         "wipers radio passby occlusion reflections fire explosion enginedamage enginecooling electricengine convertibleroof bicycledrivetrain reversewarning").split()
SLOT = {joaat(s): s for s in SLOTS}


class Table:
    def __init__(self, path, sounds=False):
        self.d = d = Path(path).read_bytes(); u = lambda o: struct.unpack_from("<I", d, o)[0]; self.u = u
        self.version, n = u(0), u(4); p = self.end = 8+n
        p += 4+u(p); p += 4+u(p)  # two tables of text or hashes
        def rows(p, width):
            n = u(p); assert p+4+n*width <= len(d), "another layout"
            return np.frombuffer(d, "<u4", n*width//4, p+4).reshape(n, width//4), p+4+n*width
        index, p = rows(p, 8); wide, p = rows(p, 12)
        a, p = rows(p, 4); b, p = rows(p, 4); c, p = (np.zeros((0, 1), "<u4"), p) if sounds else rows(p, 4); self.external, p = rows(p, 8); e, p = rows(p, 4)
        assert p == len(d), f"{len(d)-p} bytes left over"
        self.at = {int(h): 8+int(o) for h, o in index}
        self.wide = {int(x) | int(y) << 32: 8+int(o) for x, y, o in wide}
        self.starts = np.unique(np.append(index[:, 1]+8, self.end)); self.links = np.sort(e[:, 0]); self.name = {o: h for h, o in self.at.items()}
        self.lists = [len(x) for x in (a, b, c, e)]
        if sounds:  # places where a recording is named (bank, number); the second list names objects as the last one does
            self.recordings = np.sort(a[:, 0]); self.links = np.sort(np.concatenate([b[:, 0], e[:, 0]]))

    def size(self, o):
        return int(self.starts[np.searchsorted(self.starts, o, "right")])-o

    def named(self, o):
        """(place, hash) of every object this one names"""
        lo, hi = np.searchsorted(self.links, [o, o+self.size(o)])
        for p in self.links[lo:hi].tolist():
            i = self.u(p)
            if i < len(self.external):
                yield p, int(self.external[i, 0])

    def plays(self, o):
        """(bank, recording) this object names itself"""
        lo, hi = np.searchsorted(self.recordings, [o, o+self.size(o)])
        return [(self.u(p), self.u(p+4) & 0x1fffffff) for p in self.recordings[lo:hi].tolist()]

    def find(self, h):
        """offset of an object, aliases followed; None if there is none"""
        o = self.at.get(h); seen = 0
        while o is not None and self.d[o] == ALIAS and seen < 8:
            o = self.at.get(int(self.external[self.u(o+4), 0])); seen += 1
        return o

    def car(self, h):
        """{slot: object} of a car's record"""
        o = self.find(h)
        if o is None or self.d[o] != CAR:
            return None
        links = dict(self.named(o)); c = self.at[links[o+12]]; inside = dict(self.named(c)); out = {}
        for i in range(self.u(c+4)):
            p = c+8+8*i
            if p+4 in inside:
                out[self.u(p)] = inside[p+4]
        return out


@functools.cache
def table():
    return Table(DONORS/"arch/audio/game_common.rel")


def heard(objects, sounds, h):
    """{(bank, recording): part} of everything an object of the first table is heard with"""
    out, seen, todo = {}, set(), [(x, None) for _, x in objects.named(objects.at[h])] if h in objects.at else []
    while todo:
        x, part = todo.pop(); o = sounds.at.get(x)
        if o is None or (x, part) in seen:
            continue
        seen.add((x, part)); part = sounds.d[o+5] if sounds.d[o] == GROUP else part
        for r in sounds.plays(o):
            out[r] = part if out.get(r) is None else out[r]
        todo += [(y, part) for _, y in sounds.named(o)]
    return out


@functools.cache
def banks():
    """[(archive, entry name, place in audio.rpf, {recording numbers})] of the archives cars are heard from"""
    import re, subprocess
    import mmh3
    from locations import EXE, GAME, ROOT
    A = GAME/"audio.rpf"; rows = lambda at: [(int(o, 16), int(n), int(h, 16)) for o, n, h in re.findall(r"row \d+ off (0x\w+) stored (\d+) .*?c1=(\w+)",
        subprocess.run([ROOT/"tools/rtread/target/release/rtread", EXE, A, hex(at), "list"], capture_output=True, text=True, check=True).stdout)]
    want = {mmh3.hash64(b.encode(), signed=False)[0]: b for b in BANKS}; out = []
    with open(A, "rb") as f:
        for at, _, name in rows(0):
            for o, size, entry in rows(at) if name in want else ():
                f.seek(at+o); d = f.read(16)
                if d[:4] != b"ADAT":
                    continue
                flags, n = struct.unpack_from("<2I", d, 4); f.seek(at+o+16+4*(flags >> 22 & 1)+2*n*(flags >> 16 & 1)+(4+4*n)*(flags >> 21 & 1))
                out.append((want[name], entry, at+o, {x & 0x1fffffff for x in struct.unpack(f"<{n}I", f.read(4*n))}))
    return out


def types(raw):
    """(model, gameName, audioNameHash) of every vehicle type record"""
    from meta import N, S, Body, kind_of
    b = Body(raw); k = kind_of("CVehicleTypeData"); F = {N.get(int(x["name"], 16), x["name"]): x for x in S[k]["fields"]}; f = {n: x["at"] for n, x in F.items()}
    for o in b.rows(k):
        yield b.value(F["modelName"], o+f["modelName"]), b.u("I", o+f["gameName"])[0], b.u("I", o+f["audioNameHash"])[0]


def names_of(t, o, stock):
    """the record at this place of the file, by its 64-bit name's car or its 32-bit name"""
    known = {joaat(x): x for x in ("default_car", "default_bike")} | {joaat(x): x for x in stock.values()}
    h = t.name.get(o)
    return known.get(h, "no object there" if h is None else f"{h:08x}")


def main():
    a = sys.argv[1:]; N = names(); t = table(); show = lambda h: N.get(h) or SLOT.get(h) or f"{h:08x}"
    if not a:
        from meta import startup
        kinds = collections.Counter(t.d[o] for o in t.at.values()); print(f"version {t.version}: {len(t.at)} objects, {len(t.wide)} by 64-bit name, {len(t.external)} outside names, lists {t.lists}")
        cars = {h for h, o in t.at.items() if t.d[o] == CAR}; n = t.u(t.at[CARS]+4); print(f"car records {len(cars)}, in the list of cars {n}, aliases {kinds[ALIAS]}")
        T = list(types(startup())); print(f"{len(T)} vehicle types; audioNameHash set {sum(x[2] != 0 for x in T)}")
        G = [x for x in T if t.find(x[1]) is not None and t.d[t.find(x[1])] == CAR]; print(f"gameName leads to a car record: {len(G)}; to nothing: {sum(t.find(x[1]) is None for x in T)}")
        own = lambda x: (o := t.find(joaat(x[0]))) is not None and t.d[o] == CAR; g = lambda x: (o := t.find(x[1])) is not None and t.d[o] == CAR
        print("record under the model's own name / under gameName:", dict(collections.Counter((own(x), g(x)) for x in T)))
        for x in T:
            if joaat(x[0]) != x[1] and (own(x) or g(x)):
                print(f"  {x[0]}: gameName {show(x[1])}, own name {'has' if own(x) else 'has no'} record, gameName {'has' if g(x) else 'has no'} record")
        print("car records no gameName leads to:", *sorted(show(h) for h in cars-{x[1] for x in T}))
        return
    if a[0] == "--set":
        raw = zlib.decompressobj().decompress((Path(a[1])/"startup.deflate").read_bytes()); T = {x[0]: x for x in types(raw)}
        for c in a[2:]:
            x = T[c]; s = lambda h: f"{show(h)} ({'record' if t.find(h) else 'no record'})" if h else "empty"
            print(f"{c}: gameName {s(x[1])}, audioNameHash {s(x[2])}, own 32-bit name {s(joaat(c))}")
        return
    if a[0] == "--run":
        import re
        import mmh3
        from meta import startup
        stock = {mmh3.hash64(x[0].lower().encode(), signed=False)[0]: x[0] for x in types(startup())}
        for r in a[1:]:
            text = (Path(r)/"mods/.pengvin/logs/phoenix-drive.log").read_text(errors="replace"); said = re.search(r"extra add-ons: (.*)", Path(str(r).rstrip("/")+".log").read_text())
            mine = {mmh3.hash64(m.encode(), signed=False)[0]: m for m in re.findall(r"=(\w+)", said[1])}; got = collections.Counter()
            for m, o in re.findall(r"soundrecord \d+ model=(\w+) record=(0x\w+)", text):
                got[int(m, 16), int(o, 16)] += 1
            base = collections.Counter(o-t.wide[m] for m, o in got if m in t.wide and m in stock); at, n = base.most_common(1)[0]
            print(f"== {Path(r).name}: {sum(got.values())} picks, {len(got)} pairs; table in memory at {at:#x}, agreed by {n} of {sum(base.values())} models with a record of their own")
            for (m, o), k in sorted(got.items(), key=lambda x: mine.get(x[0][0], "~")):
                if m in mine or m not in t.wide:
                    print(f"  {mine.get(m) or stock.get(m) or '%016x' % m:14} -> {names_of(t, o-at, stock)} x{k}")
        return
    of = lambda c: int(c, 16) if len(c) == 8 and all(x in "0123456789abcdef" for x in c) else joaat(c)
    if a[0] == "--way":
        s = Table(DONORS/"arch/audio/sounds_common.rel", True)
        used = collections.defaultdict(set)
        for p in s.recordings.tolist():
            used[s.u(p)].add(s.u(p+4) & 0x1fffffff)
        for c in a[1:]:
            print(f"{c}: record {of(c):08x}, its list of slots {dict(t.named(t.find(of(c))))[t.find(of(c))+12]:08x}")
            for slot in ("engine", "electricengine", "horn"):
                x = t.car(of(c)).get(joaat(slot), 0); got = heard(t, s, x)
                print(f"  {slot}: object {x:08x}" + (" (silent)" if x == NOTHING else f", {len(got)} recordings"))
                for b in dict.fromkeys(k[0] for k in got):
                    mine = {k[1]: v for k, v in got.items() if k[0] == b}; parts = collections.Counter(PARTS[v] if v is not None and v < len(PARTS) else "other" for v in mine.values())
                    # a bank's name is only known as a hash, so its file is found by the recordings all sounds expect in it
                    best = sorted(((len(used[b] & h), ar, e, at) for ar, e, at, h in banks()), reverse=True)[:2]; n, ar, e, at = best[0]; tie = len(best) > 1 and best[1][0] == n
                    held = next(h for *_, p, h in banks() if p == at)
                    print(f"    bank {b:08x}: " + (f"{ar} entry {e:016x} at {at:#x}" + (", another file fits as well" if tie else "") if n else "not in these archives") + f"; holds {n} of {len(used[b])} the sounds expect, {len(held & mine.keys())} of this car's {len(mine)}: {dict(parts)}")
        return
    if a[0] == "--compare":
        x, y = (t.car(of(c)) for c in a[1:3])
        for s in sorted(x.keys() | y.keys(), key=lambda s: SLOT.get(s, "~")):
            if x.get(s) != y.get(s):
                print(f"{SLOT.get(s, f'{s:08x}'):18} {x.get(s, 0):08x} {y.get(s, 0):08x}")
        print("the same:", sum(x.get(s) == y.get(s) for s in x)); return
    for c in a:
        o = t.at.get(of(c)); r = t.car(of(c))
        print(f"{c}: " + ("no record" if o is None else f"object at {o:#x}, kind {t.d[o]}, {t.size(o)} bytes") + (f", {len(r)} slots, engine {r.get(joaat('engine'), 0):08x}, silent {sum(v == NOTHING for v in r.values())}" if r else ""))


if __name__ == "__main__":
    main()
