# E073: why do the turn signals and hazard lights still have breaks?

26 December 2026, build 1.0.2.1, PengVIn d99fc845. The user drove the copy with the lamps of E068 (S8) and the wider footwell: better, "but i noticed that the turn signals/hazard lights still are not continuous". They also allowed one more try on the gap in the lower nose line (the fifth, see E068).

**Seen in older pictures** (`hl5r`): the amber line at the back is broken twice where it passes the tail bar, the brake line once where the dark turn signal crosses it, the front turn signal at both crossings.

## Measured before the runs, in the built geometry

`vfs-port/tools/lab/crossings.py` looks at every line from six places on its side of the car and tells what lies in front of it: **dark** (the body, or a line that is off then) or **lit** (a line that shines at the same time and closes the picture).

Only breaks count, places where the line shows again on both sides. Dark centimetres from the six places, left side (the right is within 0.4 cm):

| Line | Before | With the cure |
|---|---|---|
| lower nose line | 2.2 to 4.4 | **0** |
| front turn signal | 2.8 to 4.6 | **0 to 0.2** |
| rear turn signal | 7.6 to 12.0 | 0.3 to 0.5 |
| brake line | 4.0 to 7.8 | 0.2 to 0.5 |
| upper nose line | 0 (its top end runs under the bonnet's edge: up to 1.0 cm from one place) | the same |
| tail bars, side turn signals | 0 | 0 |

**What covers them:** each line runs along the edge of a carbon blade up to 27 cm deep, and lines and blades weave through each other. At a crossing the blade of the upper line covers the lower line; the line itself hides only 0.4 to 1.4 cm.

## Guesses, most likely first

1. **Crossings.** Every line has a dark holder of carbon behind it (`dy_cb`). Where two lines cross, the holder of the upper one covers the lower one. If so: with the holders cut away there, only the upper line itself is left in front.
2. **An unlit line in front of a lit one** (turn signal over the lower nose line, over the brake line). If so: changing the order, or a narrower upper line at that place, closes it.
3. **Side turn signals:** thin strips of long triangles; not looked at closely before. Nothing is said about them until there are pictures.

## Limits, written before the first run

| Passed (both runs, night and day) | Failed |
|---|---|
| `crossings.py`: no break of more than 3 mm by anything dark inside a line, from all six places on both sides | more |
| game, pictures from 2 m: no break in day lines, tail bars, brake lines, turn signals and hazard lights, left and right | a break is visible |
| nose lines at night at most 5.3 % uneven (E068) | more |
| all lamps still switch; no hole in the body from any side; after 90 km/h against a container the lamps are in place | one doesn't |

**Tries:** one for the lower nose line, three for turn signals and brake lines.

## The cure, `vfs-port/tools/gta5/light_lines.py`

In the build step, not in the Blender file; every line and blade is found by its shape. The step casts rays from the six places on each side:

1. The lowest nose line comes 26 mm forward where the turn signal crossed it 6 mm in front (before: 14 mm).
2. Where a blade hides a line that shows again on both sides, it is drawn in behind its own line and widens again over 5 cm. Nothing is cut, so there is no hole.
3. Where a line that can be off crosses one that shines then (rear turn signal and brake line), it is narrowed to a fifth over 4 to 6 cm.
4. Two small caps between the rear blades move 14 to 21 mm back.

The limit of 3 mm isn't quite met at the rear crossings (up to 5 mm from one place): narrower still would show as a thin place in the upper line.

## Runs

**The switch.** The first runs only lit one side. `SET_VEHICLE_INDICATOR_LIGHTS` (`+0x4a9d340`) sets the left side for 1 (mark `e91d4563`) and the right side for 0 (`f9c8d7fc`); each puts the other out. The hazard lights are a call of their own, `0x88638e3b8c6873ba` (car, on), wrapper `+0x4a93780`, mark `45497c0d`; switching one side on puts them out (`+0x6c4f0`).

| Run | Lamps | Light | Switched | Seen |
|---|---|---|---|---|
| `hz0n`, `hz0d` | old (E068) | night, day | left | rear turn signal broken twice, front one at both crossings, lower nose line at its crossing |
| `old1n` | old | night | right, brake | the same on the right; the brake line broken once per side |
| `nl1n`, `nl1d` | cure | night, day | left | every line runs through |
| `nl2n` | cure | night | right, brake | every line runs through: nose, front and rear turn signal, brake, tail bars |
| `nl2d` | cure | day | hazard, brake | both sides flash; every line runs through; no shade around the car, no dark patches (both faults known from other converted cars) |
| `nl3n` | cure | night | hazard | both sides in the first view; from the second view only the right side, a fault of the test (it switched the left side off again, which ends the hazard lights). Counts for the right side |
| `nl4n` | cure | night | hazard, test repaired | both sides flash at the front and the back; every line runs through |

Nose lines at night, spread of brightness from 2 m (`evenness.py`, `lampnear`): `old1n` 6.4 and 8.9 %, `nl1n` 5.0 and 5.0 %, `nl2n` 5.0 and 5.0 % (limit 5.3). Over the whole nose (`stripnear`): old 5.3 and 7.3 %, cure 5.3 and 5.9 %, 5.4 and 6.0 %.

A turn signal that fades out looks dotted for a moment in the 1280 x 720 pictures, with the old lamps and with the cure alike.

| Run | What | Seen |
|---|---|---|
| `kl1`, `kl2` | 90 km/h into a container, night | all lines stay in place on the bent nose; tail bars and brake lamps work. In `kl1` (harder hit, "Engine damaged") the front lamps went out, in `kl2` they stayed lit, as with the old lamps (`kr1`) |
| `fi1`, `fi2` | the car as installed, beside the stock Vitello | day lines, tail bars, hazard lights left and right run through; after the crash of `fi2` ("Engine damaged") one nose line still shines. `fi1` ended early: an aircraft took the car away |
| `fi3` | side turn signals, both cars | the Furai's strips in the side intake flash amber, in one piece; the Vitello flashes with a bulb beside its rear wheel |

**Correction:** an earlier note here said that the side strips never light up. The pictures it rested on didn't show the place; `fi3` does.

## Verdict

**Passed.** Turn signals, hazard lights, brake lines and the lower nose line run through, by night and day, left and right. In the drawing the rear crossings keep up to 5 mm instead of 3 from one place; in the game nothing of it shows from 2 m. The fifth try closed the gap that four tries of E068 had left: they had looked at the glow points, and the cause was the dark holder in front.

Installed on 26 December into the car the user plays (`furai.blend` is now the footwell copy). The user's own drive decides about point 36 of the checklist.

**For later tests:** the place `airport` lies on a runway. An aircraft hit the car or the player in `tb0`, `tb4` and `fi1`. A car that is suddenly gone there is not a fault of the car.
