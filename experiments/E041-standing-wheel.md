# E041: why does mesh on a wheel joint sometimes stand still?

24 December 2026, build 1.0.2.1. Follows E026: one spawn in 19 had a standing wheel joint, for the car's whole life, with the same file.

- **Q1** Where does the game put the turning into the joint, and what can stop it?
- **Q2** Is that what happened, and how often does it happen?
- **Q3** Can a car be built so that it can't happen?

## Read before the runs

- The angle is in the wheel object at +0x1280. +0x4e2a3f0 goes over the wheel's joints, turns the matrix (+0x4e2aff0) and hands it to the skeleton (+0x4e2a630).
- Before that it asks +0x4e2a530 for each joint and **skips the joint** if the answer isn't 0. The answer comes from the object at +0x170 of the car's body, which holds a row per joint; only asked if bit 0x40 is set in the byte at +0x1bc.
- The game's own rims and tyres are parts of their own and could get their turning elsewhere. That would fit E026, where they rolled and only the car's mesh stood.

## Test

`drive/wheels.rs` (`PHOENIX_WHEELS=1`) watches +0x4e2a3f0 and only reads. For every wheel of every car it adds up how far the wheel turned and how far its joint turned in the skeleton, counts the skipped updates, and says `turns` or `STANDS` (the joint turned less than a quarter of the way) after 12 and after 120 radians.

- Runs `ws11`, `ws12`: downtown traffic, hundreds of stock cars per run. They are also the last attempt of E036 (does the copy drive?), so its street group is in force.
- Runs `ws21` to `ws24`: the three copies of E026 with a mirror on `wheel_lf`, rolling, beside the stock car, each spawned twice per run (24 spawns with a mirror).

**Predictions, written before the runs**

1. Most wheels turn; some 5 % stand, and those are skipped at +0x4e2a530 in nearly every update.
2. If a mirror stands still in the pictures of `ws21` to `ws24`, its wheel is a `STANDS` line, and the other way round.

**Limits, fixed before the runs**

- Cause found: at least three standing wheels, all with skipped updates, and none of the turning ones skipped all the time.
- Wrong cause: standing wheels whose updates weren't skipped, or skipped wheels that turn.
- Doesn't count: no standing wheel in all runs (then only the count is worth something), or an exception.
- At most three attempts.

## Results

**Downtown, `ws11`, `ws12`** (2,267 cars set up, 1,014 rolled at least 12 radians; no exception, archives unchanged). Prediction 1 is wrong in both halves:

- **No update was skipped**, on none of the 4,777 wheels (last line of each wheel). The game's own cars never meet the condition at +0x4e2a530 here. The table of poses always says the same: held by "wheels and doors" only, never by an animation; no animation pass had run over any of the cars.
- By my measure 248 cars "stand", but always with all their wheels, and never one wheel of a car alone. The twelve cars with both kinds are car numbers used again for another car, or a car that changed as a whole. Most likely the skeleton of a car out of sight isn't brought up to date. So this measure says something only about cars in view, and nothing here looks like E026.

**Mirror on `wheel_lf`, `ws21` to `ws24`:** 24 spawns, no standing wheel. The log says `turns` for the wheel of all 24, and no update was skipped; the pictures, kept of the second round only (12 spawns), show the mirror at changing places each time. No exception, archives unchanged.

**By the limits attempt 1 doesn't count:** the fault didn't come, so its cause can't be seen. What is worth something is the count, now **1 standing spawn in 43** (19 of E026, 24 here), and that the suspected check at +0x4e2a530 let every update through on all cars seen. It isn't ruled out for the one bad spawn, since the watcher didn't exist then.

At this rate three standing wheels would need more than a hundred spawns. No further attempt so far; the user decides whether it is worth the time.

## Attempt 2: many more spawns

The user chose to go on with this row. Six runs with short views, a picture of every spawn (`run.py` now keeps those of each round), same three copies as before:

- `ws31` to `ws34`: the three mirror copies, 7 rounds each, 84 spawns.
- `zi1`, `zi2`: one mirror copy and the stock `zion2` in turns, 10 rounds each: 20 more spawns with a mirror, and 20 of the car that Vice City Studio saw without a front wheel on 2 of 16 spawns.

**Limits, written before the runs**

| Verdict | Needed |
|---|---|
| Cause in reach | at least 3 standing mirrors, and something in the log that all of them have and the turning ones don't |
| Rare, cause unknown | 1 or 2 standing mirrors: the count is recorded, their log lines are compared, nothing is claimed |
| Not seen again | 0 of about 104: then the rate is most likely below 3 in 100 for these copies |
| Doesn't count | exception, or fewer than 80 mirrors that can be judged |
| `zion2` | its fault counts as repeated from 2 cars without a wheel in 20 |

**Prediction, written before the runs:** 1 or 2 standing mirrors, not always the same copy; `zion2` loses no wheel, because the look it wears here is fixed.

**Seen in `ws31`, 21 spawns, before the other runs**

- **Two mirrors stood still** for all four pictures (`vitrkmn` round 5, `vitrkmo` round 1), and one more for the first two, then it turned (`vitrkmn` round 4).
- **The whole body is drawn standing still, not just the wheel joint:** the stock brake disc and its five bolts keep their place too, in the rest position, and so does the height of the hub. The hub of the late one jumps up at the moment its mirror starts to turn.
- **The skeleton isn't the cause:** the log says `turns` for these wheels, with no skipped update. The fault lies between the skeleton and the picture.
- The rims and tyres of the game are parts of their own, which hides the fault on a stock car. That it is there too is an idea, not seen yet.

**Added for the remaining runs, before they started:** `ws34` has the stock Vitello beside the copies (5 rounds of 4 cars instead of 7 of 3). `drive/wheels.rs` writes down the memory of the driven car and of what it points to, at 3, 8 and 20 radians, for comparing frozen and moving cars. Prediction: at least one word of it differs between all frozen and all moving spawns; and a stock car's brake disc freezes too, in about 1 of 10 spawns.

**Seen in `ws32`, 21 spawns:** no mirror stood still throughout, one in the first picture only (`vitrkmn` round 2). Together 2 of 42 for good and 2 of 42 for a moment. No exception, archives unchanged.

**Seen in `ws33`, 21 spawns:** none stood throughout, 3 in the first two pictures (`vitrkmn` round 2, `vitrkmo` rounds 2 and 6). Together, 63 spawns: 2 for good, 5 for a moment.

**Correction.** "The skeleton isn't the cause: the log says `turns`" was too quick. That line sums up the whole spawn, the drive after the pictures included. The memory records show it: they are written after 3 radians of turning. All 18 other spawns got there during the pictures, the 3 standing ones only afterwards, in the driving test. So during these pictures the wheel had turned less than half a turn **in the game's own simulation**. The fault may lie in how the test sets the car rolling and not between skeleton and picture.

- **Attempt 3, `ws35`** (same copies, 7 rounds): the log now follows angle, drawn angle and place of the car every 30 updates. **Written before the run:** if the simulated angle stands still too while a mirror stands, it is no drawing fault. If the angle runs on, it is one. Needs at least one standing mirror. I expect that the angle stands still.

**Seen in `ws34`** (5 rounds, stock Vitello beside the copies): `vitrkmk` rounds 4 and 5 stand in the first two pictures, then turn. I had named these two beforehand from the log: their 3 radians were reached late. In these pictures the game's own rim stands with the mirror, so it isn't something our copies' wheels do alone. The stock Vitello turned in the rounds I could judge.

**A crash at start-up, once:** the first try of `ws35` ended in a call to address 0 in the game's job queue (RVA 0x4896390), some 1500 frames in, before a car of mine existed. No other run has it. Kept as a single event (`ws35crash`); the run was repeated.

**Seen in `zi1` and `ws35`, 41 spawns with the log of angle and drawn angle:** after every spawn the wheel turns in the simulation first, while the drawn joint stays at exactly 0. Between update 90 and 120 it jumps to the simulated angle and follows from then on. That was so in 35 of the 41 spawns. In 3 the joint followed from the first or second reading on, and in 3 the car began to roll only after update 90, so nothing could be seen. **The stock `zion2` does the same**, in all its 10 spawns. No update was skipped by the check at +0x4e2a530. In `ws35` no mirror stood in the pictures, so attempt 3 has no standing mirror to judge.

**Seen in `zi2`:** the same delay, 16 of 20 spawns, copy and `zion2` alike; none longer than 120 updates. In the pictures of both runs the stock `zion2` has both wheels of its right side in all 20 spawns (once still as the coarse far shape); its left side isn't in the picture. **Its missing front wheel is not repeated.**

## Verdict on row 7

- **119 spawns with a mirror** (`ws31` to `ws35`, `zi1`, `zi2`): 2 stood still in all their pictures, 7 only in the first one or two. By the limits: **rare, cause unknown.**
- **What is known now:** the drawn wheel starts late after nearly every spawn, some 100 updates after the simulated one, on stock cars too. A longer wait of the same kind would explain all nine, but none of them came while the log followed both angles. So this is an idea with support, not a cause.
- **For producers:** nothing of the add-on makes it; no change to a car is needed. Three attempts are used up; the trace line `wheeltrace` stays in the test mod.
