# E064: long lamps and a lower trunk, made by the general new-car script

25 December 2026, build 1.0.2.1. Follows E058 (e, trunk floor), where both were solved for one car by hand.

## Changed

- `newcar.py --lamps`: a lens at least 25 cm long and four times as long as wide is lit as a strip (points on its middle line, each vertex names its own place; `lamppoints.py` holds the method, the Furai's lamp step now uses the same functions and gives the same output as before). Shorter ones stay bulbs.
- `newcar.py --lamps` and `newcar.sh`: if `storage` lies lower than the donor's joint, the trunk floor of the donor's collision body goes down with it. The floor is taken as its vertices 4 cm below to 3 cm above the donor's `body_storage`; looked up in six stock cars (Vitello, Phoenix, Deviant, Itali RSX, Thrax, Schafter), where the floor lies within 1 cm of that joint, in the Vitello and Thrax with an edge 3 to 6 cm lower.

## Test

Box car `boxlow1` on the Vitello, storage 25 cm lower than the donor's, built by `newcar.sh` alone. Its day lamps (50 x 7 cm) and tail lamps (36 x 7 cm) come out as strips, all others as bulbs.

**Limits, written before the runs**

- **Lamps** (`bl1`, `bl2`, night, beside a Vitello). Passed: tail and day lamps glow as closed areas or lines without single dots, brake and indicator lamps still switch. Failed: dots, dark lenses, or a lamp that no longer switches.
- **Trunk** (`bt1`, `bt2`). Passed: something lies in the open trunk in both runs, as in the Vitello beside it. Failed: empty in both while the Vitello's isn't. Doesn't count: the Vitello's is empty too, or the lid doesn't open.
- No exception, archives unchanged.

## Result (25 December)

**Tail lamps, day lamps and indicators passed** (`bl1`, `bl2`): the tail lamps glow as closed red bars and the day lamps as closed white ones, no single dots; the indicator flashes amber. The day lamp on the flashing side is dark meanwhile. The line of a strip has bent ends, a flaw in how the middle line is found. No exception, archives unchanged.

**Brake lamps: not tested by these runs.** They stay dark in `brake`, `stop` and `stop1`, but so do the Vitello's beside them. `brake` stood before `stop` in the list, so the car wasn't moving, and the two `stop` pictures fall into the four seconds of gas. In `fk3`, where `brake` came right after `stop`, the Furai's brake lamps are lit.

The bent ends are corrected in `lamppoints.along`: the way is now measured from the whole short side at both ends, no longer from one corner. On five shapes with a known middle line the ends were up to 27 mm off, now at most 2.6 mm. The Furai's lines would move by at most 3.6 mm.

**Repeat, limits written before the runs:** `bl3`, `bl4`, views `rear,front,stop,brake`, the control box car `boxstd1` (same lamps, built with the corrected lines) beside a Vitello.

- Brake lamps passed: the box car's brake lenses are dark in `rear` and lit in `brake`, in both runs. Failed: dark in `brake` while the Vitello's are lit. Doesn't count: the Vitello's are dark as well.
- Strips passed: tail and day lamps glow straight from end to end. Failed: an end still bends or a corner stays dark.

**`bl3`, `bl4`: passed, both points in both runs.** The box car's brake lenses are dark in `rear`, `front` and `stop` and lit in `brake`, as the Vitello's bar beside them. They are short, so they are bulbs and show eight dots each. Tail and day lamps glow straight from end to end. The box car's tail lamps look brighter than the Vitello's while braking; not examined.

**Trunk failed, first try** (`bt1`, `bt2`): lid and prompts work, "Clear trunk" is offered, nothing lies in it, while the Vitello beside it holds a pistol and cash in both runs. Compared with the Furai's file: the rear edge of the floor (two points at 1.64 m) lies 42 cm behind `body_storage`, just outside the 40 cm I had taken, and stayed up. The floor became a ramp from +0.08 at the cabin to -0.17 at the nose and covers the place of `cargo_volume` (-0.17).

**Second try, written before the runs:** the area now reaches 40 cm past both joints, `cargo_volume` and `body_storage`. New and missing so far: a control, the same box car with `storage` where the donor has it (`boxstd1`). Runs `bt3`, `bt4` (low) and `bc1`, `bc2` (control).

- Passed: something lies in the low trunk in both runs.
- If the control is empty as well, the floor isn't the reason, and something else is missing in a box car.
- If the control holds something and the low one doesn't, the step is still wrong.

**Second try failed** (`bt3`, `bt4`): empty again, "Close" and "Clear trunk" are offered. **The control** (`bc1`, `bc2`): a pistol, in `bc1` with cash. So a box car lacks nothing, the depth is the reason, and lowering the floor isn't enough here, though it was for the Furai (`nl3`, `nl4`).

**Compared again:** floor and storage point stand to each other as in the Furai. Different is the way to the wall in front of them: on the Vitello the floor ends at y 2.03 to 2.06 and rises there to 0.22 m. `body_storage` lies at 2.06, right at that wall, in the Furai 12 cm behind it. The floor went down 25 cm, the wall's top did not, so the wall is 42 cm high in place of 17.

**Third and last try, written before the runs:** two remedies, each alone, on the same car. **A** (`bta1`, `bta2`): the top of the wall goes down as well. **B** (`btb1`, `btb2`): wall as it is, both storage joints 12 cm farther back.

- The remedy that shows something in the open trunk in both of its runs passes and goes into the script. If both pass, A, because it leaves the place to the maker of the car.
- If neither passes, the question stays open: a new car keeps the donor's storage height.

**Result: both remedies pass, in both runs each.** A pistol with its prompt lies in the low trunk with the wall lowered (`bta1`, `bta2`) and with the storage 12 cm farther back (`btb1`, `btb2`). So the wall hides what lies deep and close behind it; whether from the player's eye or from the reach of the prompt wasn't examined. **A is in the script** (`newcar.py`, `trunk_floor`): the vertices 7 cm before to 19 cm behind `body_storage`, 5 to 27 cm above it, go down with the floor. Its output on the Vitello is byte for byte the tested set. In the files of seven stock cars this range holds the top of the wall or the edge under the lid; in game only the Vitello was tried.
