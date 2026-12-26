"""Read-only probes of the private stock copies (settings: donors). One subcommand per question; findings repeat them.

  car.py common                 joints per car, and how many all cars share
  car.py cage                   does each joint's damage record give its place in the skeleton?
  car.py shaders                shader programs per car and how often each is used"""
import collections
import json
import sys

import numpy as np

from locations import DONORS

CARS = ("vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus")
TYPES = ("asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule")  # sedan, SUV, pickup, van, motorcycle, truck


def info(car):
    return json.loads((DONORS/(car + ".json")).read_text())


def skeleton(car):
    return info(car)["drawable"]["skeleton"]


def fragment(name):
    from reference_fragment import ReferenceFragment
    return ReferenceFragment(DONORS/(name + ".zft"))


def common():
    names = {c: {b["name"] for b in skeleton(c)} for c in CARS}
    print(*(f"{c}={len(n)}" for c, n in names.items()))
    print("in all", len(CARS), "cars:", len(set.intersection(*names.values())), "in any:", len(set.union(*names.values())))


def cage():
    from damage_lattice import NONE, Lattice
    for c in CARS:
        lattice, bones = Lattice(fragment(c)), skeleton(c)
        miss = [np.linalg.norm(lattice.place(r[2:])-np.array(b["bind_matrix"]).reshape(4, 4)[3, :3])
                for r, b in zip(lattice.joints, bones) if r[2] != NONE]
        print(f"{c}: {len(miss)} of {len(bones)} joints have a cell, largest miss {max(miss)*1000:.3f} mm")


def shaders():
    for c in CARS:
        count = collections.Counter(str(s["name_hash"]) for s in info(c)["drawable"]["shaders"])
        print(c, sum(count.values()), dict(count.most_common()))


if __name__ == "__main__":
    dict(common=common, cage=cage, shaders=shaders)[sys.argv[1]](*sys.argv[2:])
