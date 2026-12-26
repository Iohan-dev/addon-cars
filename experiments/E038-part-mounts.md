# E038: do the mounts in the car's file decide which parts come off?

24 December 2026, build 1.0.2.1. Follows E037, whose first reading missed them: the part table holds no strength, but the damage cage does.

- **Q1** Does a soft part (bumper, wing, mirror) come off when its mounts in the file are broken?
- **Q2** Is the number at mount +0x134 the strength of a mount?

## Read before the runs

- Code: +0x48f440 goes through all bodies of the damage cage. A soft body changes from state 2 to state 4 when the number of its whole mounts is no longer above a limit. The limit is a signed byte at +0x160 of its record (damage cage +0xf0, rows of 0x168, chosen by +0x10 of the body). A special case: of three mounts only the one named `40c96fb3` is left. +0x3d50e20, run for a car, takes the bodies in state 4 and orders their break (+0x3d51e10, +0x3be2d60, +0x1ce6940, +0xf45690, +0xf458b0). `breaks.rs` saw this way for bumper, mirrors and wings in `pb11`.
- File: mounts stand at +0x150 of the soft body's record (rows of 0x150, count at +0x158). On all seven cars: bumpers 2, mirrors 1, wings 3, soft bonnets 3 mounts. The limit is 0, for soft bonnets 1, for the body -1 (it has no mounts).
- Two numbers of each mount look like forces: +0x130 (50 or 100) and +0x134 (1,000, 1,500 or 2,000; two of the three bonnet mounts 20,000). +0x47e6380 makes a joint of the physics from each mount and hands it these two numbers; what the physics does with them was not read, so "strength" is a guess.
- Each such joint has a condition that starts at 1, or at byte +0x14c times 10/255 if that byte isn't 0 (bumpers of all seven cars: 10, so 0.39; most wings: 0). A hit nearby takes something off it (+0xfb2d90, by distance), and at 0 the mount counts as broken.
- Headlights and hard parts take other ways (collision queue, script call) and have no mounts.

## Test

Set `mt1` (`lab/edits.sh`), Vitello copies that differ only in these numbers, beside the stock car. Crashes and logs as in E037, two rounds of three crashes in a run, so six of each car. Order turned round in the second run.

| Car | +0x134 of all 12 mounts | Limit of the six soft parts |
|---|---|---|
| `vitello` | stock | 0 |
| `vitweak` | 5 % | 0 |
| `vitkeep` | 5 % | -1, so it can't be reached |
| `vithard` | 100 times | 0 |

**Predictions, written before the runs**

1. `vitweak` loses more soft parts than the stock car.
2. `vitkeep` and `vithard` lose none.
3. Headlights come off all four cars alike.

**Limits, fixed before the runs** (runs `mt11`, `mt12`; counted are bumpers, mirrors and wings by the way through the mounts)

- Q1 yes: `vitkeep` loses none and `vitweak` at least six, in both runs. No: `vitkeep` loses some in both runs.
- Q2 yes: `vitweak` loses more than the stock car and `vithard` none, in both runs. No: `vitweak` loses no more than the stock car in both runs.
- Doesn't count: fewer than four crashes of a car with body health below 0.9, an exception, or `packs.rpf` changed.
- At most three attempts.

## Results

**Attempt 1 (`mt11`, `mt12`), soft parts off by the way through the mounts, six crashes per car and run:**

| Car | `mt11` | `mt12` |
|---|---|---|
| `vitello` | 0 | 1 |
| `vitweak` | 1 | 3 |
| `vitkeep` | 0 | 0 |
| `vithard` | 2 | 4 |

No exception, `packs.rpf` unchanged, headlight cases came off all four cars by the collision queue, as in E037. By the limits **neither question is answered**: `vitweak` lost too few for Q1, and `vithard` lost some, which Q2 doesn't allow. Prediction 2 is wrong for `vithard`: a hundred times the value of +0x134 doesn't hold the parts, it rather loses more. So +0x134 is not the strength of a mount. `vitkeep` lost none in 12 crashes, which fits Q1, but the other cars lose too few for that to say much.

**Attempt 2, set `mt2`:** the condition a mount starts with (byte +0x14c of its record, times 10/255; 0 means 1), which the code shows to be what hits use up.

| Car | Byte +0x14c of all 12 mounts | Starts at | Limit |
|---|---|---|---|
| `vitello` | stock (bumpers 10, rest 0) | 0.39 and 1 | 0 |
| `vitfrag` | 1 | 0.04 | 0 |
| `vitfkep` | 1 | 0.04 | -1 |
| `vitfirm` | 255 | 10 | 0 |

Written before the runs `mt21`, `mt22`. Predictions: `vitfrag` loses soft parts in most crashes, `vitfkep` and `vitfirm` none.

- Q1 (does the limit decide?) yes: `vitfkep` loses none and `vitfrag` at least six, in both runs. No: `vitfkep` loses some in both runs.
- Q2 (new: does the starting condition decide how easily a part comes off?) yes: `vitfrag` loses at least six and more than three times as many as the stock car, and `vitfirm` none, in both runs. No: `vitfrag` loses no more than the stock car in both runs.
- Doesn't count: as before.

**Attempt 2 (`mt21`, `mt22`), soft parts off, six crashes per car and run:**

| Car | Mounts start at | Limit | `mt21` | `mt22` | Together |
|---|---|---|---|---|---|
| `vitello` | 0.39 and 1 | 0 | 3 | 1 | 4 |
| `vitfrag` | 0.04 | 0 | 12 | 13 | **25** |
| `vitfkep` | 0.04 | -1 | 2 | 3 | 5 |
| `vitfirm` | 10 | 0 | 3 | 4 | 7 |

No exception, `packs.rpf` unchanged.

- **Q1, by the limits: no.** `vitfkep` lost some in both runs, so the limit is not a lock. It is not without effect either: with the same worn mounts, 5 parts against 25. Four of the five are wings, for which the code has a way past the limit (three mounts, only `40c96fb3` left); that explanation came after the first run. The fifth is a front bumper, which has two mounts. The code has one more way past the limit, a body whose count of joints (+0x194) is 0, but nobody looked whether that was the case.
- **Q2, by the limits: half.** A low start makes parts come off far more often (more than three times the stock car and at least six, in both runs). A high start doesn't hold them: `vitfirm` lost 3 and 4, where none was asked for. Perhaps the value is cut off at 1; not looked into.

No third attempt: the question for a car maker is answered. Mounts can be made to let go early, but no number tried here keeps a part on for certain.
