"""Read-only: which cars stand in which list of the game's shops (catalog_shop_sp, see catalog.py), and how many have a price.
Usage: shopcars.py            lists with cars in them, and the totals
       shopcars.py LIST       the cars of one list (hash), with what they cost"""
import collections, re, struct, sys
from locations import DONORS
from meta import N, cars, startup
from items import specs
import mmh3


def places(raw, keys):
    a = memoryview(raw)[:len(raw)//4*4].cast("I"); out = collections.defaultdict(list)
    for i, v in enumerate(a):
        if v in keys:
            out[v].append(4*i)
    return out


if __name__ == "__main__":
    names = {mmh3.hash64(c.encode(), signed=False)[0]: c for c in cars()}; item = {i: names.get(m, f"{m:016x}") for _, i, m, _ in specs(startup()) if i}
    read = lambda n: (DONORS/f"arch/story/{n}.bin").read_bytes()
    price, shop = places(read("catalog_price_sp"), item), places(read("catalog_shop_sp"), item)
    print(f"{len(item)} car items: {len(price)} in the price file, {len(shop)} in the shop file")
    for i in sorted(shop, key=lambda i: item[i])[:400]:
        print(f"  {i:08x} {item[i]:20s} shop file at {[hex(o) for o in shop[i]][:6]}")
