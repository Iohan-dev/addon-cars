# E065: does a part larger than its original need larger boxes?

25 December 2026, build 1.0.2.1. Follows E062 (WOR-002), where a part of half the width was drawn with the boxes left alone.

## Test

Set `ps4`: the own spoiler `cce865b8` on the Vitello copy `vitpara`, its mesh twice as wide as the stock one (1.98 to 3.96 m) in all three files (`tools/ownshape.py`). The boxes in the model record and in the files stay as they are, so they end 1 m short of the mesh on each side. Two views: `tryparts` from behind as in E062, and the new `trypartend`: the camera stands beside the tail and looks away from the car, so that only the outer 40 cm of the left end can be in the picture, and neither the old box nor the car's body. Runs `ps41`, `ps42`.

**Limits, written before the runs**

- Boxes don't matter for being drawn: the end of the wing is in the picture in `trypartend` in both runs, in the steps where the own spoiler is on, and gone in the steps where it is off or the stock one is on.
- Boxes matter: the wing is whole in `tryparts`, but its end is missing in `trypartend`, in both runs.
- Doesn't count: the wing isn't twice as wide in `tryparts`, or the car's body or the stock spoiler is seen in `trypartend`.
- No exception, archives unchanged.

If the boxes matter, the next step is the same with boxes twice as wide.

## Result

**`ps41`, `ps42` (25 December): from outside the wing is whole**, twice as wide as the stock one after it, on the copy and on the stock Vitello. The side view doesn't count: it took one picture only, at a moment when the own spoiler wasn't on (the view's name lacked the `try` by which the test mod changes the parts). It was renamed; repeat as `ps43`, `ps44`, limits unchanged.

**`ps43`, `ps44`: the boxes seem to matter (withdrawn below).** `tryparts` shows the whole wing, `trypartend` only its shadow on the ground, in both runs, on the copy and on the stock Vitello. I first took the camera for too low. It isn't: the horizon stands where a vertical angle of 60 degrees puts it, and with that angle all 263 points of the wing's outer end lie inside the frame (0.13 to 0.87 of the half width to the right, above the middle). So the wing was there to be seen and wasn't drawn. The shadow has a test of its own.

## Which box?

Two places hold it: the three files (`ps5`: sphere, box, the models' boxes and the turned boxes fitted to the mesh by `tools/partboxes.py`, record as before) and the model's record (`ps6`: `boundingBox`, the mesh plus the 4 cm a stock part has, files as before). Control is `ps4` in `ps43`, `ps44`. Runs `ps51`, `ps52` and `ps61`, `ps62`, same views.

**Limits, written before the runs**

- A place decides alone: the wing's end is in the picture in `trypartend` in both runs of its set, in the steps where the own spoiler is on, and not in the steps where it is off.
- It doesn't: only the shadow, in both runs.
- If neither decides alone, one more set with both; if that shows no wing either, the car's own box decides and a part can't go beyond it.
- Doesn't count: the wing isn't whole in `tryparts`. No exception, archives unchanged.

**`ps52` (files) and `ps61` (record): only the shadow**, the wing whole in `tryparts`. `ps51` doesn't count: PengVIn itself stopped (exit 139) before a car was there, as in 7 of 576 runs of all kinds of sets; repeated as `ps53`.

Next, laid down before the runs: `ps7` with both boxes (`ps71`, `ps72`), and `ps8` = `ps7` with the car's own box widened to 2.1 m on each side, in the record and in its three files (`ps81`, `ps82`). The stock Vitello in the same run wears the same wing with its own narrow box. If the wing's end is there on the copy in `ps8` only, and not on the stock Vitello, the car's box decides. If it is nowhere, the camera of this view can't show it and the question stays open.

**`ps53`, `ps62`, `ps71`, `ps81`: the wing's end is nowhere, not even with every box widened.** By the rule above this view can't show it, so the conclusion from `ps43`, `ps44` is withdrawn, and `ps82` was not run. The camera isn't at fault: with the same arithmetic the wing's tips should stand at pixel 256, 278 and 639, 224 of the `tryparts` picture, and they stand at 250, 270 and 628, 230. The view has nothing in it but the wing, so something none of the four boxes feeds leaves the wing out (found below: the spheres).

## The question asked in a better way

`trypartend` now stands behind the left tail corner (3.0 m behind the middle, 1.45 m left) and looks 30 degrees outwards. By the same arithmetic the car's left side up to the nose is in the picture, the part's old box lies outside it on the right, and the wing's tip stands near the middle, 1.3 m away. Sets `ps4` (all boxes too small; `ps91`, `ps92`) and `ps7` (both boxes fitted; `ps93`, `ps94`).

**Limits, written before the runs**

- Doesn't count: the car's side isn't in the picture, or the wing isn't there in `ps7`.
- Boxes don't matter while the car is in the picture: the tip is there in both runs of `ps4`.
- Boxes matter: the tip is missing in both runs of `ps4` and there in both of `ps7`.

**`ps91`, `ps93`: neither limit fits.** On both sets the black end plate is there and the painted blade between it and the car is missing, on copy and stock Vitello. So whole pieces of a mesh are left out, and the boxes have no part in it.

**Cause, read in the files:** the index buffer cuts each mesh into groups of up to 128 triangles, and each group has a sphere of its own (centre and radius). `ownshape.py` had moved the vertices and left the spheres: on the wide wing vertices lie up to 1.0 m outside them, on a built car (box car) 0. A group whose old sphere is outside the picture is left out. **So the test part was faulty, and all runs from `ps41` to `ps94` say nothing about the boxes.** `partboxes.py` now makes the spheres too.

## With right spheres

Sets `ps10` = `ps4` with right spheres and the old, too small boxes (`ps101`, `ps102`), `ps11` = the same with fitted boxes in files and record (`ps111`, `ps112`). Views `tryparts`, `trypartend` (car's side in the picture) and `trypartalone` (the first camera: nothing but the wing's end in the picture).

**Limits, written before the runs**

- Boxes don't matter: the blade is there in both end views, in both runs of `ps10`.
- Boxes matter: the blade is missing in an end view in both runs of `ps10` and there in both of `ps11`.
- Missing in `ps11` too: another bound is still too small; the row in `OPEN.md` stays, with the limit "not beyond the car's outline".


**`ps101`, `ps111`: the third limit.** Beside the car (`trypartend`) the wing is whole on both sets, blade and end plate, on the copy and on the stock Vitello wearing it. With nothing but the wing's end in the picture (`trypartalone`) all of it is gone on both sets, only its shadow lies on the ground; the fitted boxes change nothing.

`ps102`, `ps112` show the same. Exit 0 in all four runs, no exception, archives unchanged.

**Answer, by the third limit:** boxes of the part, in its files or in its record, decide nothing here. While the car is in the picture its part is whole, however far it sticks out (1.1 m tried). When only the part beyond the car's outline is in the picture, all of it is left out, on add-on and stock car alike; something other than the part's own boxes and spheres rules that, probably the car as a whole. Not followed up: with a part inside the car's outline it can't happen.
