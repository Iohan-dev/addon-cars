# E080: a new part for a stock car

> **Read this first (28 December):** in all thirteen runs `stv1` to `stv13` our add-on set was **not active**. The loader takes part files only when their name begins with a car of the set, and refused the whole set because of `own_vitello_bigwing`. So none of the five tries has tested the part, and every "cause" below that rests on a run is void. See the end.

27 December 2026, build 1.0.2.1. Allowed by the user on 26 December: own parts may be added to a stock car's list of parts in memory; nothing else about that car changes.

- **Part:** `own_vitello_bigwing`, the test wing of E077 with stock spoiler 01 as its base, "Big Wing", 2,750. Car: the stock Vitello.

**Limits, written before the first run, two runs**

| | |
|---|---|
| Passed | the part is offered for the Vitello and can be put on; all other stock records are equal; without the mod the Vitello is as before |
| Failed | any other difference: take it out again |

## First way: in the vehicle table we already replace. Failed

`stv1`, `stv2` (set `startup-st1`): the entry in the archive's place had the longer list, and of 81,481 stock records only that one differed. The game still offered the five stock spoilers, and the part didn't go on. **Cause, read from the files:** each stock car has a metadata file of its own (`vitello/vehicleinfo`) with the same family record, 138 parts. The game loads it again with the car. An add-on has no such file, so for add-ons the table counts.

Replacing that file in memory as well would be another archive entry, which isn't allowed.

## Second way: in the running game

The mod looks the family up in the game's table of all families (+0xa922f20; the search is the one of +0x4abcd10) and gives its list a longer copy, but only if the list is still the stock one (number and fingerprint). It looks again twice a second, because the game may load the record anew. No file, no table entry and no other field of the record changes; set `startup-st1b` leaves all 81,481 stock records equal. Runs `stv3`, `stv4`, same limits.

- **`stv3`: failed, nothing changed.** The mod found the Vitello's record, but at +0x40 stands another list with 2 entries, and the order in memory is place, number, room, not number, room, place. The mod refused and left the list as it was.
- **Correction:** the mod now goes through all lists of the record and takes the one with the stock number and fingerprint. Everything else stays the same. Runs `stv4`, `stv5`, same limits.
- **`stv4`, `stv5`: failed, nothing changed.** The record has three lists, at +0x40 (2), +0x50 (131) and +0x60 (138). The one with 138 is the list of parts, but it holds the places of the part records (`0xd_a5f1dcb0`, ...), not their names, so the fingerprint couldn't match.
- **Third and last try of this way:** the mod reads the name in each of the 138 records (+0x20, as in a family's record), compares the fingerprint of those, looks up our part's record in the table that also holds the stock parts, and lends the game the longer list of places. Runs `stv6`, `stv7`, same limits.
- **`stv6`: failed, nothing changed.** At least one of the 138 places gives no name at +0x20. That was the third try of this way, so no further change is tried without the user's word.
- **`stv7` only looks:** same code, which refuses again, but it logs which places give no name and what stands at the first three.

## What the looks showed

`stv7` and `stv9` only read (`PHOENIX_LOOK_FAMILY`), `stv8` wrote nothing useful.

| Place in the family's record | Content |
|---|---|
| +0x20 | name of the family |
| +0x58, +0x60 | number and room (131, 131), place of the list `modSets` |
| +0x68, +0x70 | number and room (138, 138), place of the list `usableMods`: 138 places of part records, 8 bytes each |
| +0x20 of a part record | name of the part, in the order of the file |

- **Cause of all three failures:** a list is {number, room, place}, not {place, number, room}. So the mod paired the number of the parts with the place of the list before it, and its own check refused.
- **State: not reached.** The change is one line in `lists_in`, plus the search for our part's record, which has never run yet. It waits for the user's word, because three tries are the limit of the plan.
- **Not tested:** what happens to a saved Vitello with such a part when the mod is gone.

## Fourth try, allowed by the user on 27 December

- **Change:** `lists_in` reads {number and room, place}. The new place is written before the new numbers, only if the field still holds what was read, and the numbers only if both equal the stock one. Our part's record is searched in the one table that holds all 138 stock records. Seven tests, built from the values of `stv7`; written by the Codex worker, checked and merged here.
- **Limits, written before the runs** `stv10`, `stv11`, then the workshop: those at the top; all 138 stock parts are still offered. If the mod's own check refuses again, or anything else differs, there is no fifth try.

## Result of the fourth try: refused again, nothing changed

- `stv10`, `stv11`: the list of the 138 parts is now found, but the search for our part's record stops with "no table holds the stock parts". The Vitello stays as it is, the part doesn't go on. No exception, saves unchanged.
- **Cause as written on 27 December (wrong, see the fifth try):** the check asks for one table that holds all 138 stock records. One of the 138, `166eefbb`, isn't in the vehicle table at all: it comes from the game's shared parts and so lies in another table. A search that asks for all 137 of the vehicle table would fit.
- **Ended here,** as written before the runs. A fifth try waits for the user's word.

## Fifth try, allowed by the user on 28 December

- **Correction of the cause above.** It was a guess from the files. The mod looked in the wrong place: the workshop's own function (+0x32ecb40) reads the table of all parts at **+0xab83eb8** (pointer; number at +0x14, places at +0x18, counted from the heap at +0xab83ec0; a part's mark "loaded" at +0x19, its name at +0x20). The search of the fourth try covered only +0xa922e00 to +0xa923100. CarsVIMod names the same address.
- **Change:** `part_records` in `parts.rs` reads that table directly, asks that all 138 stock records stand in it, and takes our part only once and only if it is marked as loaded. Six new tests; written by the Codex worker, checked and merged here.
- **Part:** same name, slot and price; a new shape (`vfs-port/tools/shapes/vitello_wing.py`), because the box wing stood 19 cm outside the car's damage cage and `addparts.py` refuses that since E082. Set `startup-st5`, from `startup-garage`.

**Limits, written before the runs**

| Two runs each | Passed | Failed |
|---|---|---|
| on the car, `stv12`, `stv13` | the wing goes on; all stock spoilers still offered; the list has 139 parts instead of 138; no other field changed | the mod refuses, or anything else differs |
| in the workshop, `stw1`, `stw2` | listed with name and price, exactly $2,750 paid, on the car afterwards, comes off again | not listed, wrong price, exception |

If the mod refuses again: only read what stands there, write it down, stop.

## Result of the fifth try: refused, but for a reason that voids all runs

- `stv12`, `stv13`: the new lookup works. The table at +0xab83eb8 holds 52,783 parts, all marked as loaded, and all 138 stock parts of the Vitello are in it. Our part isn't, so the mod refused and changed nothing.
- **Only reading, as agreed:** not one of our thirteen parts is in the table, not even those of the i8, which are known to work. So the fault lies before the lookup.
- **Cause, from the log of the loader:** `NOT ACTIVE: files outside a complete set`. `parse_resources` in `vfs-port/stage3/lib.rs` accepts a part's file only if its name begins with a car of the set (`dybmwi8_...`). The files of a part for a stock car begin with `own_vitello_`, so the loader refused the whole set, with all cars and parts in it. A look at the logs of all 895 kept runs: it is so in `stv1` to `stv13` and in one measuring run of E087 (`pw1`), and in no other.
- **What this voids:** the first way (table in the archive's place) counts as **not tested**, not as failed; so do the second way and its causes. What still stands was read from the files or from the running game's own records: the car's own metadata file, the layout of a list {number, room, place}, the table of all parts.
- **Why nobody saw it:** the test spawned only the stock Vitello or went on without the i8, and the loader's line stands in another log. Now a run stops before the game starts if the loader would refuse the set (`the_set_of_this_run_is_accepted`), and the end of every run says so if the set wasn't active.
- **Ended here,** as written before the runs: no sixth try without the user. It would need one rule in the loader (part files called `own_<stock car>_...` are allowed); the change lies ready and untested in the game in `vfs-port/patches/own-part-files.patch`.

