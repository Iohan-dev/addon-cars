# E026: do rims of our own turn when the look keeps the game's tyres?

- **Question (study 4):** our first try left out the game's rims and tyres and hung own rims on the wheel joints; they stood still or stuttered (WHE-003). PROJECT-OASIS leaves out only the rims.
- **Method, first part (stock car, one change):** in three Vitello copies both door mirrors hang on the front wheel joints (`edits.py rebind mirror_l wheel_lf -- rebind mirror_r wheel_rf`). A mirror stays where it is until its new joint moves, so it circles the wheel if the game draws the joint's turning. The look differs:
  - `vitrimk` keeps rims and tyres
  - `vitrimo` has no part in slot `rims` (`--omit=group:5fbd8e4d`)
  - `vitrimn` has neither rims nor tyres (also `part:8f161808`), like our old build
- **Second part, only if the first shows a difference:** the Furai with its own rims in a separate copy of the project; `furai.blend` is not touched.
- **Control:** `vitrimk`; and the turning of the joints in the log, which was even in our old build while the drawn rims stood still.
- **Runs:** `ri11`, then `ri21 ri22` (views right, roll, crawl); `ri11` had views right, wheelfr, crawl, sprint.
- **Predictions, written before the runs:** on `vitrimk` and `vitrimo` both mirrors circle with the wheels; on `vitrimn` they stand still or jump. If all three circle, the cause of the standing rims is in the rim meshes of that build and not in the look.
- **Limits:** 301 vertices of the right mirror's housing are in a surface that can't name a joint above 255 and stay on the car.

## Results

`ri11`, 23 December: **no answer to the question.** The pictures show the car's right side, where the 301 vertices named under Limits keep the mirror in place; the left mirror, which was moved completely, is out of sight. Second try `ri2` / `ri21`: the *right* mirror hangs on the *left* front wheel joint (number 195, both wheels turn about the same line) with the same three looks (`vitrjmk`, `vitrjmo`, `vitrjmn`), and view `roll` keeps every picture, a quarter turn apart. Same predictions.

**Seen in `ri11`:** without a rim the tyre changes its shape. On `vitrimk` the tyre's inner edge lies on the rim; on `vitrimo` the same tyre part closes in to a small hole around the hub, with the same outer size. So the tyre takes its inner radius from the rim part in the look. A car with rims of its own and the game's tyres therefore needs something that names the rim size, or the tyre covers the rim.

`ri21`, 23 December: void, but it taught something. The mirror is not at the wheel; it is gone, on all three cars, also standing. Cause found in the file: every mesh section carries a list of the joints it may use, 144 bytes with one bit per joint. The edit gave the vertices joint 195 and left the list as it was. **A vertex on a joint missing from the list is not drawn.** The edit now sets the bit; third try `ri3` / `ri31` with cars `vitrkmk`, `vitrkmo`, `vitrkmn`.

`ri31`, 23 December, joint list corrected: the mirror is drawn again, so the list was the cause of its absence.

| Car | Rims | Tyres | Mirror on `wheel_lf` while rolling | Prediction |
|---|---|---|---|---|
| `vitrkmk` | kept | kept | circles the wheel: above, on the ground, before the bonnet | right |
| `vitrkmo` | left out | kept | **stays at its place in all six pictures and in the slow drive** | **wrong** |
| `vitrkmn` | left out | left out | circles the wheel, also in the slow drive | **wrong** |

So mesh on the wheel joint does turn without the game's wheels, but not when the game's tyre is there without a rim. Our old build had neither rims nor tyres, the form that works here. Why its right rims stood still is left to the right joint: `ri4` hangs the mirror on `wheel_rf` (number 262) in the same three looks. Runs `ri32` (repeat), `ri41`, `ri42`. **Prediction, written before the runs:** the same table for `wheel_rf`.


`ri32`, 23 December, same files again: **the table does not repeat.** The mirror now circles on all three cars, also on `vitrkmo` (tyres, no rims), where it stood still through all of `ri31`. So the look is not the cause. The same file can be drawn with a turning or with a standing wheel joint, and the state then lasts for the whole life of that car: in `ri31` it stood still in the roll and in the drive that followed. The conclusion drawn from `ri31` above is withdrawn.

This fits the old report better ("only the rims on the left side are moving", seen on one car and one day): a fault that comes and goes between spawns. One difference in the logs: in `ri31` the car still bounced after being put down (0.58, -0.66, -0.50 m over 0.7 s), in `ri32` it stood at -0.52 at once. That may be chance.

**Next, a count:** `ri41 ri42 ri43` (right wheel) and `ri33 ri34` (left wheel), three cars each. **Prediction, written before these runs:** the standing state appears again in some of the 15 spawns, on any look, also with the game's rims and tyres.

`ri41`, `ri42`, 23 December: on the right wheel joint the mirror turns on all six cars, with every look. Count so far: 1 standing spawn in 12 (`ri31` third car).

`ri33`, `ri34`, `ri43`, 23 December: the mirror circles on every car that can be judged (seven; on the first car of `ri33` and the second of `ri43` it is out of sight in the pictures). **The prediction is wrong: the standing state did not come back.** Count: 1 standing spawn in 19. It stays unexplained; three attempts to find its cause are used up. The width of joint numbers (MES-003) is not it: these stock copies keep that rule.
