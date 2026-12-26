# E042: what places the passenger's feet?

- **Question (SEA-003):** seats and skeleton are known not to do it. Is it the floor, the seat joint or the animation set that the layout names?
- **Known before:** in the Furai the passenger's hips sit 42 cm further ahead and 24 cm further in than in the Vitello, and the feet are at the same place to the centimetre, 0.99 / -0.38 / -0.09 (ahead, left, up from the car's origin). With two other layouts on the Furai they moved by 4 to 9 cm.
- **Read in the files:** each seat of a layout names an animation record, and that names a set (`ArcheType`) and a resting pose for far away (`LowLODIdleAnim`). The passenger set of the Vitello is `bdda113f`, of Emerus, Thrax and Itali RSX `3cee7c1d`, of the Mule `78530559`. No other layout record uses the Vitello's.
- **Method:** the player is put on the passenger seat (view `swap`, flag 51 so that they stay there); the bones are read in the car's own axes.
- **Cars:**

| Run | Car | Change |
|---|---|---|
| `fa1`, `fa2` | `vitfctl` | none (control) |
| | `vitfeme` | `type.layout` of the Emerus |
| | `vitfmul` | `type.layout` of the Mule |
| | stock Mule | |
| `fb1`, `fb2` | `vitfct2` | none (control) |
| | `vitfsea` | joints `seat_pside_f` and `seat_base_rf` 10 cm ahead, mesh stays |
| | stock Emerus, stock Vitello | |
| `fc1`, `fc2` | two box cars (E029) | same body, floor of one 10 cm higher |

- **Limits, written before the runs:** "follows" = at least 7 of 10 cm (for the layouts: at least 5 cm from the control), both runs. "Doesn't follow" = at most 2 cm, both runs. In between "partly". Doesn't count if the control differs by more than 2 cm between two runs or the player doesn't sit on the passenger seat.
- **Prediction, written before the runs:** the pose comes from the animation set and is stored in the car's own axes. So `vitfsea` moves the hips and not the feet; the floor changes nothing; `vitfeme` and `vitfmul` have their feet where the **stock Emerus** and the **stock Mule** have them, within 3 cm, though the body is a Vitello's. If the layout cars stay at the Vitello's place, the set is not the cause.

## Results

**First runs, `fa1` and `fb1`, 24 December** (ahead, left, up from the car's origin in m; left foot):

| Car | Layout | Left foot | Seat joint |
|---|---|---|---|
| `vitfctl`, `vitfct2`, stock Vitello | Vitello | 0.990 / -0.377 / -0.089 | 0.158 / -0.415 |
| `vitfsea` | Vitello | 0.990 / -0.377 / -0.089, hips 10 cm further ahead | 0.258 / -0.415 |
| `vitfeme` | Emerus | 0.910 / -0.349 / -0.061 | 0.157 / -0.415 |
| `vitfmul` | Mule | 0.692 / -0.318 / -0.068 | 0.157 / -0.415 |
| stock Emerus | Emerus | 0.691 / -0.300 / -0.011 | -0.016 / -0.395 |
| stock Mule | Mule | 2.849 / -0.414 / 0.067 | 2.300 / -0.559 |

- The seat joint moves the hips and not the feet, as predicted: 0 of 10 cm.
- The layout moves the feet: 8.5 cm (Emerus) and 30 cm (Mule).
- **One part of the prediction was wrong:** the feet of the layout copies are not where the stock Emerus and the stock Mule have them (22 cm and 2.16 m off). So the pose isn't simply stored in the car's own axes; something of the car itself comes in too.

**`fd1`, more cars with the Emerus layout**, to find that something: Thrax 0.895 / -0.246 / -0.051, Itali RSX 0.998 / -0.179 / -0.098. None of the 208 joints that the four cars share lies at the same distance from the feet in all of them; the best (backrest, seat joint) miss by 13 cm.

**Next, `fe3`, written before the run:** `vitfall`, a Vitello copy with the layout and eight more type fields of the Emerus, all those that differ from car to car and have no known meaning. If its feet go to the Emerus's place (at least 7 of the 22 cm), the cause is in the type record; if they stay with `vitfeme` (within 2 cm), it is in the model.

**`fa2`, `fb2`, repeat:** every foot at the same place to the millimetre. So by the limits: the **layout follows** (8.5 and 30 cm, two of two runs), the **seat joint doesn't** (0 of 10 cm, two of two).

**A gap in the plan, seen before `fc1` was read:** the two box cars differ only in the drawn floor (18 words of mesh, boxes and names); their collision floor is the donor's in both. So `fc1` to `fc4` test the drawn floor alone.

**Next, `fg1` and `fg2`, written before the runs:** `vitflft`, a Vitello copy whose collision floor in the passenger's footwell is 10 cm higher (`edits.py lift`), the drawn floor stays; beside it the control `vitfct4`. In the stock cars the ankles stand 13 to 17 cm over the first collision surface below them, which fits a game that puts the feet on that floor. Same limits: follows = at least 7 of 10 cm up in both runs, doesn't = at most 2 cm.

**`fc1` to `fc4`, the drawn floor:** the feet of both box cars and of the stock Vitello are at the same place to the millimetre, in all four runs, although the floor of one is 10 cm higher. So the **drawn floor doesn't** (0 of 10 cm, two of two runs).

**`fg1`, `fg2`, the collision floor:** 0 of 10 cm in both runs. It **doesn't** place the feet either. That the ankles of stock cars stand 13 to 17 cm over it is how those cars were built, not a cause.

**`fe3`, the type record:** `vitfall`, with nine fields of the Emerus, has its feet exactly where `vitfeme` has them, with only the layout. So the rest of the difference between two cars with the same layout comes from the model file, not from the type record. One run; `vitfeme` in the same run repeated `fa1` and `fa2` to the millimetre.

**By the limits the row is passed:** one cause follows (the layout) and every other one tested has a verdict (seat joint, drawn floor, collision floor: 0 of 10 cm; type record: 0). What in the model file shifts the pose by up to 12 cm between cars of one layout is **unknown**; three attempts are used up.

**Next, `fh1`, a table for producers, no pass or fail:** the feet with four more stock layouts on the same Vitello body, each spawned twice: Deviant, Asterope, Dominator, Blade.

**`fh1`, 24 December:** both spawns of each car agree to 1 mm. All seven layouts on the Vitello's body, passenger seat joint at 0.158 / -0.415:

| Layout of | Left foot, ahead / left / up in m | Right foot |
|---|---|---|
| Vitello | 0.990 / -0.377 / -0.089 | |
| Deviant | 0.922 / -0.340 / -0.081 | 0.932 / -0.424 / -0.082 |
| Emerus | 0.910 / -0.349 / -0.061 | |
| Dominator | 0.821 / -0.339 / -0.077 | 0.836 / -0.541 / -0.076 |
| Asterope | 0.818 / -0.339 / -0.078 | 0.832 / -0.541 / -0.076 |
| Mule | 0.692 / -0.318 / -0.068 | |
| Blade | 0.680 / -0.265 / -0.439 | 0.635 / -0.505 / -0.434 |

The Blade's layout puts the feet 35 cm deeper, through the floor of this body.

**For the Furai:** its passenger sits 42 cm further ahead than the Vitello's, while its feet stay at 0.99. None of the layouts tried puts them further ahead, so another layout doesn't help. What is left is a wider footwell in Blender, the seat further back, or one seat only.
