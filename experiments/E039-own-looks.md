# E039: can an add-on have several looks of its own?

24 December 2026, build 1.0.2.1. Follows E017 and E023: a copy keeps its plain look when a look of the donor is asked for.

- **Q1** What ties a look to a car?
- **Q2** Does an add-on wear a second look of its own when the game's own call asks for it?

## Read before the runs

- A look (`CVehiclePresetData`) names its family (field `Spec`) and its driving profile (`Handling`). The family has no list of its looks. The Vitello's 20 looks all carry its family's name; an add-on gets exactly one.
- 19 of the 20 have `2036c1a3` = 1; the plain one (`539d2986`), which the compiler copies, has 0. Four have a shop item of their own.
- So a second look should need no more than one more record with the add-on's family in it.

## Test

Set `lk1` (`control.sh` with two Vitello copies, then `setfield.py`; the family comes last, since the tool finds a look by it): the look of the second copy `vitloob` gets the family `32cc35b6` and the driving profile of the first copy `vitlooa`, and the part list of the Vitello's look `95767dec` (spoiler, dark parts). Now `vitlooa` has two looks, `4931d413` (plain) and `5be244e3`; `vitloob` has none and is never spawned.

View `trylooks` asks for `5be244e3`, `95767dec`, `4931d413` in turn, on `vitlooa` and on the stock Vitello.

**Predictions, written before the runs**

1. `vitlooa` wears `5be244e3` (spoiler) and goes back to plain with `4931d413`.
2. `vitlooa` falls back to plain with `95767dec`, as in E023.
3. The stock Vitello wears `95767dec` and not `5be244e3`.

**Limits, fixed before the runs** (runs `lk11`, `lk12`)

- Passed: 1 holds in both runs, seen in the pictures, no exception, `packs.rpf` unchanged.
- Failed: the copy stays plain with `5be244e3` in both runs.
- Doesn't count: the stock car doesn't wear `95767dec`, or a car fails to spawn.
- At most three attempts.

## Results

**Attempt 1, `lk11`:** the copy took its second look: spoiler and carbon bonnet are there. But **its body was gone**, with only the wheels, those two parts and the driver left, and it stayed gone after `95767dec` and `4931d413`. The stock Vitello wore `95767dec` and fell back to a plain look with the other two. No exception, archive unchanged.

Cause, read in the lists: the body is a part too (slot `Chassis`), and a look takes off every part it doesn't list. The borrowed list names the body of the stock Vitello (`e521fc75`), not that of the copy (`2a977ed5`).

**Attempt 2, written before its runs (`lk21`, `lk22`, set `lk2`):** the second look keeps a list of its own, with the copy's body at place 0 and the spoiler `763b09cf` at place 1. Predictions: the copy wears body and spoiler with `5be244e3`; with `4931d413` it is plain again. Limits as above; a car without its body counts as failed.

`lk12` showed the same as `lk11`: spoiler and bonnet without a body, then no body with the other two looks. So a body that a look took off isn't put back by the plain look either. (Written while attempt 2 was waiting.)

**Attempt 2, `lk21`, `lk22`: passed.** In both runs the copy kept its body all the time. It wore the tall spoiler `763b09cf` with `5be244e3`, the car's own low one with `4931d413`, and the tall one again when `5be244e3` was asked for a second time (seven pictures per car, a second apart, all in the expected order). No exception, `packs.rpf` unchanged. The stock Vitello stayed as it was with both looks. That it does wear a look of its own family was seen in `lk11` and `lk12` and not asked again.

- **Q1:** the family's name in the look, and nothing else that we had to add.
- **Q2:** yes, if the look's list starts with the car's own body. The part at place 1 of the list, which the spoiler replaced (slot `4acff0eb`, name not known), was not missed in the pictures.
- Not tested: whether a look can be chosen at the spawn, or comes up in the workshop or in traffic.

`tools/ownlook.py` builds such a set in one step; its result is the same, byte for byte, as the set tested here.
