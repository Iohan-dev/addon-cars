# E033 The cures together in one car

24 December 2026, build 1.0.2.1. The test car (a new body on the Vitello) was rebuilt with the cures found for its faults. Each cure had been tested alone before; this shows them together. No predictions were written before the runs, except the limits of `checkcar.py`.

| Change | Before | After | Runs |
|---|---|---|---|
| Damage cage pulled out to a hinge that lies ahead of its lid (`hinge-in-cage.patch`) | joint 25.4 cm off its cell | under 3 cm; the lid stays shut to 4 degrees in two hard crashes | `fr6`, `fr7` |
| One object and one material per window, named in `own_windows` | no window breaks | one (front left) and two (front left, windscreen) broken after the same crash that costs the stock car three, by the game's own window test | `fr9`, `fr10` |
| Joint numbers in one byte or flagged | 170 sections wrong | 0 | file check |
| Far file thinned (`far-model.patch`): 11 cm per vertex on the body, 30 cm on engine and cockpit, 6 cm along seams | 37,035 vertices | 14,967; no holes at 10, 22, 45 and 80 m | `ft6d` |
| 19 lamps as bulbs on the car's own lenses: 100 points per tail lamp, 98 per day lamp, 12 per indicator | points up to 30 cm in the air | tail bars and day line look closed | `ft6a`, `fr5` |

Learned on the way:

- **The cage exists twice.** The compiler computes the vertices' cells in its own copy of the donor's cage and stores another copy. A change to one of them put 1,073 of 4,268 lid vertices up to 24 cm off their cells while the joint looked right. `fit.py --file` shows it.
- **A lamp may use rows of the point table that another lamp left free.** The two rear indicators have one point each on the donor; here they use 12 rows freed by the shorter tail lamps. The left one flashes amber (`ft6a`, `fr5`).
- The switched-on day lines take the colour of the mesh's own lamp picture, the points take the lamp's.
- After the breaks the clear glass makes little difference in the picture, so the window test of the game decides, not the picture.
