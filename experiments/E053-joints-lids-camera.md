# E053: joints a car needs, the prompt's lid angle, the camera's own offset

24 December 2026, build 1.0.2.1, Vitello copies with one change each. Rows 19, 23 and 30 (SKE-001, SKE-006, TYP-003; SEA-002; DOO-003).

| Set, runs | Car | Change | Question |
|---|---|---|---|
| `jn1`: `jn11`, `jn12` | `vitjnct` | none | control |
| | `vitjnfr` | 106 joints can't be found by name: all that no record of the model file uses, without the two seats and `body_storage`, which are known to be needed (E008) | does the game need any of them? |
| | `vitjnal` | 253 of the 329 joints can't be found: everything but shell, wheels, doors, lids, seats, steering wheel, panes, lamps, bumpers, front wings and `body_storage` | what is lost when only these 76 are left? |
| `do1`: `ld11`, `ld12` | `vitdbig`, `vitdlid`, `vitddor` | limits of both lids x1.5, x0.5, unchanged (E015) | does the angle by prompt follow the limit? |
| | stock Vitello | | control |
| `cm1`: `cm11`, `cm12` | `vitcmct` | none: offset 81257757 is 0, 0, -0.03 | control |
| | `vitcm00`, `vitcm10` | offset 0, 0, 0 and 0, 0, 0.10 | how much of the camera's 24 cm over the steering wheel is the offset? |

Known: the prompt opens the engine cover to 30 of 50 degrees and the nose trunk to 50 of 50 (E004). Hiding a joint keeps its mesh, its collision and its children; only the search by name fails (E008).

**Predictions, written before the runs**

- `vitjnfr`: nothing seen but details that hang on names: wipers, brake calipers, sun visors, handles. `vitjnal`: brakes, suspension arms and pedals stand still or are missing; it still drives.
- The cover opens by prompt to 30 degrees with the larger limit as well, and to 25 with the smaller one: the person's animation decides, the limit only stops it.
- The camera rises by 3 cm (`vitcm00`) and 13 cm (`vitcm10`).

**Limits, written before the runs**

| | |
|---|---|
| A group of joints isn't needed | the car spawns, drives a circle within 5 % of the control's, lets the player out and in, opens doors, lids and windows, dents in a crash, and no picture shows a part missing or misplaced, both runs |
| Something of it is needed | a fault in both runs that the control doesn't show; it is named, the single joint is looked for only if a producer could meet it |
| The prompt's angle follows the limit | cover at 40 to 50 degrees with x1.5 and at 12 to 18 with x0.5 |
| It is fixed | cover at 28 to 32 with x1.5, both runs |
| The offset adds up | camera within 1 cm of the prediction, both runs |
| Doesn't count | the control fails, the prompt isn't pressed, or a parked car is hit |

### `jn11`: the control itself is broken

`vitjnct`, a copy with nothing changed, stood without visible wheels from the first picture on; later its tyres lay flat in the wheel arches, and two whip aerials stuck up behind the roof. `vitjnfr` lost three of its four wheels the same way. `vitjnal`, with the most joints hidden, looked right and drove. By the limits above the run doesn't count.

What differs: `vitjnal` was the **first** car of the run. No other run had such a fault, and none had a car with 253 hidden joints before the control. Byte for byte the control equals the controls of other sets except for its name.

Followed up in E057: the first car of a skeleton can break the ones after it. So a car with hidden joints must run alone or last.

## Results: lids and camera

`packs.rpf` unchanged, every control as known.

| Angle by prompt | limit x0.5 | unchanged | x1.5 | stock Vitello |
|---|---|---|---|---|
| engine cover, `ld11` / `ld12` | 14.7 / 14.7 | 29.8 / 29.7 | 44.9 / 44.9 | 29.8 / 29.7 |
| nose trunk | 24.2 / 24.2 | 49.4 / 49.4 | 74.7 / 74.7 | 49.4 / 49.4 |

**The angle follows the limit** (my prediction was wrong): 60 % of it for the cover, all of it for the nose. In `ld11` two of the four cars were thrown away some 14 s into the last view, after the cover had long been open; not looked into.

| Camera height, m | offset -0.03 | 0 | 0.10 |
|---|---|---|---|
| `cm11`, `cm12` | 0.651 | 0.681 | 0.781 |

**The offset adds up**, to the millimetre, as predicted. The joints (`jn11`) are answered in E057.
