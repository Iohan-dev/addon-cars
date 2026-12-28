# E081: the i8's real weight and acceleration

- **Figures** (BMW press data sheet of 2014): 266 kW, 5.6 kg/kW unladen, so about 1,490 kg; 0 to 100 km/h in 4.4 s; top speed held at 250 km/h. The kilograms are worked out from the two printed numbers.
- **Donor, measured beside it** (`i8drive`): 0 to 27.8 m/s in 3.9 s with `fMass` 1575 and `fEngineTorqueMultiplier` 548.
- **Set:** `fMass` 1490, `fEngineTorqueMultiplier` 460 (= 548 x 1490/1575 x 3.9/4.4), after HAN-004. Grip, steering, brakes, drag, gears: the donor's, no figures looked for.
- **Built** in one go from the model with `importcar.py build` and `newcar.sh i8 i8f`, which also tests the whole chain with parts, dials, wheels and driving values.

**Limits, written before the runs** `ih1`, `ih2` (beside a stock Vitello):

| Result | Limit, both runs |
|---|---|
| Passed | 0 to 100 km/h in 4.0 to 4.8 s; both circles without rolling over; brakes straight (under 1 m sideways more than the Vitello); no tyre outside the body, wheels turn and steer |
| Failed | anything outside; then one more step with the torque |

## Results

Run of 27 December 2026 beside a stock Vitello, no exception.

| | i8 `ih2` | Vitello `ih2` |
|---|---|---|
| 0 to 27.8 m/s | 4.26 s | 4.94 s (3.92 s in `i8drive`: a start is either quick or slow, HAN-004) |
| fast circle, left and right | 11.4 and 11.3 m, 19.7 and 19.8 m/s2 | 11.4 and 11.3 m, 19.8 and 19.9 m/s2 |
| slow circle | 4.7 m | 4.7 m |
| sideways at the end of the sprint | 2.2 m | 3.0 m |

- `ih1` showed the car for 3 s per view, too short to measure; its pictures count (wheels flush, turning, steering).
- `ih3`, the second run that counts: 4.82 s to 27.8 m/s (Vitello beside it 4.92 s), circles 11.4 and 11.3 m, slow circle as before, 1.7 m sideways. **0.02 s over the limit, so not passed**; mean of both runs 4.54 s against the real car's 4.4 s.
- **One step, as the table says:** `fEngineTorqueMultiplier` 475 (= 460 x 4.54/4.4). Runs `ij1`, `ij2` with set `startup-cars`, same limits; a start is still either quick or slow, so the mean of both counts as well.

| With torque 475 | i8 | Vitello beside it |
|---|---|---|
| 0 to 27.8 m/s, `ij1` / `ij2` | 4.62 / 4.18 s, mean 4.40 s | 4.59 / 4.42 s |
| fast circles | 11.3 to 11.4 m | 11.3 to 11.4 m |
| slow circle | 4.7 m | 4.7 m |
| sideways at the end of the sprint | 2.0 / 2.1 m | 2.6 / 2.8 m |

**Passed**, both runs. No exception, own saves unchanged.

**Correction, 28 December (E088):** all times above count from the start of the view, but the throttle comes 1.0 s later. Without that second the i8 needed 3.7 and 3.2 s, so it was too quick, not right. The comparisons with the Vitello beside it stay valid.
