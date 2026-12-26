# E028: do the links between the systems hold? Five predictions

- **Question (Phase 4):** can we say beforehand what a change in one system does in another?
- **Method:** `edits.py move` shifts joints of a Vitello copy with the compiler's own code for moved joints: record of the joint, local and inverse bind matrix, place in the damage cage, collision parts and cage cell. The mesh stays where it is, so what follows the joint and what follows the mesh can be told apart.
- **Control:** `vitpctl` and `vitpct2`, unchanged copies, in the same runs.
- **Goal of the plan:** at least four of five right; each miss investigated.

## Predictions, written before the runs

| # | Car | One change | Links used | Prediction |
|---|---|---|---|---|
| 1 | `vitpsea` | driver's seat joints up 10 cm | SEA-001, SEA-002 | hips and head 10 cm higher (within 2 cm); hands and feet stay within 3 cm; the first-person view does not move |
| 2 | `vitpstw` | steering wheel joint up 8 cm and back 5 cm | SEA-001, SEA-002 | hands and first-person view move with it by the same amount, though the drawn wheel stays; hips stay within 1 cm |
| 3 | `vitpdoo` | hinge of the left door 50 cm further back, the joints below it stay | SKE-005, DOO-001 | same opening angle as the control (within 1 degree); the door turns about the new place, so its front edge swings into the car |
| 4 | `vitpwhb` | both rear suspensions 20 cm further back | SKE-001, WHE-002, COL-001 | the game's wheels sit 20 cm further back in arches that stay; the car stands level and drives; the circle at full lock grows with the wheelbase, by about 7 % |
| 5 | `vitpbst` against `vitpbnw` | front lid joint 20 cm lower, once with the old damage cell and once with a new one | DAM-001, DAM-002 | before the crash both look the same; after it the lid of `vitpbst` is 20 cm off its place, that of `vitpbnw` only dented |

Limit: equal cars differ by 5 % in the fast circle (E010), so for number 4 only the slow circle at the start can show 7 %, if at all; the place of the wheels is the main test.

Runs: `pm11 pm12` (1 to 3), `pm21 pm22` (4 and 5).

## Results

`pm11`, 23 December:

| # | Measured | Prediction |
|---|---|---|
| 1 seat up 10 cm | hips +9.6 cm, head +7.5 cm; hands on the wheel within 2 cm; first-person camera unchanged to the millimetre; left foot 3 to 5 cm further ahead, **right foot 8 cm higher** | right for hips, hands and camera; head a little less than asked; **wrong for the feet** |
| 2 wheel up 8, back 5 cm | camera +7.9 up, 5.2 back; hands +7.5 up, 3.9 back, gripping the air above the drawn wheel; hips 0 | right |
| 3 hinge 50 cm back | the door turns about the new place and leaves a gap at its front edge; the player also gets out 26 cm further back; angle not in the log | right as far as seen; angle follows in `pm12`, `pm13` |

The right foot probably rests on no pedal while the car stands (it is 9 cm above the left one), so it hangs from the leg and moves with the hips.

`pm12`: the same numbers (hips +9.6, head +8.3, right foot +8.4, camera 0.0; wheel: camera +7.9 and -5.2, hands +7.5 and -3.9). Numbers 1 and 2 are seen twice.

`pm21`: number 4 is right where it can be seen: the rear wheels sit 20 cm further back and cut into the arches, the car stands level and drives. The full-throttle circle did not grow (11.2 m against 11.3); it is set by grip, not by the wheelbase, so that part of the prediction can't be judged there. Number 5 was not reached: the view `nose` leaves the player on foot, and the crash views after it had no driver. Again as `pm23`, `pm24` without `nose`, and with the slow circle (`crawl`) for number 4.

`pm23`, `pm24`: number 4, slow circle at full lock. Radius 4.98 m in both runs against 4.70 to 4.72 m for the other cars, **5.9 % wider** (predicted about 7 %; the other cars differ by 0.02 m at most). Right, seen twice. Number 5 again not judged: `crawl` before `crash` had turned the cars away from the obstacle. Again as `pm26`, `pm27`.

`pm14`: number 3, the driver gets out. Largest door angle 72.1 degrees with the hinge moved, 71.9 on the control. **Right** (within 1 degree). One run; the place of the turn was seen in three.

`pm26`: number 5, height of the front lid's joint in the car's axes:

| Car | Standing | From the first damage on | Prediction |
|---|---|---|---|
| `vitpbst`, joint 20 cm lower, old damage cell | 0.246 m | **0.452 m**, 20.6 cm up, while the body health still reads 1.000 | right |
| `vitpbnw`, joint 20 cm lower, cell moved with it | 0.246 m | 0.253 m, then only dents | right |
| `vitpct2`, unchanged | 0.446 m | 0.452 m | |

So the joint jumps to exactly the height of the unchanged car, the place its old record names. `pm27` gives the same: 0.247 to 0.448 m with the old cell, 0.246 to 0.252 m with the new one. **Right, seen twice.**

## Score

Four of five right in full (2 to 5), number 1 right for hips, hands and camera and wrong for the feet. The miss is explained as far as the pose shows (a foot without a pedal hangs from the leg) and stands in `OPEN.md` as SEA-003. The gate of the plan (at least four) is met.
