# E052: moved lamp joints, lamp sizes, left rear wheel, mesh boxes, second list of shapes

24 December 2026, build 1.0.2.1. Rows 21, 22, 25 and 31 (LAM-001, LAM-004, COL-002, WHE-004, MES-001). Vitello copies, one change each, in all three model files (`edits.py`).

| Set | Car | Change | Prediction, written before the runs |
|---|---|---|---|
| `lm1`, 22:00 | `vitlmct` | none | control |
| | `vitlmmv` | joints of both headlamps and both tail lamps 1 m higher, lens mesh and glare points stay | light on the ground comes from higher up and reaches further ahead; red light behind the car wider and weaker; lens unchanged |
| | `vitlmsz` | all sizes in the list of lamp joints x20 | no visible change |
| `mx1`, day | `vitmxct` | none | control |
| | `vitnolr` | joint `wheel_lr` not found by name | no tyre and rim at the left rear, the rim at the right rear looks normal |
| | `vitbxfa` | every turned box of the meshes put 100 m away | mesh is missing where the boxes decide what is drawn; the car looks whole if they don't |
| | `vitnosh` | second list of shapes (by joint) empty | drives and crashes like the control |

Runs `lm11`, `lm12` (front, rear, beam, brake) and `mx11`, `mx12` (left, right, first, circle, crash, after).

**Limits, written before the runs:** a change counts only when it shows in both runs and the control doesn't have it. Crash of `vitnosh`: like the control if engine and body health after the crash lie within the spread of E032 (single crashes differ a lot, so a difference is only a hint). A car that hangs the game is taken out and noted.

## Lamps (`lm11`, `lm12`)

Both runs show the same, no exception, archives unchanged.

- **`vitlmmv`, joints 1 m higher:** the light on the ground before the car is weaker and lies farther ahead, and the red light behind the car is gone from the picture. The lit bars of the headlamp stay dark, though their surface didn't move: they are lit by the lamp's light, which now shines from a metre above. Glare and tail lenses unchanged. **So the light comes from the joint.** Prediction right for the ground, wrong for the lens of the headlamp.
- **`vitlmsz`, sizes x20:** tail lenses clearly darker, glare of the headlamps small, light on the ground unchanged. **Prediction (no change) wrong.**

**What the size is, found afterwards from the files:** the area of the glowing surface on that joint in square metres, all levels of the file added up. `tools/lampsizes.py all`: 288 of 320 lamps of seven cars within 5 %. A light spread over a larger area makes a darker lens, which is what the run shows.

**Consequence for ports:** they keep the donor's list. On the Furai the headlamp lens has 0.0159 m2 and the list says 0.0047, so its lens is drawn about three times too bright; `taillight_l` has 0.0132 and the list says 0.0173, so it is drawn somewhat too dark. `lampsizes.py --fix` writes the right numbers into a copy. Not yet tried in the game.

## Wheel, boxes, second list (`mx11`, `mx12`)

Both runs show the same, no exception, archives unchanged.

- **`vitnolr`:** no tyre and rim at the left rear, the car hangs there, and **the rim of the right rear wheel is turned inside out**, as with `wheel_lf` at the front. My prediction of a normal right rim was wrong. The front wheels are untouched: each axle has its own left wheel as reference.
- **`vitbxfa`:** no mesh is missing in any view, outside, inside, while driving in a circle. These boxes don't decide what the main picture shows. Reflections and shadows of far cars weren't looked at.
- **`vitnosh`:** looks and drives like the control. **Not answered for the crash:** no car hit anything hard (health 1.0 and body at least 0.99 on all four), so this part doesn't count. Repeated as `nc1`, `nc2` with views that do hit: shots at the car, getting out and in, wall crash (`tryshot`, `out`, `in`, `wear1`, `after`), control and `vitnosh` only. **Limits, written before these runs:** the list matters for one of them if bullet marks, doors, or damage are missing or clearly different in both runs; health after the crash counts only beyond the spread of E045 (0.2).

### Does the right area give the right brightness?

- **Cars:** two bodies made from nothing (E029), a saloon on the Asterope's list and one on the Vitello's, each as built and with its sizes set to its own lens areas (`lampsizes.py --fix-set`). At night, views front, rear and brake. Runs `tbaste1`, `lsaste1`, `tbvite1`, `lsvite1`, and the same again with 2.
- **Predictions, written before the runs:** the saloon's tail lens gets brighter (0.068 to 0.025), the Vitello-based one's headlamp lens darker (0.0047 to 0.0154).
- **Limits, written before the runs:** passed if the mean brightness of the lens in the picture changes in the predicted direction by at least a quarter in both runs, on both cars. Not passed if it changes by less than a tenth. Then `newcar.sh` does the correction for every new car.

### Lens sizes on new bodies: result

Mean brightness (linear) in a box round the lens, own areas against the donor's sizes, `packs.rpf` unchanged:

| | first run | second run |
|---|---|---|
| Vitello-based, both headlamps (predicted darker) | x0.62 | x0.74 |
| saloon, both brake lamps (predicted brighter) | x1.36 | x1.34 |
| saloon, tail light seen at a slant | x1.12 | x1.10 |

**Passed** for headlamps and brake lamps, by the limit of a quarter, the second headlamp run only just. The plain tail light gains only a tenth in the slanting view; there most of the picture's light comes from the glow points, which don't depend on the size. Lamps whose size hardly changed stay within 8 %. `newcar.sh` now sets the sizes.

### Second list of shapes: result of `nc1` and `nc2`

**No difference shown.** Shots: the same panes gone, health 0.989 on all four, body 0.978 to 0.982. Getting out and in alike. Wall crash: `vitnosh` lost 1.00 and 0.92 of its engine, the control 0.46 and 0.80; over the limit of 0.2 only in the first run. `vitnosh` was the second car both times, and second cars lose more anyway (E045).

### The Furai's own lamp sizes

- **Car:** the Furai as installed (`fo1`, `fo2`) and a copy of its set with the sizes of its own lenses (`fn1`, `fn2`): headlamps 0.0047 to 0.0159, left tail lamp 0.0173 to 0.0132, in `_hi` and `_mid`; 11 bytes of the first file differ. `furai.blend` isn't touched. At 22:00, views front, beam, rear, brake.
- **Prediction, written before the runs:** headlamp lenses darker, tail lens a little brighter, light on the ground unchanged.
- **Limits, written before the runs:** installed if the headlamp lens is darker by at least a quarter in both pairs and nothing else in the pictures is worse. Not installed if the lens gets too dark to be seen as lit, or if the change is under a tenth. The glow points don't depend on the size (above), so the look of a string of lights (checklist 36) may well stay.
- **Found on the way:** only 3 of the Furai's 23 lamps have a glowing surface; on the Vitello it is 22. The other lamps are glow points alone. A likelier cause of checklist 36 than the size.

**Result** (`fo1`, `fo2` against `fn1`, `fn2`, `packs.rpf` unchanged). Mean brightness (linear) of the near headlamp's whole lens, without the light strip beside it: 0.777 to 0.656 (x0.84) and 0.830 to 0.675 (x0.81). Pure white parts shrink from 25 and 35 % of the lens to 12 %, so more of its inside shows. Full beam, tail lamps, brake lamps and light on the ground stay within 2 %. The boxes and the outline were set after seeing `fo1`.

- **Predicted direction right, limit not met:** 16 and 19 % instead of a quarter. My "three times too bright" was the ratio of the sizes, not of the picture: the lens was already near white, and the exposure hides most of it. Installed all the same, because the user had approved the correction, the numbers are now those of its own lenses, and nothing got worse.
- **The tail lens didn't change visibly:** the red bars in the picture are the glow points alone. So the size doesn't cure checklist 36.
