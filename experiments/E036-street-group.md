# E036: who picks the cars for the streets, and can an add-on be one of them?

24 December 2026, build 1.0.2.1. Follows TRA-001.

- **Q1** What leads from a place and a time to one of our street groups?
- **Q2** Does an add-on drive in traffic if it stands in such a group?

## Read before the runs

`schedule.py` reads `levels/americas/popcycle` (row 2077 of `levels.rpf`):

- 137 schedules. Each has classes (saloons, pickups, vans ...) with a weight for 12 times of day, and each class has groups with a weight. All 79 groups named there are among the known ones: 69 of the 553 street groups and 10 of the custom ones. **That is the missing link.**
- The Vitello is in 8 street groups, and none of them is in a schedule. A copy put into one of those, as planned, would probably never have shown up. So a group that is in use is taken instead.
- A public list of map areas (NotHGM/gta6-hash-database, from Zia-ullah-khan's car spawn maps) gives the test place at the airport the schedule `e499b058`. There every weight is the same all day.

## Test

The entry with the street groups in `data.rpf` is replaced in memory only, in the test profile only, as the user allowed on 24 December. `streets.py` makes the bytes: the copy is added to one group with a chance of 16 beside 1 for each stock model. The entry keeps its size, and the stock entry's hash must match before anything is replaced (`vfs-port/stage3/streets.rs`).

Counting: the hook of E034 logs every car the game sets up, with its model. The test car itself is a stock Vitello; the copy is never spawned by the test mod. So every line with the copy's name is a car the game put there.

| Run | Street groups |
|---|---|
| `tr01` (control, runs first; it also decides which group is taken: the one whose stock models show up most) | stock |
| `ts1`, `ts2` | with the copy |
| `tr02` (control, last) | stock |

**Limits, fixed before the runs**

- Passed: the copy shows up in both changed runs and in neither control, no exception, `data.rpf` and `packs.rpf` unchanged.
- Failed: it shows up in neither changed run, although stock models of the same group do.
- Doesn't count: the stock models of the group are missing too, or the entry was not replaced.

## Results

**`tr01`, control at the airport: the place is wrong, not the question.** With traffic on the game set up 570 cars, with traffic off 456 to 667 in six earlier runs, and the counts per group are the same but for two groups (`boxville` 24 against 0 to 11, one SUV group 16 against 0 to 5). Most are lorries, vans and airport vehicles that stand or drive there on purpose; the saloon groups, the heaviest of the schedule, are almost missing. So hardly any street traffic reaches the airport.

**Change, made before any changed run:** the runs go to a busy street downtown (-652.87, -182.82, 2.39; the place is from a scene file of PengVIn), which lies in the schedule `2ad14852`. Saloons have 27 of 97 there by day, and 75 % of them come from the group `c3fc1123` with nine models. New names: `td01` (control, first), `ts1` and `ts2` (changed), `td02` (control, last). The limits stay as they are.

**`td01` (control) and `ts1` (changed), downtown:** 1,042 and 1,122 cars set up, 60 and 40 of them from the group `c3fc1123`. The copy: none in either, although it has 64 % of the group in `ts1`.

**Added after `ts1` and before any further result:** two causes would look the same, a changed entry that the game never uses, and a game that picks the copy but doesn't put it on the street. Run `te1` tells them apart: the same place in the same group, but with the stock `emerus`, which is in no street group (TRA-001). If it shows up, the changed entry works and the copy is held back for a reason of its own. If it doesn't, the entry is not used and `ts1`, `ts2` don't count.

| Run | Street groups | Cars set up | From the group (nine stock models) | The copy |
|---|---|---|---|---|
| `td01` | stock | 1,042 | 60 | 0 |
| `ts1` | with the copy | 1,122 | 40 | 0 |
| `ts2` | with the copy | 1,046 | 47 | 0 |
| `td02` | stock | 1,076 | 93 | 0 |

No exception, `data.rpf` and `packs.rpf` unchanged. By the limits this is **failed**, unless `te1` shows that the entry is not used. The stock models are fewer in both changed runs than in both controls, as they would be if the copy were picked and then given up; four runs are too few to lean on that.

**`te1` (stock `emerus` in the group): 0 as well. So the changed entry was not used, and `ts1`, `ts2` don't count.** That the stock models were fewer there was chance.

**`te2`, a short run that only logs the reads of `data.rpf`:** the game takes the entry once, with a plain file read in two pieces (65,536 and 4,096 bytes, not packed), and got the stock bytes: their hashes are those of the archive. The loader's override (`register_vfs_override`) covers only the other way of reading, DirectStorage. For the vehicle metadata of `packs.rpf`, which is read that way, it works.

**Change, attempt 2:** the entry's bytes are now also put into plain reads, through the loader's own watcher (`after_read`), only where exactly the checked stock bytes stand. Same entry, in memory, test profile only.

Written before the next runs:
- `te3`: the changed entry with the stock `emerus`. Its log must show both pieces with our bytes (`ours=65536` and `ours=3984`). If the Emerus then shows up, the entry is in use. If it doesn't, the group is not the way in, and `ts3`, `ts4` can't count as failed.
- `ts3`, `ts4`: with the copy. The limits above stay; the controls are `td01` and `td02`.

**Attempt 2: passed by the limits set at the start.**

| Run | Street groups | Cars set up | Nine stock models of the group | Added model |
|---|---|---|---|---|
| `td01`, `td02` (controls) | stock | 1,042 and 1,076 | 60 and 93 | copy 0 and 0 |
| `te3` | with the stock `emerus` | 1,001 | 40 | Emerus **6** (0 in all other runs) |
| `ts3` | with the copy | 1,173 | 66 | copy **2** |
| `ts4` | with the copy | 753 | 24 | copy **1** |

The logs show both pieces served with our bytes, no exception, `data.rpf` and `packs.rpf` unchanged. The test mod never spawns the copy, so the game made those cars.

**What this doesn't show:**
- The added model has 16 of 25 chances (64 %) in the group, but made up 13 % (`te3`), 3 % (`ts3`) and 4 % (`ts4`) of its cars. So the number isn't a plain share. Not looked into; one candidate is that the game prefers models that are already loaded.
- Whether the copy drives with a person in it. `ts5`, meant to follow its position, doesn't count: the test mod asked for nearby cars while the world was loading, that call faulted and the run ended before any test. Repeated as `ts6`, `ts7`.

**`ts6`, `ts7`, 24 December:** the copy came again, 3 of 527 and 3 of 600 cars; no exception, archives unchanged. That makes four runs of four. **Whether it drives is still open:** the call that finds the nearest car gave no answer all the time and made the second and third round of each run fail, so no position was logged. The mod now lists nearby cars with the set calls that worked in E024; `ws11` and `ws12` (E041) are the last attempt.

**`ws11`, `ws12`: the copy drives.** It came again in both runs (5 and 2 cars, 8 % and 3 % of the group), no exception, archives unchanged. The list of nearby cars stayed empty again, so there are no positions. But the wheel watcher of E041 ran in the same runs and logs each car whose wheels have turned 12 radians, some 4 m of road: four copies, three in `ws11` and one in `ws12`, with all four wheels, each as far as the others. The test mod never spawns or drives the copy, so the game drives it. Nobody was seen at its wheel, and none was followed for longer (no copy reached the second mark of 120 radians, some 40 m).
