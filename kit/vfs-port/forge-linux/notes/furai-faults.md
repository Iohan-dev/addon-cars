# Furai: five faults from the user's drive, diagnosed 2026-12-22

**Update, same night:** fixes for 2, 4, 5 and the name bar are in; see "Outcome" at the end and `FURAI-CHECKLIST.md`. The text below is the
diagnosis as written before them.

Diagnosis only. **Nothing was fixed**; the car, the add-on and `furai.blend` are unchanged. Every test ran the stock Vitello
right after the Furai as a control. `packs.rpf` unchanged in all runs. Only the test mod got new views.
Scripts: `tools/gta5/diagnose/`. Runs: `build/stage6-look-extra-` + the ending in brackets.
Car frame below: metres ahead / to the left / up, from the car's origin.

## 1. Passenger clips through the car: reproduced (x32hhzpo)

| | Furai | Vitello |
|---|---|---|
| Hips | 0.67 / -0.19 / -0.14 | 0.25 / -0.43 / 0.01 |
| Left foot | 0.99 / -0.38 / -0.09 | 0.99 / -0.38 / -0.09 |
| Right foot | 0.95 / -0.49 / -0.09 | 0.95 / -0.49 / -0.09 |
| Between the two seats' centres | 0.36 m | 0.84 m |

- **Cause A:** the feet stay in the Vitello's footwell to the centimetre, while the hips went 42 cm forward and 24 cm inward. The legs
  fold up: both knees go through the cockpit panels and the right foot through the side wall of the tub (sight-line test on the model).
  No joint lies within 36 cm of the feet, so the place seems to come from the seating data, not from the skeleton (inferred). The
  driver does not have this, because their feet follow the pedals, which were moved.
- **Cause B:** the Furai's seats are 36 cm apart, less than a man's shoulder width, so driver and passenger should run into each other.
  Not tested with two people.
- The passenger seat of the source model is also 8 cm further forward than the driver's, and the hips sit 9 cm ahead of its joint.
- Alone in the passenger seat the game slides the player over to the wheel; ped flag 51 stops that (test only).

> Correction: the user meant the trunk in the **nose**, which had no lid at all. This section is about the rear cover, a second fault.

## 2. Hood prompt "does nothing": reproduced, it opens where nobody looks (xemwkc__, w26mp1jh)

- The prompt ("Open", action `0x47496305`) shows at the tail on both cars and works on both. Furai: 12 degrees. Vitello: 28-30.
- **Cause: my hinge.** The Vitello's cover hinges at the cabin (y -0.48) and its latch is at the tail (y -1.99), so the edge in front of
  the player rises. I hinged the Furai's at the tail (y -2.04), turned by 180 degrees, and left the latch where it was: next to the hinge.
  The edge at the cabin rises instead, hidden from the player at the tail.
- It also stops at 12 of the allowed 20 degrees; the player's lifting animation seems to set the angle (the Vitello stops at 30 of 50).
- Same result after driving. The add-on's cover guard (`lids.rs`) did not interfere.
- The earlier note "tail-hinged cover" in `vitello-donor.md` is wrong.
- To check before changing it: with the hinge at the cabin the tail edge rises, and the rear wing is in the way.

## 3. Engine durability only in red: not a Furai fault as far as measured (w26mp1jh)

- This title's engine health is a number from 0 to 1 with three levels only **when written by script**: 1, 0.5, 0. (Corrected: in real
  crashes it is continuous, see Outcome.)
- Both cars show the same: at 0.5 a yellow "Engine damaged" for about 3 s, at 0 a red "Engine destroyed". Nothing is shown at 1.
- So the yellow stage is easy to miss. I saw no permanent gauge on the stock car either.
- Not settled: whether real crashes wear the Furai's engine down like the stock car's. In one 90 km/h crash each, the Furai's stayed at 1
  and the Vitello's went to 0, but the Vitello had hit the parked Furai, so that is no comparison.
- The three small icons under the car's name at boarding look alike on both cars. Their meaning was not looked into.

## 4. The body does not deform: cause proven in the files (91gvrf_f, `cage.py`, `dent.py`)

- **The damage itself works.** After a crash the Furai's hidden damage cage was bent like the stock car's (front bumper joint 10 cm,
  right headlight 12 cm; Vitello 6 and 20).
- **The visible body does not follow it.** Each vertex stores its place in that cage. On the Vitello the record matches the vertex (0.0 cm).
  On the Furai it is off by 26-51 cm in the middle case, up to 1.4 m, and 1.6-2.4 m for the lamps. Forge copies the record of the nearest
  donor vertex on the same joint, and the donor's `chassis` joint carries only a few inner parts, none ahead of 1.63 m. The Furai's nose reaches 2.28 m.
- 316,780 body vertices share 192 records, so large areas move as rigid blocks (hence the jagged engine cover after hits).
- Simulated 20 cm dent at the very front: stock nose moves 16.6 cm, Furai 3.9 cm, all of it equally. With exact records: 13.1 cm.
- **Second cause:** 91% of the Furai hangs on one joint (8 joints carry mesh; Vitello 86). Bumpers and wings cannot come loose.
- Generic Forge fault: every add-on with panels gets such records. Good PR candidate. `damage_lattice.locate` can already compute exact ones.

## 5. First person: reproduced, but the roof frame is the main cause (8b6_mp0b, `first_person.py`)

- **The camera follows the steering wheel**, not the head: 50 cm behind and 24 cm above it, within 2 mm on both cars.
- The Furai has a high wheel under a low roof, so the camera (0.58) sits 18 cm above the driver's head joint (0.39); Vitello 11 cm.
- Straight ahead, from there: +12 to +5 degrees door top and roof frame, +4 to -4 the windscreen's upper frame, -6 to -8 the wheel's rim, open only at
  -10. The horizon is behind the frame. The wheel covers the strip that is left.
- Lowering the camera 12 cm opens -5 to +3 degrees; also 15 cm further ahead, -6 to +5 (wheel left in place).
- Removing or lowering the wheel alone, with the camera where it is, would not show the road.

## Found on the way

- **The stats panel's name bar is empty** on the Furai (the boarding popup shows "Mazda Furai"). The name hook covers one call site; the panel probably uses another.
- Panel "Era": Furai "Modern", Vitello "2010s Modern".
- `SET_PED_INTO_VEHICLE` ignores a ped who already sits in the car.
- A Furai mesh problem seen in first person: the dashboard top looks like bare grey cloth, very bright in the sun.

## Outcome (2026-12-22, night)

| Fault | Result | Runs (`/tmp` names; views in `build/stage6-look-extra-*`) |
|---|---|---|
| Front trunk | `nose_lid.py` cuts a lid, black tub below; prompt opens it to 49 degrees; guarded by `lids.rs` (door 5) | trunk1, trunk3 |
| Deformation | exact damage records and grown panel cages; nose 13.0 cm in the simulated dent | dent1, dent4, cover2 |
| Rear cover | hinge at the roof's rear edge, wing lifts along; 29 degrees | cover1, cover2 |
| First person | wheel and camera 12 cm lower; open -5 to +5 degrees | first1 (`o9csx4ke`) |
| Name bar | second lookup site served, table reference filled in by the title's own lookup | bar1 (`1kxguyfm`) shows the cause, low1 (`9lohvhdq`) the fix |
| Passenger | not fixed, user's decision | bar1, low1 (`super_low`), sch1 (`et7dwisx`, `schafter3`) |
| Engine warning | same as stock | wear (`emsfxdye`) |

**Passenger's feet** (right/ahead/up, metres; left foot, right foot):

| Seating data | Left foot | Right foot | Head height |
|---|---|---|---|
| Vitello's own | 0.38 / 0.99 / -0.09 | 0.49 / 0.95 / -0.09 | 0.36 |
| `super_low` | 0.35 / 1.03 / -0.06 | 0.47 / 1.00 / -0.06 | 0.52, through the roof |
| `schafter3` | 0.34 / 0.93 / -0.08 | 0.54 / 0.93 / -0.07 | 0.54, through the roof |
| Stock Vitello car | 0.38 / 0.99 / -0.09 | 0.49 / 0.95 / -0.09 | 0.53 |

So neither the skeleton nor the seating data places them; the animation does. Upstream has not solved this either (Forge issues #30, #31,
`research/OCCUPANT_POSITIONING.md`).

**Engine health in three equal 90 km/h crashes each:** Furai 0 / 0.18 / 0.19, Vitello 0 / 0.31 / 0.36, falling in steps of any size.
Messages: "Engine damaged" (yellow) at 0.31-0.36, "Critical engine damage" (red) at 0.18-0.19, "Engine destroyed" at 0.

**Name bar:** the caller at `0x00C3F3E0` keeps a text object: string at +0x10, table reference at +0x20 (low half 0 = none), label at +0x28.
Drawn texts had `db982272:3c4`, ours `0:45a`. `labels.rs` now looks up a stock label (the Vitello's name) with the same arguments,
so the title fills in and counts that reference itself.
