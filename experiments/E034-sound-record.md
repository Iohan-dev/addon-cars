# E034: which name leads a car to its sounds?

24 December 2026, build 1.0.2.1. Follows E016, where recordings could not tell cars apart.

- **Q1** Does the field `audioNameHash` of the type record choose the sound?
- **Q2** What does an add-on sound like if the field is empty, as in all 327 stock types?
- **Q3** Where are the sounds themselves?

## Read before the runs

- `soundrec.py`: the sound table holds 262 car records (kind 9), 260 of them in its own list of cars. The two others are `default_car` and `default_bike`, and code names both. 256 of 327 stock types have a record under their own model name. Every record is stored under two names, a 32-bit and a 64-bit one; the 64-bit one is the model name's murmur hash.
- Code: one function (+0xdef480, called only from +0xdef2c3) picks the record of a car, in this order: a one-time override in the car's audio object (+0x62c, a 32-bit name), the record under the model's own 64-bit name, then `default_car` (`default_bike` for two-wheelers). `audioNameHash` is not read there, nor within 512 bytes of any of the lookups looked at.
- A public note says the type's `gameName` chooses the sound (Vice City Studio, seen with test tones on a copy of `bogan`). In the stock data 25 types have a record under their own name but none under `gameName`. Tested here as car E.

## Test

Vitello copies that differ in one field (`lab/fields.sh sn1`):

| Car | Name | Change |
|---|---|---|
| A | `sndnone` | none |
| B | `sndvite` | `audioNameHash = vitello` |
| C | `sndraid` | `audioNameHash = raiden` (electric) |
| D | `sndmul2` | `audioNameHash = mule` (diesel lorry) |
| E | `sndgame` | `gameName = raiden` |

The test mod (`phoenix77gt/drive/sound.rs`) watches the one picking call and logs the model and the record that comes out. This reads the car's whole record, so more than the engine slot the plan spoke of. Four cars fit in a run: `sn11` A C raiden vitello, `sn12` D B mule E, then in another order `sn21`, `sn22`.

**Predictions, written before the runs**

1. In the plan, before the code was read: A `default_car`, B Vitello, C Raiden, D Mule.
2. After reading the code, and this is the one I expect: A, B, C, D **and** E all get `default_car`; the stock cars get their own records.

**Limits, fixed before the runs** (T3 of the plan)

- Passed (field works): C and D get the records of the stock `raiden` and `mule` in both runs.
- Failed (field does not work): C and D get the same record as A in both runs.
- Doesn't count: a stock car does not get its own record. Then the method is wrong, not the field.
- E is judged the same way.
- If the field fails (T7): the override is filled in for one copy, from the test mod. Passed: it gets the donor's record at both spawns of two runs, without an exception, and still plays it 60 s later.

## Results

### T3: the field

| Car | `sn11`, `sn12` | `sn21`, `sn22` |
|---|---|---|
| A `sndnone`, B `sndvite`, C `sndraid`, D `sndmul2`, E `sndgame` | `default_car`, all five | the same |
| stock `raiden`, `mule`, `vitello` | their own record (`vitello` missed in `sn11`: my list of lines was too short) | their own record |

Prediction 2 holds, prediction 1 is wrong for B, C and D. **The field does not work by itself, and neither does `gameName`.** In each run 65 to 76 other stock models got the record of their own name, so the method reads the right thing.

### T4: recordings

Doesn't count, by the limit set in the plan: the stock Raiden and the stock Vitello differ by 5 to 12 dB when idling and 5 to 7 dB when revving, but two recordings of the same car differ by up to 9 and 7 dB. The airport is too noisy. Same trouble as in E016.

### T7: the override, filled in from the test mod

`sa1` and `sa2` don't count: I asked for longer views than the test mod allows, so it did nothing. Repeated as `sb1` and `sb2`.

| Run | Filled in | At the spawn | Afterwards |
|---|---|---|---|
| `sa3` | B `vitello`, D `mule`, A `raiden`, E nothing | B, D and A got the donor's record at both spawns, E `default_car` | the same while the car was there (views too short for 60 s) |
| `sa4` (control) | nothing | stock `mule`, `vitello`, `raiden`: their own | |
| `sb1`, `sb2` | A `raiden` | the Raiden's record, both spawns, both runs | looked at every 10 s: the same up to 120 s, as long as the car was there |

No exception, `packs.rpf` unchanged. **Passed:** 60 s were asked for, in 2 of 2 runs.

### T6: the way to the recordings

`soundrec.py --way vitello raiden` follows both cars to named entries of `audio.rpf`: the Vitello's engine (object 005baf65) has two banks of its own with 29 of its 101 recordings, the Raiden's slot for electric engines has 14 recordings, two of them in a bank of its own. **Passed.** One bank that every petrol engine names once was not found (SOU-003).

### T5: listening

Built from `sa3` and `sa5` (copies with their donor's sounds) and stock clips of `sa4`, `sn11`, `sn12`, `sn21`, `sn22`: three rounds of 9 s clips, every clip used once and equally loud (`tools/lab/blind.py` in the project repo). The key is in a separate file and stays closed.

**Doesn't count (24 Dec): the user heard only the car radio.** The title turns it on when the player gets in, and the test mod never turned it off. It shows in the numbers too: the stock Raiden, electric and standing still, is at -58 and -55 dB in two of its eight recordings and at -38 to -43 dB in the other six. So the radio is also a likely cause of the noise that made T4 not count; "the airport is too noisy" was a guess.

Written before the next runs (`rq1` to `rq4`; a first try with seven cars in one run was refused before the start, four is the most), radio off in the test mod (`_TURN_LOCAL_PLAYER_RADIO_OFF`, asked again every frame):
- the fix holds if the Raiden and its copy `sndnone`, idling, stay below -50 dB in every take, and the log shows the radio off;
- it fails if one take is above; then something else plays too;
- T4 is measured again on these runs, with the limits of the plan unchanged;
- new clips stop before the horn, so that it can neither give the car away nor set the loudness.

**First fix failed (`rq1`, `rq2`), and my cause was only half right.** The Raiden stayed at -40 and -37 dB, `sndnone` was at -59 and -38 dB. The log says that the player's own radio was off from the start, so there was nothing to turn off. A picture of the whole recording shows it: music or speech begins when the player sits in a car, ends when that car is gone, and is another programme in every car. Three of the eight cars had none. So it is the **car's** radio, which has calls of its own (`_GET_ENTITY_RADIO_IS_ON`, `_TURN_ENTITY_RADIO_OFF`).

**Second fix**, from `rq3` on: these calls for the car the player sits in, logged with the state before. Same limits.

**Second fix works (`rq3` to `rq6`), with one take over the limit.** The log shows the radio on and then off for the cars, no music or voice is left in the 22 takes whose pictures were looked at, no exception, `packs.rpf` unchanged. Seven of the eight takes of the Raiden and `sndnone` stay below -50 dB; one (`rq5`, first car) is at -45.6. By the wording that is a miss. Its cause is a single low thump about 1 s after the start, which `sndmul2` in `rq6` has too; without that second the take is at -55. What the thump is wasn't looked into.

**New clips:** 5.8 s from 1.4 s on, which leaves out the thump and a chirp at 0.7 s that all Vitello bodies make (stock and copies, not the stock Raiden and Mule) and that would have given a wrong hint. In that stretch all eight electric takes are below -50 dB. New folder, new closed key; the old key was never opened. Waits for the user.

**T4 again, radio off.** For the Raiden it still doesn't count by the plan's limit: two takes of the silent car differ by up to 7.5 dB when revving, as the profile then only compares background noise. What the levels show, without a limit set beforehand: revving, the Raiden and `sndnone` are at -51 to -60 dB, the stock Vitello at -36. The two cars with an engine can be compared: revving, `sndvite` differs from the Vitello by 0.8 to 2.2 dB (two takes of the Vitello: 0.7 to 1.6), `sndmul2` from the Mule by 0.8 to 2.0 (Mule: 0.6 to 0.9), and `default_car` from the Mule by 5.1 to 7.6.

**The user's answers (24 Dec), then the key opened: all nine right, three rounds of three. T5 passed.** They also said of the Raiden that it doesn't sound like an engine but "like a cone being hit". So for the Vitello and the Mule the borrowed engine was heard; the Raiden's copy was only told apart, and may have been told by its silence alone.

### T8: what knocks in the Raiden's clips?

**Read in the old recordings (`rq1` to `rq6`), before any new run:** all clips were made equally loud, which turned the Raiden's up by about 35 dB (from about -62 dB to the level of the others). In most of its takes short knocks of about -46 dB stand out, mostly while gas and handbrake are pressed (3 to 6 s), seldom while idling. The stock car has them as well as the copy. With a petrol engine at -36 dB they could not be heard.

Hypotheses and predictions, written before the runs `kn1` and `kn2`:

| | Cause | Prediction |
|---|---|---|
| H1 | the car works against the handbrake (tyres, suspension, body) | knocks with gas and handbrake, not with the handbrake alone; in every car |
| H2 | the Raiden's own sound record | in the Raiden and its copy, not in a copy with `default_car` |
| H3 | the place | also with nothing pressed |

**Runs:** stock Raiden, `sndnone` with the Raiden's sounds, `sndgame` with none borrowed; views `quiet` (nothing pressed), `hold` (handbrake from 3 to 6 s), `rev` (gas and handbrake from 3 to 6 s), `sprint` (drives off). Two rounds a run, order of the cars changed, levels as recorded.

**Limits:** a knock is a step of 20 ms at least 9 dB over the median of its stretch (3.3 to 6 s). Cause found: at least 3 in the predicted part and at most one in the others, in both runs. Otherwise not found; at most three attempts. The motor counts as heard if the Raiden **and** its copy have a tone in `sprint` that rises with the speed and stands 10 dB over the same band in `quiet`, in both runs. A run with the radio on, or a car that didn't move in `sprint`, doesn't count.

**`kn1`, first attempt: not found by the limits.** No step of 9 dB in any part. The spectrogram shows why: the knocks are there, but the low background was louder than in the old runs and hides them. A knock is a click with all tones from 400 Hz to 9 kHz at once.

**Second attempt, counter changed after `kn1` and before `kn2` was looked at:** a click is a moment at which at least 70 % of 24 bands from 400 Hz to 9 kHz jump by 7 dB together. On the old runs it finds 28 clicks in the eight silent takes while gas and handbrake are pressed, and none in any take in the 1.7 s before that, birds included. The limits stay (3 in the predicted part, at most one elsewhere, both runs).

**Third attempt, written before `kn3`:** `rev` first, as in the old runs, on three equal Vitello copies with the sounds of three electric stock cars, Raiden, Neon and Caddy. If the clicks belong to the Raiden's record (H2), only the first copy has them; if to the car working against its handbrake (H1), all three.

**`kn2`, second attempt: points to H2 or H1, not decided.** Clicks while gas and handbrake are pressed: stock Raiden 1 (its first take counted 19, but all of them sit at gaps of the recording, 51 in that take, so it doesn't count), `sndnone` 2 and 3, `sndgame` 0 and 0. With nothing pressed or the handbrake alone: 0 to 2 in every car. So the clicks need the gas (H3 is out), but the limit of 3 isn't reached in every take, and the loud engine of `sndgame` could hide them.

**The motor is heard while driving: passed.** In `sprint` a set of tones rises with the speed. Averaged along the speed, they stand out at 44 to 45 and 68 to 69 Hz per m/s on the stock Raiden and at 47 and 71 to 72 on `sndnone`, in both runs, 19 to 36 dB over the same band in `quiet`. `sndgame` has none of them. One of the four Raiden takes doesn't count: the car stood still after 5 m.

**Recording faults ruled out for the clips the user heard:** the takes of `rq3` to `rq6` have no gap of 2.5 ms or more. Their waveforms show real sounds: short hits that fade within 0.1 s, the first at 3.1 s, when the gas goes down, the next ones about 0.3 to 0.9 s apart.

**`kn3`, third and last attempt: points to H1, but the limits are missed by two takes.** Clicks while pressed, two rounds each, no take spoiled by gaps:

| Sounds of | gas and handbrake | handbrake alone |
|---|---|---|
| Raiden (`sndnone`) | 1, 4 | 0, 0 |
| Neon (`sndvite`) | 7, 6 | 0, 0 |
| Caddy (`sndraid`) | 6, 8 | 3, 0 |

All three knock, so the Raiden's own record (H2) isn't the cause. Raiden 1 is under the limit of 3 and Caddy 3 over the limit of one elsewhere. The log of the same run shows the body rolling to and fro by about 0.1 to 0.2 degrees (`rot` 0.0045 to 0.0092) only while gas and handbrake are pressed; with the handbrake alone it stands still to the fourth decimal. **Verdict: most likely the car working against its handbrake. Not proven:** which part makes the sound (tyre, suspension, drive), and whether a petrol car has it under its engine. A listening test of an electric car must use driving, not gas with handbrake.
