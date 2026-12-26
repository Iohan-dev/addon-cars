# E021: which damage record of the model file does what?

- **Question (studies 9 and 11):** the base file holds a damage cage, soft bodies, tearing data for bumpers and wings, a block "damage of a car" and a block of breakable windows. What is lost without each?
- **Method:** Vitello copies in which one pointer or one count in the file is set to zero (`lab/edits.sh dm1`), so that the record is not there for the game. All else is unchanged.
- **Control:** the other three cars of the same run, and `vitctrl` in E019 (same `try` views).
- **Runs:** `dm11 dm12`, views right, crash, after, tryshot, trydoors.
- **Predictions, written before the runs:**

| Car | Taken away | Prediction |
|---|---|---|
| `vitrtea` | tearing (4 entries) | the car dents as before; bumpers and wings never come off |
| `vitrbrk` | breakable windows | bullets leave no crack or hole; windows stay whole in the crash |
| `vitrdmg` | "damage of a car" | no dents at all, or a crash of the game while loading |
| `vitrsof` | soft bodies (7) | dents get smaller at bumpers, wings and mirrors |

## Results

First run `dm11`:

| Car | Seen | Prediction |
|---|---|---|
| `vitrdmg` | dents, loses bumper and glass as usual | **wrong**: this record is not needed for dents |
| `vitrbrk` | windscreen whole after the crash, dents smaller | fits, but the hit was different too: open |
| `vitrsof` | the game crashes at the spawn request, 0xc0000005 at +0x47e4478 | **wrong**: soft bodies can't be left out this way |
| `vitrtea` | in `dm12`: front bumper gone, 13 parts off after opening everything, like the copies with tearing data (12 and 14) | **wrong**: parts come off without it |

`dm12` repeats `vitrbrk` (all windows whole at body health 0.83) and `vitrdmg` (dents, bumper and glass lost).

The later runs try `vitrtea` before `vitrsof`. `tryshot` leaves no mark on any car (E019), so bullets are not tested here.

Window states, read from the logs on 23 December: `dm11` `vitrbrk` all whole (body health 0.85), `vitrdmg` `0000000100` (0.63). `gl11` repeats it at equal damage (0.82 both): `vitrbrk` all whole, `vitrdmg` `0100000101`. **Without the table no window breaks; right, seen twice.**

**`dm13`, 23 December, third run:**

| Car | Body health after the crash | Windows | Parts off after the crash, after opening everything |
|---|---|---|---|
| `vitrtea` | 0.46 (dm12: 0.71) | all broken | 7, 15 (dm12: 3, 13) |
| `vitrbrk` | 0.69 (0.83) | all whole | 3, 12 (2, 12) |
| `vitrdmg` | 0.79 (0.69) | windscreen and one more broken | 2, 12 (4, 14) |

`vitrtea` was hit hardest and lost its front bumper, wings and bonnet cleanly. In both runs it loses the same parts as cars with tearing records, so those records don't decide whether a part comes off. Whether they make the edge of a half-torn bumper look better can't be told from these pictures: `vitrbrk` in `dm13` has a bumper hanging in shreds, `vitrtea` never does. One such picture proves nothing.
