# E045: does the place of impact explain why equal crashes differ?

- **Question (DAM-008):** nine equal crashes at 25 m/s left the engine between 0.15 and 0.66 of its health. Is it because the car meets the wall a little further left or right, or turned a little?
- **Method:** the crash views `wear1` to `wear3`: the car is put back to the same place, repaired, and pushed at 25 m/s into the same obstacle 190 m away. New in the log, ten times a second: how far the car is from its first place (ahead, left, up), its angle, engine health.
- **Cars:** one Vitello copy and the stock Vitello, two rounds per run, runs `cs1` to `cs3`: 36 crashes, 18 of each.
- **Measured:** left offset, angle and speed in the last sample before the hit, against engine health lost and the way of the front bumper.
- **Limits, written before the runs:** the place explains the spread if left offset, angle and speed together account for at least 60 % of the variance of the lost health (R² of a straight-line fit, checked by leaving out one crash at a time). It doesn't if they account for less than 20 %. In between: partly, with the number. Doesn't count if fewer than 24 crashes hit the same obstacle.
- **Prediction, written before the runs:** partly. The car is pushed, not steered, so I expect only centimetres of offset, and a rest that comes from the timing of the physics steps.

## Results

29 crashes in three runs, 26 counted as the same obstacle, so the test counts (24 needed). `packs.rpf` unchanged.

**By the limit above: the place doesn't explain it.** Left offset, angle and speed together account for 3 % of the variance; checked by leaving out one crash at a time, for nothing at all (-75 %). My prediction ("partly") was wrong.

Nine crashes were as good as equal: 25 m/s, less than 1 degree off straight, offsets within 25 cm of each other. They still cost the engine between 0.37 and all of its health (median 0.59).

**Seen afterwards, not predicted.** The sign of the angle hides a pattern a straight line can't show: how far the car is turned, to either side. Of the 27 crashes within 4 m of the line:

| Car before the hit | Crashes | Engine health lost, median | Range | Total losses |
|---|---|---|---|---|
| turned by more than 3 degrees | 11 | 1.00 | 0.73 to 1.00 | 8 |
| straight | 16 | 0.65 | 0.37 to 1.00 | 3 |

The amount of turn alone accounts for 36 % (26 % when checked by leaving one out). As this was found by looking, it needs a test of its own.

**Test of that pattern, limits written before the run:** `cs4`, the same views, up to 12 crashes. Confirmed if the turned ones (more than 3 degrees) lose at least 0.2 more in the median than the straight ones; not confirmed below 0.1; doesn't count with fewer than 3 crashes of either kind.

**Confirmed.** `cs4`: twelve crashes, six of each kind. Turned: median 1.00 (0.61 to 1.00, four total losses). Straight: 0.65 (0.45 to 0.78, none). The step is 0.35, the limit 0.2. The amount of turn accounts for 70 % of this run's variance (58 % when checked by leaving one out). `packs.rpf` unchanged.

**Order, seen afterwards.** First round of all four runs: the first car lost 0.67 in the median (12 crashes), the second 1.00 (11). In the very first crash of a run the car meets the obstacle after 191 m, later after 197 to 198 m, where it lies against the wall. The second car was always the stock Vitello here, but in `gd12`, `gd13`, `nc1` and `nc2` it was a copy, with the same result.

**The game crashed in `cs3`** (0xc0000005 at RVA 0x4377276) after 5 of 12 crashes. The car was the stock Vitello, not the copy. It was a wreck with no engine health left, and the test had just begun to repair it and put it back for the next round. The same step went well in `cs1` and `cs2`. Counted as a single event of this test; no cause looked for.
