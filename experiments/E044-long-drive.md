# E044: does a scripted driver get an add-on through traffic?

- **Question (TRA-002, TRA-003):** a created person has driven an add-on for 4 s on an empty airport. Does it also work for a minute on a street, with crossings and other cars, as well as with the stock car?
- **Read first:** Kerosene (ACDevkit, MIT) uses the same driving call and the same calm style, 786603, for its Auto Drive. Its rules, taken over as limits: stuck means standing for 25 s, and waiting behind a vehicle is not being stuck. Its code is not used.
- **Method:** downtown street of E036, traffic on. View `trynpc` creates the person, seats it, puts the player on the passenger seat (`PHOENIX_DRIVE_RIDE=1`, so that the game keeps the streets around the car loaded) and gives the task to drive about at 12 m/s. Views `ride1` and `ride2` let it go on, filmed from behind. Place, speed, engine and body health, cars within 100 m and the nearest one ahead are logged every 0.5 s.
- **Cars:** a Vitello copy without changes, then the stock Vitello, one drive each per run. Runs `ld1`, `ld2`, `ld3`.
- **Limits, written before the runs:**

| | |
|---|---|
| Passed | in 3 of 3 drives the copy covers at least 70 % of the stock car's median distance, is never stuck, and has at most one crash more than the stock car in total |
| Failed | stuck, off the road or short of that distance in 2 of 3 drives, while the stock car isn't |
| Mixed | one bad drive: two more, then at least 4 of 5 must be good |
| Doesn't count | the stock car fails too, or fewer than 5 other cars came within 100 m |

  Stuck: standing for 25 s with no vehicle within 15 m ahead. Crash: speed drops by at least 3 m/s within 0.5 s and engine or body health falls.
- **Prediction, written before the runs:** passes; the driver uses the donor's driving profile and layout, which the copy shares.
- **What the numbers can't tell:** whether it looks natural. That is for a person to judge.

## Result

| Run | Copy | Stock Vitello | Counts |
|---|---|---|---|
| `ld1` | 403 m, longest stand alone 3 s, no crash | 307 m, 18 s, no crash | yes |
| `ld2` | 321 m, 1 s, no crash | 114 m, 44 s: its driver left the car after 20 s | no, the stock car failed |
| `ld3` | 297 m, 24 s, no crash | 334 m, 11 s, one crash | yes |
| `ld4` | 583 m, 4 s, no crash | 408 m, 2 s, no crash | yes |

About 80 s each, 22 or more other cars within 100 m at every moment. The limit is 70 % of the stock car's median (334 m), so 234 m. **Passed: 3 of 3 drives that count**, and the one that doesn't count was good for the copy as well. `ld4` was added because `ld2` doesn't count. Close to the limit: in `ld3` the copy stood for 24 s with nobody within 15 m ahead (limit 25 s).

Why the stock car's driver got out in `ld2`: he was a passer-by. The test took the nearest person, who stood 1.55 m away; the one it creates stands at 2.005 m, as in all other drives (found with `dv3`, below).

**Still open:** whether it looks natural; a person has to judge that.

## Three cars at once, and letting them go

- **Method:** same street. View `trythree` puts two more cars of the same model 15 and 23 m behind the first and gives each of the three a driver. After 25 s the views `letgo1` to `letgo3` release the second and third car with their drivers (`SET_ENTITY_AS_NO_LONGER_NEEDED`); the first is kept as control. The player and the camera stay on the street. Every half second the log says who still exists and how far away. Once with a Vitello copy, once with the stock Vitello, runs `th1` and `th2`.
- **Limits, written before the runs:** three at once works if all three cars of the copy have their driver at the wheel and got more than 20 m away, in both runs. For the removal there is no pass or fail: distance and time at the last sight are written down, for copy and stock car.
- **Prediction, written before the runs:** three at once works; the two released cars are gone within a minute, once out of sight and more than 100 m away, copies like stock cars; the first one stays.

`th1` and `th2` don't count: my test asked for both extra cars in the same instant and only one came, and it gave up at `letgo1` because the player wasn't in the car. The second car is now asked for one step later, and the views `letgo` no longer need a seated player. Same limits, runs `th3` and `th4`.

### Results of `th3` and `th4` (`packs.rpf` unchanged)

**Three at once works.** In both runs all three copies had their driver at the wheel and got 92 to 150 m away in 25 s; the stock cars 79 to 135 m.

**After the release** the driver we made no longer exists half a second later, yet the car drives on in traffic at up to 12 m/s: the game has taken it over with a driver of its own kind. This is the same for copy and stock car.

| Last sight after the release | time, s | from the player, m | from the camera, m |
|---|---|---|---|
| copy, `th3` | 36 / 69 | 129 / 396 | 174 / 422 |
| stock car, `th3` | 53 / 18 | 400 / 161 | 531 / 286 |
| copy, `th4` | still there after 83 / 83 | 281 / 277 | 23 / 15 |
| stock car, `th4` | 62 / still there after 83 | 395 / 179 | 463 / 365 |

So there is no fixed time. The game removes a released car once it is out of sight, here never nearer than 129 m to the player and 174 m to the camera. A car next to the camera stays. The first car, which was not released, was always there at the end. Predicted, but for the minute: some last longer.

## Where are the people? (`dv1` to `dv3`)

The user couldn't see anyone in the pictures of the drives. I first took a man seen faintly behind the side window for the driver. **That was wrong:** new views at noon, `ridecab` (from the dashboard) and `rideside` (driver's side window), show the driver's seat empty in `dv1`, on the copy and on the stock car. The man is the player, who rides along on the passenger seat so that the streets stay loaded.

The log has the created driver at the wheel all the time, and the car drives. A person made by script arrives hidden and has to be shown by a call (seen in the notes of villain-wear, GPL-3.0); my test never did that. It does now, and logs `shown=`.

- **Prediction, written before `dv2` and `dv3`:** the first line says `shown=Some(false)`, later ones true, and the driver sits at the wheel in `ridecab`, a twin of the player, since he is made from the player's model.
- **Limits, written before the runs:** passed if he is seen at the wheel, hands near it, in both runs on copy and stock car. The numbers of `ld1` to `ld4` don't depend on it.

**`dv2`:** as predicted. `shown=` is false once, then true, and the driver sits at the wheel with his hands on it in both cars, the player beside him. **`dv3`:** the same on the stock car. In the copy a woman drives, a passer-by whom the test had picked because she stood nearer than the created driver; after some 20 s she opens the door and gets out. So `dv3` doesn't count for the copy. The test now takes only a person with the player's model; repeated as `dv4`, same limits.

**Judged by the user, 24 December 2026,** from the pictures of `dv2`: the pictures are good, and so are the positions of driver and passenger.

**`dv4`:** the created driver at the wheel in both cars for the whole drive, 180 of 182 log lines after the first with driver and `shown=Some(true)`, no passer-by. **Passed** with `dv2` for the copy, and with `dv2`, `dv3` and `dv4` for the stock car.
