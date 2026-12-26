"""Read-only: where and when the game puts a car on the streets.
Usage: schedule.py                the traffic schedule in numbers
       schedule.py CAR...         the street groups a car is in, and the schedules (map areas) with the largest share of it
       schedule.py --area HASH    everything one schedule can send, by car
Needs DONORS/arch/named/popcycle.bin (levels/americas/popcycle, row 2077 of levels.rpf) and DONORS/arch/data (data.rpf).
The way: area of the map -> one of 137 schedules -> a weight per class of vehicle for each of 12 times of day -> groups with a weight
-> the group's models with a chance each. Class and schedule names: NotHGM/gta6-hash-database (data/traffic), used as a check only."""
import collections, functools, struct, sys
import meta
from locations import DONORS
from schema import joaat, names

SCHEDULES, CLASSES, GROUPS = 0xc46f7dd8, 0x1ae5437f, 0xd2ff10c8
WORDS = ("cars_coupe cars_muscle motorbikes cars_taxi cars_compact vans cars_sedan cars_suv cars_sport cars_pickup cars_offroad trucks utility semi misc "
         "haulage business").split()


class Cycle:
    def __init__(self, b):
        self.b, self.t = b, [(k, at-0x50000000, n) for k, n, at in meta.blocks(b)]

    def rows(self, o, size):
        """rows an array field at o (count, room, place) leads to; a place is block number + offset << 20"""
        n, _, place = struct.unpack_from("<IIQ", self.b, o)
        at = self.t[(place & 0xfffff)-1][1]+(place >> 20) if n else 0
        return [at+size*i for i in range(n)]

    def u(self, o):
        return struct.unpack_from("<I", self.b, o)[0]

    def schedules(self):
        """{schedule: [(class, 12 weights, [(group, weight)])]}"""
        at, n = next((a, n) for k, a, n in self.t if k == SCHEDULES)
        return {self.u(s): [(self.u(c), tuple(self.b[c+72:c+84]), [(self.u(g), self.u(g+4)) for g in self.rows(c+8, 56)]) for c in self.rows(s+8, 88)] for s in range(at, at+n, 24)}


@functools.cache
def cycle():
    return Cycle((DONORS/"arch/named/popcycle.bin").read_bytes()).schedules()


@functools.cache
def groups():
    """{group: {model: chance}} of the street groups"""
    from traffic import CHANCE, FILES, MODEL, MODELS, SET
    from layout import types
    out = {}; T = [t for _, t, _ in types()]
    for n, what in FILES.items():
        b = meta.Body((DONORS/f"arch/data/{n}.bin").read_bytes(), T); k = meta.kind_of(SET)
        for o in b.rows(k):
            r = b.record(k, o); h = r[MODEL]; v = int(h, 16) if len(h) == 8 and all(c in "0123456789abcdef" for c in h) else joaat(h)
            out.setdefault(v, (what, {m[MODEL]: m[CHANCE] for m in r[MODELS]}))
    return out


def share(rows, car, slot):
    """share of a schedule's vehicles that are this car, if every weight is taken as it stands"""
    total = sum(w[slot] for _, w, _ in rows); out = 0
    for _, w, gs in rows:
        s = sum(x for _, x in gs)
        for g, x in gs:
            m = groups().get(g, ("", {}))[1]
            if car in m and total and s:
                out += w[slot]/total*x/s*m[car]/sum(m.values())
    return out


if __name__ == "__main__":
    a = sys.argv[1:]; S, G, N = cycle(), groups(), {joaat(w): w for w in WORDS}; show = lambda h: N.get(h) or names().get(h) or f"{h:08x}"
    used = {g for r in S.values() for _, _, gs in r for g, _ in gs}
    if not a:
        print(f"{len(S)} schedules, {len({c for r in S.values() for c, _, _ in r})} classes, {len(used)} groups named; not among our groups: {len(used-G.keys())}; in files", dict(collections.Counter(G[g][0] for g in used if g in G)))
        everyone = {m for g in used if g in G for m in G[g][1]}; print(len(everyone), "models can come from a schedule"); sys.exit()
    if a[0] == "--area":
        rows = S[int(a[1], 16)]
        for c, w, gs in rows:
            print(f"{show(c):14} weight by time {' '.join(map(str, w))}")
            for g, x in gs:
                print(f"    group {g:08x} {x:3}: " + ", ".join(f"{m} {v:g}" for m, v in G.get(g, ('', {}))[1].items()))
        sys.exit()
    for car in a:
        mine = {g for g, (what, m) in G.items() if car in m and what == "population"}
        print(f"{car}: in {len(mine)} street groups, {len(mine & used)} of them in a schedule")
        best = sorted(((share(r, car, s), h, s) for h, r in S.items() for s in range(12)), reverse=True); seen = []
        for p, h, s in best:
            if p and h not in seen and len(seen) < 8:
                seen.append(h); print(f"   schedule {h:08x}: up to {p:.2%} at time {s} ({2*s:02}-{2*s+2:02} h), classes", *sorted({show(c) for c, _, gs in S[h] if any(g in mine for g, _ in gs)}), "| groups", *sorted({f"{g:08x}" for _, _, gs in S[h] for g, _ in gs if g in mine}))
