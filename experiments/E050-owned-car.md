# E050: what does the game do with a stored add-on car when the add-on is gone?

24 December 2026, build 1.0.2.1. Row 15 (BUY-002, LOA-008).

## Read before the runs

- **What a save holds** (from public notes: DarthPotato, gta6-mod-research, CC BY 4.0; NotHGM, save-garage, GPL v3; facts only, no code used): an owned car has a row in the character's inventory, whose item is the car's shop item, and a record with the family (`<car>_base_spec`), the model and the list of parts.
- **No public tool we read makes a real owned car in the running game.** real-garages-vi keeps a list of its own and says why: a real registration writes the save.
- **The game's own way back from such a record**, read in the program:
  - `0x07F708582FFBA237` (+0x4abcd10) takes a family and a list of parts and makes a setup. It searches the family in the table of all families and gives 0 when it isn't there.
  - `0xE964952958DEF7B3` (+0x4ab82c0) builds a car from a setup. It looks the model up first, and with an unknown model it ends the job with an error and builds nothing.
- So the program itself refuses a missing car cleanly. A black screen, as authors of public add-ons report, would then come from the scripts that wait for the car. That is a guess; the scripts were not read.

## Test

View `trystored`, set `rt1`, car `vittia0`: ask for a setup from (a) the Vitello's family 8d3f20dc, (b) the add-on's own family 5d88754c, (c) the family of an add-on that isn't installed, 12345678. All with two parts of the Vitello. Runs `ow1`, `ow2`.

**Prediction, written before the runs:** a and b give a setup, c gives 0, and the game goes on in all three cases.

**Limits, written before the runs**

| | |
|---|---|
| The program copes with a missing add-on | c gives 0 without an exception, a and b something else, both runs |
| It doesn't | an exception, or c gives a setup |
| Doesn't count | a gives 0 (then the call was made wrongly) |

## Result

`ow1`, `ow2`: setup 33a36a69 for the Vitello's family, c88c943d for the add-on's own, **0** for the family that isn't installed. The same numbers in both runs, no exception, the game goes on. **The program copes with a missing add-on**, as predicted.

**Not covered by this test:** the scripts that load a garage. That needs a car registered in the game by hand, on a scratch save.
