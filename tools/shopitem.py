"""Gives cars of a built startup set a shop item of their own, so that they can be bought and kept (BUY-001, BUY-003).
Usage: shopitem.py SET CAR[=PRICE]...
The item is called vehiclespec_CAR_base_spec_item. The set's index.json gets a row in "shop": the item, the donor's item whose
record the drive mod copies for it while the game runs (phoenix77gt/drive/item.rs), and the price. run.py reads that row.
A car that has its item keeps it; only a price given is written. All cars go into one step, because packing the table takes a minute."""
import json, os, shutil, subprocess, sys
from pathlib import Path
import locations
from meta import joaat

TOOL = [sys.executable, "-B", "-W", "ignore", str(Path(__file__).with_name("setfield.py"))]


def main():
    s = Path(sys.argv[1]).resolve(); index = json.loads((s/"index.json").read_text()); shop = index.get("shop", {}); fresh = []
    for arg in sys.argv[2:]:
        car, _, price = arg.partition("=")
        if car not in shop:
            donor = subprocess.run([*TOOL, "--show", str(s), car, "family", "itemId"], check=True, capture_output=True, text=True).stdout.split()[-1]
            shop[car] = {"item": f"{joaat(f'vehiclespec_{car}_base_spec_item'):08x}", "donor": donor, "price": None}; fresh.append(car)
            assert donor != shop[car]["item"] and len(donor) == 8, donor
        if price:
            shop[car]["price"] = int(price)
    if fresh or not os.environ.get("VR_DRAFT"):   # the last step of a build also packs the table to its final size
        tmp = s.with_name(s.name+".item"); shutil.rmtree(tmp, ignore_errors=True)
        subprocess.run([*TOOL, str(s), str(tmp), *(f"{c}:family.itemId=vehiclespec_{c}_base_spec_item" for c in fresh or shop)], check=True)
        (tmp/"setfield.json").unlink(); index = json.loads((tmp/"index.json").read_text()); shutil.rmtree(s); tmp.rename(s)
    index["shop"] = shop; (s/"index.json").write_text(json.dumps(index, indent=2)); print("shop items:", shop)


if __name__ == "__main__":
    main()
