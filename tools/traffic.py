"""In which groups of vehicles for the streets a car is: traffic.py CAR...   (needs DONORS/arch/data, unpacked from data.rpf)"""
import sys
import meta
from locations import DONORS
from layout import types
FILES = {101: "population", 291: "custom", 587: "scenario", 418: "trailers"}
SET, MODELS, MODEL, CHANCE = "CAmbientVehicleModelSet", "b6b16457", "acec22be", "18514390"


def main():
    cars = sys.argv[1:]; seen = {c: {} for c in cars}; everyone = set()
    for n, what in FILES.items():
        b = meta.Body((DONORS/f"arch/data/{n}.bin").read_bytes(), cars+[t for _, t, _ in types()]); k = meta.kind_of(SET); total = 0
        for o in b.rows(k):
            r = b.record(k, o); total += 1; w = sum(m[CHANCE] for m in r[MODELS])
            for m in r[MODELS]:
                if what == "population":
                    everyone.add(m[MODEL])
                if m[MODEL] in seen:
                    seen[m[MODEL]].setdefault(what, []).append((r[MODEL], len(r[MODELS]), m[CHANCE]/w if w else 0))
        print(f"{what}: {total} groups")
    print(len(everyone), "different models in the street groups;", sum(n in everyone for n in {t for _, t, _ in types()}), "of", len({t for _, t, _ in types()}), "vehicle types")
    for c in cars:
        print(c, *(f"{w}: {len(g)} groups" for w, g in seen[c].items()))
        for name, n, share in seen[c].get("population", []):
            print(f"   group {name}: one of {n}, {share:.0%}")


if __name__ == "__main__":
    main()
