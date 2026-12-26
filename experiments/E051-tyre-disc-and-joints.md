# E051: tyre size, and which joints the game may move

24 December 2026, build 1.0.2.1. Rows 26, 27 and 29 (WHE-001, SKE-005, SKE-002). Vitello copies, one change each, in all three model files (`edits.py`).

| Car | Change | Question |
|---|---|---|
| `vittyct` | none | control |
| `vittybg` | radius of the four tyre discs in the collision data x1.25 (33 to 41 cm, 36 to 45 cm) | does the tyre's real size come from there (WHE-001)? |
| `vittysm` | the same x0.8 (26 and 29 cm) | |
| `vitunfw` | flags 0x70 taken off `window_lf_mover`, `window_rf_mover`, `boot` | can the game shift a joint without them (SKE-005)? |
| `vitunfs` | flags 0x70 taken off `spacer_sus_lf`, `camber_lf`, `spacer_wheel_lf`, `wheel_lf` | |
| `vitunl0` | joint 0 taken off the joint list of every mesh section whose vertices don't name it | must it be listed (SKE-002)? |

Read before: the Vitello's right door has no 0x70 (0x7d00f), the left one has (0x7d07f), and both open. So turning needs no such flag. A public study (SixNG, pull request 60) says the tread keeps the radius of the collision disc.

Runs `tya1`, `tya2` (control and the two tyre cars; left, wheelfl, sprint, circle) and `tyb1`, `tyb2` (control and the other three; left, wheelfl, trywindown, doors, hood, sprint), with the wheels' own numbers in the log.

**Predictions, written before the runs:** the big discs lift the car by about 8 cm and draw a larger tyre round the same rim, the small ones the reverse. Without the flags the windows don't go down and the left front wheel stays at its place in the body. Without joint 0 nothing changes, as no vertex of those sections names it.

**Limits, written before the runs**

| | |
|---|---|
| The disc sets the tyre's size | way per turn of the wheel, or the height of the car, changes by at least half of the step, in opposite directions for `vittybg` and `vittysm`, both runs |
| It doesn't | under a tenth of the step for both cars, both runs |
| The flag is needed | the part stands still where the control's moves, both runs |
| It isn't | the part moves as on the control (a window: gone from the frame; a wheel: under 1 cm from the control's) |
| Joint 0 must be listed | mesh missing or misplaced on `vitunl0`, both runs |
| Doesn't count | the control's window doesn't go down, or the car hangs while loading (then that car is tried alone) |

## Results

**Tyre size: the disc sets it.** Four runs without an exception, `packs.rpf` unchanged.

| Height of the left front hub over the control | step of the disc | `tya1` | `tya2` |
|---|---|---|---|
| `vittybg` | +8.3 cm | +8 cm | +7 cm |
| `vittysm` | -6.6 cm | -5 cm | -6 cm |

Not as predicted: the rim grows and shrinks with the tyre, instead of keeping its size. The large wheel stands through the edge of the arch, the small one leaves a gap. Top speed in `sprint` differed by 1.5 m/s at most within a run, less than between the two runs of the control (31.1 and 33.8), so the runs show no effect on driving.

**Windows: the flag is needed.** On `vitunfw` the glass stays in the frame in both runs, on the other three cars it goes down. In the middle of the left pane the blue value is 77 with the glass and 55 to 66 without. The game's own state still says "window open" on all four: that state is no evidence. Only the enlarged pictures showed it; at first sight of `tyb1` I had taken all four for the same.

**Lids: not needed to turn.** `boot` without the flag opens as on the control, by the call and by prompt, both runs.

**Wheel: not decided.** `vitunfs` has its wheel within 1 cm of the control's. By the limit above that would mean "not needed", but the limit was badly chosen: on a parked car the control's wheel doesn't move either.

**Joint 0: need not be listed.** `vitunl0` misses nothing in any view, both runs.

The view `sprint` came after `hood` in `tyb1` and `tyb2`, where the player already stood outside. It didn't run on any of the four cars (`look_lost`) and isn't counted.

### Second attempt for the wheel

Runs `tyc1`, `tyc2`: `vittyct` and `vitunfs`, views sprint and circle. The test mod now logs the way from each front hub to the windscreen, which only the springs change.

**Limits, written before the runs.** Range of that way over both views, left hub:

| | |
|---|---|
| Flag needed | at most a fifth of the control's, both runs |
| Not needed | at least four fifths of the control's, both runs |
| Doesn't count | the control's range is under 1 cm, or the right hub (flags kept) differs from the control's by more than a third |

**Result: no verdict by these limits.** `tyc1`: left hub 0.98 of the control's range. `tyc2`: 0.39, and the right hub, whose flags were kept, 0.68. The reason is in the log: in `tyc2` the control was dropped from about half a metre at the start of the circle and the other car was not, and that drop makes most of the range. "Needed" is out already: the left hub without the flag never fell to a fifth.

### Third and last attempt

Runs `tyd1`, `tyd2`: the same views, `vittyct` first and `vitunfo`, which is `vitunfs` with three skeleton numbers of its own. Changed before the runs because of E057: a car with the donor's numbers may borrow what the game worked out for the control. Only samples from 1.5 s after the start of a view count, when every car stands on its wheels.

**Limits, written before the runs:** the first two rows as above, with this cut, and a control range of at least 1 cm. The rule about the right hub is dropped: with the cut, the right hub of the earlier runs differs by 0.61 and 1.46 although nothing was changed there, so one bump decides it. (With the cut, the left hub of those runs gives 0.91 and 0.88. That was seen before these limits and doesn't count as a result.)

**Result: not needed.** Left hub, range without the flags against the control: `tyd1` 19.4 of 20.6 mm (0.94), `tyd2` 22.0 of 19.9 mm (1.11). `packs.rpf` unchanged.
