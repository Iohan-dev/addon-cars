# E010: what do single driving values do?

- **Question (study 5, partly 3 and 4):** which effect does each named value of the driving profile have, and how large is it?
- **Method:** Vitello copies, one value (or one pair front and rear) changed in each. `lab/fields.sh`, sets `hd1`, `hd2`, `hd3`. Each car: full throttle for 4.5 s, then full brakes (`sprint`); a circle at full lock and full throttle to each side (`circle`, `circleright`). `lab/measure.py` works out the numbers.
- **Control:** `vithctl`, twice in set `hd1`.
- **Predictions, written before the runs:**

| Car | Changed | Prediction |
|---|---|---|
| `vithmas` | mass x 2 | as `fEngineTorqueMultiplier` and brakes are perhaps per mass (as in GTA V): no change in speed |
| `vithtrq` | engine torque x 0.5 | about half the acceleration once the tyres grip |
| `vithtop` | gearbox top speed 82 -> 41 | shorter gears: quicker at first, speed ends near 41 m/s |
| `vithlck` | steering lock x 0.5 | larger circle |
| `vithgrp` | tyre grip x 0.5, peak and sliding, front and rear | about half the sideways and braking values |
| `vithbrk` | brake force / 3 | braking about a third, unless grip limits the control |
| `vithfwd` | drive bias 0.22 -> 1 | front-wheel drive: slower start, wider circle |
| `vithrai` | suspension raise 0 -> 0.1 | body 10 cm higher |
| `vithsof` | lower limit -0.12 -> -0.3 | rides higher or wheels drop further |
| `vithcom` | centre of mass 0.71 m higher | leans or rolls over in the circle |
| `vithdrg` | drag 0.0005 -> 0.02 | same start, lower speed at the end of the sprint |

## Results

Set 1 (`hd11`) is void: the cars did not move off. Good runs: `hd12 hd13`, `hd21 hd22`, `hd31 hd32`. Two numbers = two runs. Speeds in m/s.

Control: 20 after 3 s, 39.4 to 40.0 at the end of the sprint; braking 15.9 to 18.3 m/s2; full-throttle circle of 11.3 m radius with 19.9 m/s2 sideways; slow circle about 4.7 m.

The seven cars of E011 drive like the control and show how much equal cars differ: 18.7 to 23.8 after 3 s, 38.9 to 42.3 at the end, braking 16.6 to 23.9, circle 11.3 to 11.9 m. A result counts here only if it lies outside these ranges. (Later, in E032, an unchanged copy reached 26.3 after 3 s, so that range is wider than seven cars showed; the results below lie outside it still.)

| Car | Result | Prediction |
|---|---|---|
| `vithmas` mass x 2 | 14.5 / 11.7 after 3 s, 27.2 / 24.8 at the end; braking 19.5; circle 11.0 m | **wrong**: engine torque is an absolute value, so twice the mass halves the acceleration. Brakes and grip scale with the mass |
| `vithtrq` torque x 0.5 | 15.9 / 11.0 after 3 s, 24.3 / 24.9 at the end | right |
| `vithtop` gearbox speed x 0.5 | same start, 38.0 / 37.7 at the end | **wrong**: only a small effect within the sprint |
| `vithlck` steering lock x 0.5 | slow circle 9.6 / 9.3 m, fast circle 17.5 to 19.4 m | right |
| `vithgrp` grip x 0.5 | circle 20.5 m with 10.9 m/s2; braking 12.5; start hardly slower | right for cornering, less for braking and start |
| `vithbrk` brake force / 3 | braking 13.3 / 17.6 | **wrong**: no clear change. Forward braking may be limited by something else |
| `vithfwd` front-wheel drive | 0 to 10 m/s in 2.19 / 2.31 s, slower than the control; circle 10.6 m | half right: slower start, but the circle is a little tighter |
| `vithrai` suspension raise 0.1 | body clearly higher, drives the same | right |
| `vithsof` lower limit -0.3 | no clear effect, circle 11.7 m | **wrong** on this flat ground |
| `vithcom` centre of mass +0.71 m | rolls over in the circle | right |
| `vithdrg` drag x 40 | 23.4 / 22.2 at the end | right |

**For producers:** set the mass first, then the torque for the wanted acceleration. If the mass changes, torque must change by the same factor.

**Limits:** flat concrete, sprint of 4.5 s. Real top speed, bumps and wet ground were not driven.
