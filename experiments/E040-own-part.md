# E040: can an add-on have a workshop part of its own?

24 December 2026, build 1.0.2.1. Follows E017 and E023 (a copy wears stock parts) and E039.

- **Q1** Does a new part, with its own name, its own model row and its own model file, fit on an add-on?
- **Q2** Does the game's workshop list it?
- **Q3** What does it do in a crash?

## Read before the runs

- A part's model file is of the same kind as a car's (a fragment, streaming type 3), only small: 17 to 42 kB unpacked for three Vitello spoilers. They lie in one archive inside `levels.rpf`, under names such as `vitello_spoiler_histr_16`.
- So a part of its own needs three things: a part record, a model row, and one more file declared like the car's own files. The table allows new records, since every add-on already brings one part (its body) and one model row.
- A stock workshop part has shop flags (8 bytes at +0x40) and an item with a price. The family record holds the flags of all its parts together (+0xa0, true for 340 of 367 families).

## Test

`tools/ownpart.py`: set `pt1` with two Vitello copies. `vitpara` is the car. The two records of the body of `vitparb` become the new part `cce865b8`: slot, item, flags, features, joint and hidden joint of the stock spoiler `40231da0`, with the model file `vitpara_spoiler_histr_16`, a renamed copy. It takes the place of `40231da0` in the list of `vitpara`. `vitparb` is never spawned.

Q1: view `tryparts` on `vitpara` and on the stock Vitello: own spoiler on, off, stock spoiler `40231da0` on, off.

**Predictions, written before the runs**

1. The own spoiler fits on `vitpara` and is seen in the picture, in the place where the stock one sits.
2. It also fits on the stock Vitello, since this call takes any part (E023).
3. After taking it off, the car's fixed small spoiler is back.

**Limits, fixed before the runs** (runs `pa11`, `pa12`)

- Passed: 1 and 3 hold in both runs, the slot holds `cce865b8`, no exception, `packs.rpf` unchanged.
- Failed: the slot stays empty, or holds the part but nothing is seen, in both runs.
- Doesn't count: the stock spoiler isn't seen on `vitpara`, or a car fails to spawn.
- At most three attempts.

### Q2, written before its runs (`pa21`, `pa22`)

The workshop asks the title for the parts of a slot with the call `0x0E0FD900737C79F8` (car, slot, list of shop kinds, answer; name and the need for a list from the public notes of real-garages-vi, layout read in +0x4ab0790). It names only parts with a shop flag of the kinds asked for. The mod makes this call for the slot `8cb81681`: once with all 48 kinds, once each with 2, 7, 10 (the three flags of our part) and 11 (not one of them).

**Predictions**

1. On `vitpara` the answer for all kinds, 2, 7 and 10 holds `cce865b8` and not `40231da0`, whose place it took. With 11 it is missing.
2. On the stock Vitello it is the other way round.

**Limits**: passed if 1 and 2 hold in both runs; failed if `cce865b8` is missing on `vitpara` in both; doesn't count if the stock car's list is empty. Driving into a workshop stays a run of its own.

## Results

**Attempt 1, `pa11`, `pa12`:** in every step the slot held what was asked for, on both cars, with no exception and the archive unchanged. But each part stayed on for only 0.7 s, less than the time between two pictures: `pa11` shows one spoiler on `vitpara`, `pa12` none at all, and neither says which. By the limits this **doesn't count**.

**Attempt 2, written before its runs:** `pa21` and `pa22` also answer Q1. The mod now leaves a part on if the same is asked for again: own spoiler for four steps (2.8 s), off for two, stock spoiler for four. Predictions and limits of Q1 as above.

**`pa21`:** Q2 as predicted: on `vitpara` the call names `cce865b8` and not `40231da0` for all kinds and for 2, 7 and 10, and neither with 11; on the stock Vitello it is the other way round. Q1 not: the slot held `cce865b8`, but the pictures of the own spoiler's time show the car's low fixed wing. The stock spoiler `40231da0` was seen in its time. Both cars alike.

Supposed cause (**wrong**, see attempt 3): a part's model comes in three files like a car's (`vitello_spoiler_histr_16`, `_mid`, `_hi`), and `ownpart.py` had copied only the first, coarse one. So close to the car there was nothing to draw.

**Attempt 3, the last, written before its runs (`pa31`, `pa32`, set `pt2`, and before the pictures of `pa22` were seen):** the same part with all three files. Predictions and limits of Q1 as above. If the own spoiler still isn't seen, Q1 is recorded as "not with these three things alone".

**`pa22`:** the same as `pa21` in every point. So **Q2 is passed**: the workshop's list call names an add-on's own part.

**Attempt 3, `pa31`, `pa32`: failed.** Slot, archive and log as before, no exception, but during the own spoiler's time the car's low fixed wing is on the pictures of both cars, in both runs. The stock spoiler `40231da0` was seen in its time. **Q1, by the limits: not with these things alone** (part record, model row, three model files). That was the last attempt.

How far it got, from the byte counts in the logs of these runs: the loader registered all files and the title read their first 16 bytes. The contents were never read; in each of the three detail levels the only full reads are those of the car. So the title doesn't ask for the model of the part at all. The fault lies between the part's record and the request for its file, not in the file. Not looked into further: whether the title turns a part's model name into a file number at a time when the add-on's files aren't registered yet.

### Q3, written before its runs (`pc11`, `pc12`)

Read in the files (`tools/partfiles.py CAR --cage`): on all seven cars the cage of a part has the same nodes as the cage of one body of the car, apart from a shift: `chassis` for parts on the chassis, `bumper_f` for splitters and canards, the lids for bonnets. Only the Vitello's three bonnets match no body. So a part should bend with the body that carries it, without rules of its own.

Test: cars `vitfrag` (weak mounts, set `mt2` of E038, so that bumpers come off often) and the stock Vitello. The mod fits splitter `69348d3f`, canards `5b9eda5e` and spoiler `763b09cf`, drives the car into the wall at 25 m/s, then looks at the front. Two rounds per run.

**Predictions**

1. When the front bumper comes off, splitter and canards go with it. None hangs in the air.
2. When it stays on, they stay on it and are bent with it.
3. The spoiler stays on the car.

**Limits**

- Passed: over both runs at least two crashes with the bumper off and two with it on, and 1 and 2 hold in all of them that can be judged from the pictures.
- Failed: a part hangs in the air or stays whole on a bent bumper in both runs.
- Doesn't count: a part wasn't fitted, or fewer crashes than that.
- At most three attempts.

**Q3, attempt 1 (`pc11`, `pc12`).** All three parts were fitted on every car, no exception, archives unchanged. Pictures of the second round overwrote those of the first, so four crashes are left, and in two of them freight hides the front.

- Bumper off, seen in one crash of each run: in `pc11` the bumper of the stock Vitello lies on the ground **with the canards still on it**, in `pc12` the nose of `vitfrag` is bare. Neither splitter nor canards hang in the air. Prediction 1 holds in both.
- The spoiler stays on in the three crashes where the tail can be seen.
- Bumper on: no crash that can be judged. So by the limits the attempt **doesn't count** as passed.

**Attempt 2, written before its runs (`pc21`, `pc22`):** only prediction 2 is open. View `bumpnose` knocks the car against the wall, first at 14 m/s, then again, with the camera ahead of the nose. Cars: the stock Vitello and `vitfkep` (bumper limit -1). No second round. Limits as above; the two crashes with the bumper off from attempt 1 count.

**Q3, attempt 2 (`pc21`, `pc22`): passed, narrowly.** No exception, archives unchanged.

- Bumper off on three of the four cars (`vitfkep` twice, the stock Vitello once). Each time splitter and canards are gone from the nose; in `pc22` the bumper lies on the ground with the canards on it. With attempt 1 that makes five crashes of five.
- Bumper on: the stock Vitello in `pc22`, after two knocks. The first loosens the bumper, the second lets it drop at one side, and splitter and canards move with it both times. These are the two cases the limit asks for, but on one car in one run.
- The spoiler stayed on wherever the tail can be seen.

So Q3: a part follows the body whose cage it copies, on the car and off it. Only stock parts of the Vitello on bumper and chassis were tried; how far a part is dented itself can't be judged from these pictures.

### Q1 again, with a new lead (24 December, written before `pa41`, `pa42`)

**The lead, read in the program:** the Gemini worker traced how a part's model is asked for; I repeated the deciding points.

- The table row of a part's model (`CVehicleModElementData`) names its model by hash. While the tables load, `0x2011050` looks this name up among the **model records** (kind `35113883`) and keeps the place at `+0x28` of the row, or 0. `0x2e0ef70` clears the mark "still to do" either way, so it is never tried again.
- With 0 there, the builder of the fitted parts (`0x3812ec0`) asks for no file. That fits attempt 3: files registered, contents never read.
- The catalogue of the Vitello holds 152 such records, one for `vitello` and one for each part, `vitello_spoiler_histr_16` too: its name, its three files (`_hi`, `_mid`, plain) and its box. A car add-on brings such a record for its body (E007: without it only wheels and driver are drawn). My test part had none: `ownpart.py` left the record of `vitparb` under its old name.

So the guess in "how far it got" was wrong: not the time of registration is the matter, a record was missing.

**Test:** `ownpart.py` now also gives the model record to the new part (name, three files, the stock spoiler's box). Set `pt3`, otherwise as `pa31`.

**Prediction:** the own spoiler is seen on both cars in its time. **Limits:** as for Q1; passed if both runs show it on `vitpara`, failed if the car's low fixed wing is seen instead in both. No further attempts on this lead if it fails.

**`pa41`, `pa42`, 24 December: Q1 passed, 2 of 2, as predicted.** The own spoiler `cce865b8` is seen on `vitpara` and on the stock Vitello in its time, the car's low fixed wing comes back when it is taken off, and the stock spoiler follows. No exception, archives unchanged.

The two spoilers look alike, since the own one is a renamed copy. That the title drew ours is shown by the counts of bytes read from the add-on's files: in the own spoiler's time they rise by 27264, 166592 and 229680, the sizes of our three files less the 16 bytes read before, once for each car. In `pa31`, without the model record, they didn't rise.

**So a part of its own needs four things:** the part record, the element row (`CVehicleModElementData`), the **model record** (kind `35113883`, name, three files, box) and the three files. Not tried: a part with a shape of its own (this one is a copy), own collision, buying it.
