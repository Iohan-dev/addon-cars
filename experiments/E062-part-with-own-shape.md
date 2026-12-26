# E062: can an own workshop part have a shape of its own?

25 December 2026, build 1.0.2.1. Follows E040 (WOR-002), where an own part worked but was a renamed copy of a stock spoiler.

## Test

Set `ps1`: the own spoiler `cce865b8` of E040 on the Vitello copy `vitpara`, its mesh half as wide in all three files (`tools/ownshape.py`, 1.98 to 0.99 m). Everything else as in E040, also the box in the model record and the files' own boxes. View `tryparts` as in `pa41`: own spoiler on for four steps, off for two, stock spoiler `40231da0` for four, on `vitpara` and on the stock Vitello. Runs `ps11`, `ps12`.

**Prediction, written before the runs:** in the own spoiler's time a spoiler half as wide stands in the middle of the tail, on both cars; in the stock spoiler's time the full one.

**Limits, written before the runs**

- Passed: as predicted in both runs, no exception, archives unchanged.
- Failed: the own spoiler is as wide as the stock one, torn, or not there, in both runs.
- Doesn't count: the stock spoiler isn't seen.

Then still open: collision and damage of such a part, and what the workshop's own menu shows.

## Result (`ps11`, `ps12`, 25 December)

**Passed in both runs, on the copy and on the stock Vitello.** In the own spoiler's time a wing about half as wide stands in the middle of the tail, whole and in the car's paint; with the slot empty the car shows its standard lip; then the stock wing in full width. The slot reports the asked part in every step. No exception, `packs.rpf` unchanged. The boxes in the model record and the files were left as they are: they are larger than the new shape, so a part that is *larger* than its original is not covered by this test.
