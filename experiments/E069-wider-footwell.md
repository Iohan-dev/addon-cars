# E069: a wider footwell for the Furai

- **Question (SEA-003):** can the footwell be shaped so that both people's legs fit, without touching the outer body, the doors or the tyres?
- **Known before:** the layout sets the feet, the seat joint only the hips (E042). The passenger's feet stand 38 and 49 cm right of the middle and 95 to 99 cm ahead, the footwell's walls at 38 cm. The passenger's legs cross 9 panels, the driver's 11.
- **Change, in a copy of the Blender file:** 452 corners of the cockpit's plain panels.
  - Walls from 38 to 55 cm beside the middle at the seats' end, from 40 to 50 cm at the front end; roof from 20 to 27 cm, just under the dashboard.
  - The dashboard's lower corner in front of the passenger's right knee goes outwards; over the left knee its top rises by 1.6 cm.
  - The passenger's seat joint goes 12 cm back. The Furai's was 14 cm further ahead of its backrest than the driver's.
  - Materials, other parts, doors and outer body stay.
- **Prediction from the measured legs:** the passenger's knees come 11 cm back; both feet, knees and calves lie inside, except for the skin of the passenger's right knee at the corner of the dashboard and the driver's left thigh at the edge of the shelf, 1 to 3 cm each.
- **Cars:** the copy (`startup-furai-footwell`) beside the stock Vitello; the pictures of the played Furai are the "before".
- **Limits, written before the first run, both runs:**

| Passed | Failed |
|---|---|
| feet, knees and calves of both people inside, seen through each open door, from inside and through the windscreen | a foot, knee or calf comes out of a panel |
| hands on the wheel, getting in and out, doors and trunk as before | any of them worse than before |
| no hole seen from outside, from below or through an open door | the ground or the sky shows |
| tyres clear at full lock; no new `FAIL` in `checkcar.py` | a tyre crosses a wall |

## Results

**Three shapes were tried** (the limit). Files carry `packs.rpf` unchanged, every run ended with exit code 0.

| Shape | Runs | What was changed | Seen |
|---|---|---|---|
| 1, 2 | `fw3` to `fw8` | single corners of the plain panels moved by rules | legs free (in the numbers the passenger's calves and thighs cross 2 panels instead of 9, both of the seat; the driver's 12 instead of 16), but a torn, dark corner in the dashboard in front of the passenger; visible when the seat is empty |
| before | `fw9` | the car as played | the passenger's right knee goes through the dashboard |
| 3 | `fw10`, `fw11` | see below | dashboard whole, trim whole, knee free |

**The first views were useless.** `footleft` and `footright` look through the doors from outside; whoever sits beside a door pulls it shut, and over an open one the Furai's high sill hides the legs. New views `footdriver` and `footpassenger` put the camera into the empty seat.

**Why shapes 1 and 2 tore.** The dashboard there is one large curved panel with corners up to 8 cm apart. Moving the few corners in the way folds the panels between them. Tuning the rules moved the fold, it didn't remove it.

**Shape 3.** The panels near the leg are first divided until no edge is longer than 2.2 cm (chassis 52,110 to 69,452 faces, passenger's door 13,291 to 18,376). Then every corner gets a way ahead or outwards from its distance to the measured leg, and each way is replaced by the mean of the ways around it (Gaussian, 2.2 cm). A smooth move of a fine mesh can't fold. Largest move 30 cm ahead (the dashboard's edge in front of the right knee) and 6 cm outwards. The shading normals turn with their panels. The Vitello's lever arm beside the leg stays straight.

| Distance of the nearest panel from the bone | thigh | calf | (skin about) |
|---|---|---|---|
| passenger, right leg, car as played | 0.1 cm | 0.1 cm | 7 / 5.5 cm |
| passenger, right leg, shape 3 | 5.3 cm | 4.2 cm | 7 / 5.5 cm |
| passenger, left calf | | 2.4 cm, pedal frame, as in the original | 5.5 cm |

So by the numbers the skin still touches the dashboard's lower edge and the pedal frame by 1 to 3 cm; in the pictures nothing comes out of a panel.

## Verdict

| Limit | Shape 3 (`fw10` to `fw13`) |
|---|---|
| feet, knees, calves of both people inside | **passed** in every view from inside and through the windscreen; by the numbers the skin still grazes two edges (table above) |
| hands, getting in and out, doors, trunk | **passed**, as before (`fw12`, `fw13`: `out`, `in`, `in2`, `in3`) |
| no hole from outside, from below, through a door | none seen from outside, through the driver's door and from both seats. From below only drawn from the two files: the picture is the same to the pixel |
| tyres at full lock, `checkcar.py` | nothing new: 0 failed, the same 7 warnings. The panels moved lie behind the wheel, the outer body and wheel arches are untouched. The pictures of `circle` show no clipping from outside |

The set also holds the lamps of E068 S8, because the build makes them now; that doesn't touch the footwell. The user decides whether the copy replaces their file.
