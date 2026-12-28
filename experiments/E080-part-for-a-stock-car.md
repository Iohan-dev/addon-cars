# E080: a new part for a stock car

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
- **Cause, from the files, without another run:** the check asks for one table that holds all 138 stock records. One of the 138, `166eefbb`, isn't in the vehicle table at all: it comes from the game's shared parts and so lies in another table. A search that asks for all 137 of the vehicle table would fit.
- **Ended here,** as written before the runs. A fifth try waits for the user's word.
