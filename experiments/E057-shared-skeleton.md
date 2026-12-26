# E057: a changed car breaks others that spawn after it

24 December 2026, build 1.0.2.1. Found by accident in E053 (`jn11`); affects SKE-001, SKE-006, SKE-008.

## Seen

`jn11`: the first car was a Vitello copy with 253 of 329 joints hidden from the search by name. It looked right. The two cars after it, one of them an unchanged copy, had no visible wheels; later their tyres lay flat in the wheel arches, and two whip aerials stuck up behind the roof.

`jo1`, the same with a stock Vitello as the last car: **the stock car is broken in the same way.** The first car still looked right.

## Cause, as a guess

The skeleton's head holds three numbers at +0x60, +0x64 and +0x68. They differ between the seven stock cars and are the same in the three detail files of one car. Our copies keep the donor's numbers, also when joints were renamed or moved. The game probably works something out once per number (which joint is which) and gives it to every car with that number.

## Tests, limits written before the runs

*Broken:* a wheel is missing or lies flat in the pictures (views left, circle, right).

| Runs | Order of the cars | Expected |
|---|---|---|
| `jo1`, `jo4` | 253 hidden, unchanged copy, stock Vitello | second and third broken (`jo1`: seen before this was written) |
| `jo2` | 106 hidden, unchanged copy, stock Vitello | second and third broken in part |
| `jo3`, `jo5` | unchanged copy, 253 hidden, 106 hidden | the unchanged copy is fine |
| `sg1`, `sg2` | 253 hidden **with three numbers of its own**, unchanged copy, stock Vitello | all fine |
| `fv1`, `fv2` | the user's Furai (its set as it is), stock Vitello | open: the Furai keeps all names, but 45 joints are moved, doors by up to 0.93 m |

| | |
|---|---|
| The order decides | unchanged copy broken in `jo1` and `jo4`, fine in `jo3` and `jo5` |
| The three numbers are the key | second and third car fine in `sg1` and `sg2`, and `vitjnsg` drives |
| They aren't | second or third car broken in `sg1` and `sg2` |
| The Furai disturbs a stock Vitello | a part of the stock car in another place than in runs without the Furai, both runs |

## Results

| Runs | Seen |
|---|---|
| `jo1`, `jo4b` | 253 hidden: right. Unchanged copy and stock Vitello: no upright wheel, two aerials behind the roof |
| `jo2` | 106 hidden: itself without rear wheels, and so are the copy and the stock car after it |
| `jo3`, `jo5` | unchanged copy first: all three cars right |
| `sg1`, `sg2` | own numbers: all three cars right, the stock car too |
| `fv1`, `fv2` | stock Vitello after the Furai: wheels, doors, lid and cockpit as always |

**The order decides, the three numbers are the key, and the Furai does no harm.** Which of the three counts was not tested; a producer changes all three. `jo4` crashed inside PengVIn itself (a null pointer in its own program, before any car appeared) and was repeated as `jo4b`; single event. `packs.rpf` unchanged in all runs.

`jo2` also shows that something among the 106 joints is needed for the wheels, although no record of the model file names them. See the clean repeat below.

## Older results this puts in doubt

In E008 every car carried the donor's three numbers, and only the first car of a run was sure to show its own effect. An effect that was seen stays valid. "No difference" for a car that was not the first doesn't: both door handles, steering wheel, exhausts, `cargo_volume`, `chassis_lowlod`.

**Clean repeat, written before the runs**, every changed car with its own three numbers:

| Runs | Cars | Views |
|---|---|---|
| `ju1`, `ju2` | `vitjnau` 253 hidden, `vitjncu` unchanged, `vitjnfu` 106 hidden | left, first, trywindown, circle, out, in, in2, in3, doors, crash, after |
| `jv1`, `jv2` | `vitkhdl` handles, `vitkste` steering wheel, `vitkexh` exhausts, `vitkcgo` `cargo_volume` and `chassis_lowlod` | right, first, doors, gasturn, out, in, in2, in3, nose, hood, circle |

Limits: those of E053 for a group of joints. `ju1` and `ju2` replace `jn11` and `jn12`. *Prediction:* the 253 do damage the car once it can't borrow the control's table, wheels first; the four small groups stay without effect except the steering wheel, which no longer turns.

### `ju1`, and which of the 106 joints counts

`vitjnau` (253 hidden) looked like the control in every view. `vitjnfu` (106 hidden) had its rear wheels lying flat and its front hubs 9 to 10 cm nearer to the windscreen. So half of the suspension's joints is worse than none of them.

**Written before the runs** `jw1`, `jw2`: the 106 in four groups, one car each, own numbers: `vitlcam` the four `camber_*`; `vitldrv` `wheel_turn_lr/rr`, `wheel_rf/rr_drive`; `vitlarm` arms, struts and shock absorbers; `vitlrst` the rest (latches, wipers, visors, engine and so on). A group is the cause if a wheel lies flat in both runs. *Prediction:* `vitldrv`, because it hides those joints on one side of the car only.

**Written before the runs** `jx1`, `jx2` (views out, nose): `vitkcgo` offered nothing to take from the trunk in `jv1` and `jv2`, where the other three cars offered a pistol each time. `cargo_volume` and `chassis_lowlod` are now hidden one per car, own numbers, with `body_storage` hidden and an unchanged copy as controls. A joint is needed if its car offers nothing in both runs while the unchanged copy does. Doesn't count if the unchanged copy offers nothing.

### Results of the clean repeats (`packs.rpf` unchanged in all)

| Hidden, with own numbers | Runs | Seen |
|---|---|---|
| 253 joints (all but 76) | `ju1`, `ju2` | like the control: wheels, cockpit, circle (radius within 3 %), getting out and in, doors, lids, windows |
| 106 joints that no record of the model file names | `ju1`, `ju2` | rear wheels lie flat, front wheels lean |
| of these: arms, struts, shock absorbers (48 joints: `link_*`, `pushrod_*`, `strut_*`, `shock_*`, `steer_male_target_*`) | `jw1`, `jw2` | **the cause**: same leaning wheels |
| of these: `camber_*`; rear `wheel_turn_*` and right `wheel_*_drive`; the other 49 | `jw1`, `jw2` | nothing (my prediction, the second group, was wrong) |
| steering wheel | `jv1`, `jv2` | **the first-person camera drops 69 cm** into the seat, 17 cm to the front: a black picture. E008 had missed it |
| both door handles; the exhausts | `jv1`, `jv2` | nothing |
| `body_storage` | `jx1`, `jx2` | empty trunk, as in E008 |
| `chassis_lowlod` | `jx1`, `jx2` | **empty trunk**. E008 had missed it |
| `cargo_volume` | `jx1`, `jx2` | a gun and cash in the trunk, as in the unchanged copy |

Most of the arm joints are targets the arms point at. If the arm is found and its target is not, it points at a wrong place and takes the wheel along. If both are missing, nothing moves and the wheel stands right. **Half a group is worse than none.**

The crash view hit nothing in `ju1` and `ju2` for two of the three cars, so denting without these joints is not tested.

E008 stands otherwise: effects it saw were seen with the joint hidden, and its three wrong "no difference" entries came from cars that were not first in their run.
