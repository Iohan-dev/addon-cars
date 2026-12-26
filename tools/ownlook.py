"""Gives an add-on a second look of its own (experiment E039). Usage: ownlook.py SET NEWSET CAR SPARE PART...
CAR and SPARE are two add-ons of the set, made from the same donor. SPARE's look becomes the second look of CAR, with the workshop
parts PART (hashes, as mods.py prints them) in it, so SPARE can't be spawned any more. The body of CAR stays first in the list: a look
takes off every part it doesn't list, the body too. PARTs take the places behind the body, or the place of a part of the same slot.
Prints the hash of the look, which PHOENIX_LOOKS=HASH and the view trylooks put on the car."""
import subprocess, sys, zlib
from pathlib import Path
from meta import Body, startup
from partfiles import rows


def main():
    src, dst, car, spare, *wanted = sys.argv[1:]
    stock = rows(Body(startup()), "CVehicleModData")
    b = Body(zlib.decompressobj().decompress((Path(src)/"startup.deflate").read_bytes()), [car, spare])
    look = {r["Handling"]: r for r in rows(b, "CVehiclePresetData").values() if r["Handling"] in (car, spare)}
    slots = [stock[p]["slot"] if p in stock else None for p in look[spare]["defaultMods"]]
    sets, free = [f"look.Handling={car}", f"look.defaultMods[0]={look[car]['defaultMods'][0]}"], 1
    for p in wanted:
        if p not in stock:
            sys.exit(f"{p}: no such part")
        if stock[p]["slot"] in slots[1:]:
            at = slots.index(stock[p]["slot"], 1)
        else:
            at, free = free, free+1
        sets.append(f"look.defaultMods[{at}]={p}")
    # the family comes last, since setfield finds a look by it
    subprocess.run([sys.executable, "-B", "-W", "ignore", str(Path(__file__).with_name("setfield.py")), src, dst,
                    *(f"{spare}:{s}" for s in [*sets, f"look.Spec={look[car]['Spec']}"])], check=True)
    print("second look of", car, look[spare]["name"])


if __name__ == "__main__":
    main()
