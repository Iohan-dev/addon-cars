"""Read-only: how many things each of the five trunk sizes holds, from the game's price file (catalog_price_sp, see catalog.py).
A size (field 90fd77d1 of a car's type record) stands for an item; its row there names the places, one of which the game keeps back."""
import re, struct
from locations import DONORS

SIZES = {0x5a35c197: 0x37055c7c, 0xeffb6d24: 0x53511513, 0xa53b57a1: 0xd9f82267, 0x141d3563: 0x151e18ae, 0xf8c87d86: 0xc6986959}  # from +0x3706f50

if __name__ == "__main__":
    raw = (DONORS/"arch/story/catalog_price_sp.bin").read_bytes()
    for size, item in SIZES.items():
        rows = [struct.unpack_from("<2I", raw, m.end()+8) for m in re.finditer(re.escape(struct.pack("<2I", item, 0x10001)), raw)]
        print(f"{size:08x}  item {item:08x}  places {sorted({a for a, _ in rows})}, free in an empty trunk {sorted({a-1 for a, _ in rows})}")
