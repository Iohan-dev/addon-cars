# E032: do ten randomly drawn experiments repeat?

- **Question (plan, "Verification of the whole investigation", 2):** does a run made again from its written description give the recorded result? At least nine of ten must; each miss lowers its finding.
- **Drawn by chance:** Python's `random.seed(20261223)`, ten of the 25 experiments whose test cars still exist, one run of each. Same startup sets as before, not built again. The registration mod is the newest one, which also asks for stock textures (MAT-005).
- **Expected, written while the first run was still going and before any picture or number was looked at:**

| Run | Repeats | Must show |
|---|---|---|
| `rv01` | `ty12` (E009, four type fields) | all four cars look like the control; spawn clean although one asks for dirt |
| `rv02` | `hd12` (E010, first four handling cars) | the changed cars differ from the control as in the table of E010, outside the range of equal cars |
| `rv03` | `sd11` (E012) | layout of the saloon: hips about 14 cm higher, head through the roof; the raised view looks over the car; both cars without damage scales dent |
| `rv04` | `wk12` (E023) | copy takes all parts, also the Deviant's spoiler; whole looks appear on the stock car only |
| `rv05` | `np11` (E024) | with the present test view (that of `np15`) a created person drives off with both cars |
| `rv06` | `la22` (E025) | control and "address 0" white, part 60 green headlamp glow |
| `rv07` | `ri43` (E026) | the mirror on the right wheel joint circles; a standing one is possible (1 in 19) |
| `rv08` | `pm11` (E028) | hips +9.6 and head +7.5 to 8.3 cm with the seat, camera +7.9 and -5.2 cm with the steering wheel, door turns about the new hinge |
| `rv09` | `bs12` (E030, saloon of boxes at night) | head, tail and brake lenses and indicators light |
| `rv10` | `in25` (E031) | no needle on any car; numbers blurred on the three copies, sharp on the stock car |

Beside them `rvfurai`: the test car and the stock Vitello, to see that nothing we had has broken.

## Results, 23 December: ten of ten

All eleven runs ended with `exit=0`, `packs.rpf` unchanged and no exception.

| Run | Seen | Repeats |
|---|---|---|
| `rv01` | four cars alike, all clean | yes |
| `rv02` | control 26.3 m/s after 3 s, 39.5 at the end, circle 11.3 m; double mass 13.2 and 24.8; half torque 11.3 and 24.4; gearbox 37.1 at the end | yes; the control is faster after 3 s than any equal car before (18.7 to 23.8), which widens that range |
| `rv03` | hips +14.4 cm and 11 cm back, the same as in `sd11`; raised view; both cars without damage scales dent | yes |
| `rv04` | copy takes all parts; whole looks on the stock car only | yes |
| `rv05` | created person drives both cars, 9.75 and 9.37 m/s | yes |
| `rv06` | green glow with part 60, white on the other two | yes |
| `rv07` | the mirror circles about the right wheel joint on all three cars | yes |
| `rv08` | hips +9.6 and head +8.2 cm with the seat, camera there unchanged; camera +7.9 up and 5.2 back with the steering wheel, the same to the millimetre; the door with the moved hinge turns about the new place and opens to 72.0 degrees like the others | yes |
| `rv09` | the same dots as in `bs12` on head, tail and brake lenses, brake only while braking; **indicators not shown** | yes, as far as `bs12` had shown anything |
| `rv10` | no needle; numbers blurred on the three copies, sharp on the stock car | yes |

**A fault in the table of expectations:** for `rv09` it copied the *prediction* of E030, not its result. No view of `bs12` switches the indicators on, and E030 had not said so. Made up for with `bs27` and `bs28` (E030): the left indicators flash, the right ones are not tested.

`rvfurai`: the Furai spawns, opens its lids, drives (23.3 m/s after 3 s) and dents (front parts moved up to 10 cm, engine at 0.58; Vitello up to 13 cm, engine at 0.72); wheels, name bar and first-person view as before. Nothing has broken. The Vitello's last picture shows an obstacle in front of the camera, so its dents are known from the joint numbers only.

No finding is lowered.
