# E084: the i8's tyres against its wheel arches

28 December 2026, build 1.0.2.1.

- **Fault, seen by the user:** the i8's wheels stand too far inside the body.
- **Cause:** E079 moved them in until nothing stood out, and never compared them with the real car. Read from the model: the body at the arches is 0.914 m (front) and 0.925 m (rear) from the middle; the tyres ended at about 0.870 and 0.892 m.
- **Real car** (BMW press kit): track 1,644 mm front, 1,721 mm rear; tyres 195/50 R20 and 215/45 R20.
- **Change:** 3 cm in at the front and 2 cm at the rear instead of 8; tyres 6 cm narrower in front (195 mm) and 15 cm at the rear (205 mm; 215 would need the common slot). By calculation they end at 0.910 and 0.922 m. All four parts sit in the slots of one axle, because upgrades bought later go into the common slot.

**Limits, written before the runs** `qw1`, `qw2`:

| Passed, both runs | Failed |
|---|---|
| tyre ends 0 to 15 mm inside the arch, front and rear; full lock and bumps without the tyre going through the body; same look as the photos; still right after other rims are bought | sticks out, or more than 15 mm inside |

## A second measurement, before more pictures

- `qw1`, `qw2`: no exception, saves and `packs.rpf` unchanged, full lock without contact, side view like the reference photos.
- **My arch figures were wrong.** Measured on the compiled model, all around each wheel, the edge of the arch lies 0.888 m (front) and 0.900 m (rear) from the middle, not 0.914 and 0.925. The first figures were taken from other places of the body. By this the tyres of `qw1` stand about 2 cm **out**, not 4 mm inside; at the old setting (E079) they ended 18 and 8 mm inside.
- The real car, at the model's scale (0.971): track 0.798 + half a tyre 0.095 = 0.893 m in front, 0.836 + 0.104 = 0.940 m at the rear.
- **Run `qw3`** looks straight down on the arch edge (views `archfl`, `archrl`, 1 mm to a pixel), i8 beside a stock Vitello. The limit stays: 0 to 15 mm inside. If the tyre stands out, spacing and width are set again from the measured edge.

## Pictures from above decide

At the ground one pixel is 1.04 mm. Positive: the tyre stands out.

| Run | Spacing front / rear | Front | Rear, middle of the arch / its rear end |
|---|---|---|---|
| `qw3` | -30 / -20 mm | not visible (by the other two steps about +2) | 0 / +7 |
| `qw5` | -20 / -30 mm | +12 | not visible |
| `qw6` | +10 / -10 mm | +43 | +10 / +17 |

- A step of the game's spacing parts moves the tyre by its own value: 30 mm between `qw5` and `qw6` gave 31.
- **The calculation is 9 to 19 mm too far out** (four wheels, two cars): the tyre one sees ends further in than its collision shape. `tyres.py` now takes 12 mm off and warns outside of -10 to 25 mm; the picture has the last word. `checkcar.py` runs it for every car.
- **New values: -40 mm front, -30 mm rear.** By these pictures the tyres end 8 mm inside in front and 3 to 10 mm at the rear.
- **The Furai** (`qw4`, only noted): its tyres stand 32 mm (front) and 56 mm (rear) out of the body seen from above. Its rims and places were chosen and accepted by the user, so nothing is changed.
- Runs `qw7`, `qw8` with the new values decide; same limits.

## With the new values

- `qw7` (set `startup-both`): from above no tyre can be seen, front or rear, so it ends inside the arch; by the measured steps 8 mm in front, 3 to 10 mm at the rear. From the side and at full lock nothing touches the body, and beside nine photos of the real car the wheels stand alike.
- `qw8`: the same six views, the same result. **Passed in both runs.** Still open: the wheels after rims bought in the workshop.

## The rear tyre is 185 mm wide, not 205

Read from the finished files for the car card (E088): the donor's rear tyre is 335 mm wide, not 355 as assumed above, so -150 mm makes 185. The game's steps for one axle allow -120 mm, that is **215 mm as on the real car**, without the common slot. With the axle 1 cm further in (-40 mm) the tyre's edge should end about 5 mm inside in the middle of the arch, by the measured steps up to 2 mm out at its rear end.

Runs `wr1`, `wr2` (the test puts both parts on `startup-garage`), limit as before: 0 to 15 mm inside, nothing touches at full lock. If it stands out, 185 mm stays.

- `wr1`: seen from above no tyre shows, front or rear; from the side and behind it stands as before, only wider. No exception.
- `wr2`: the same, and nothing touches while circling at full lock. **Passed in both runs:** the i8 now has the real tyre widths, 195 mm in front and 215 mm behind (`map.toml`: spacing -0.04 / -0.04, width -0.06 / -0.12).
- `sh28i`, `sh28l` (final set, workshop): "Atomic Race Tires" and "Classic Snowflake Rims" ($1,830) bought. Tyre and rim stay where they were in the arch, front and rear, in the workshop and on the street afterwards. **That was the last open point.** Not tried: the larger and smaller rim sizes the page also sells.

