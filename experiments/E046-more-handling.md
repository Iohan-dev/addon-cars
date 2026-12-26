# E046: six more driving values, with names from ViceHook

- **Question (HAN-002, HAN-004, MET-007):** what do gear ratios, shift point, wheel mass, brake bias, traction bias and low-speed traction loss do on an add-on, when they are changed in its driving profile?
- **Read first:** ViceHook 4ebd068 (0x000NULL, MIT), notes in `src/handling.cpp`. It changes these values on a running car and says where they sit there: the car keeps a copy of the wheels record, and lock +8, handbrake +0xCC, brake force +0xB4, brake bias +0xB8, traction bias +0x100, low-speed loss +0x108, wheel mass +0x188 are the places our field table has in the file. So the record in memory is laid out like the one in the file, and one name is new: `39a50fe0` (WheelsHandlingData +392, 3 to 440 in stock cars, 19 on the Vitello) is the **wheel mass in kg**. It also says that `fGearboxMaxSpeed` is only the speed the game's drivers aim for and that every car has a cap of 150 m/s, which would explain why half of `fGearboxMaxSpeed` changed so little in E010. Its code is not used.
- **Method:** as E010: Vitello copies with one value changed, views `sprint`, `circle`, `circleright`, `lab/measure.py`. Sets `hv1`, `hv2`, two runs each (`hv11 hv12`, `hv21 hv22`), a control in each set.
- **Limits, written before the runs:** a value has an effect if a number lies outside the range of the unchanged cars of E010, E011 and E032 (18.7 to 26.3 m/s after 3 s, 38.9 to 42.3 at the end, braking 16.6 to 23.9 m/s2, circle 11.3 to 11.9 m) and of this set's control, on the same side in both runs. Otherwise "no effect shown here".
- **Predictions, written before the runs:**

| Car | Changed | Prediction |
|---|---|---|
| `vithgea` | seven forward gears x 0.6 | clearly slower after 3 s |
| `vithwhm` | wheel mass 19 to 190 kg | slower start |
| `vithlow` | low-speed traction loss 2.1 to 6.3 | slower in the first 2 s, same end speed |
| `vithbrb` | brake bias 0.5975 to 0.1 (nearly all on the rear) | weaker braking |
| `vithtrb` | traction bias 0.4865 to 0.8 | slower start, wider circle or a spin |
| `vithups` | shift point 0.9 to 0.6 | shifts earlier, slower after 3 s |

## Result

`hv11 hv12`, `hv21 hv22`, 24 December, no exception, archives unchanged. Two numbers = two runs. Speeds in m/s.

| Car | After 3 s | At the end | Circle left / right, m | Verdict by the limits | Prediction |
|---|---|---|---|---|---|
| `vithct1` control | 19.0 / 19.5 | 40.2 / 40.3 | 11.3 / 11.3 | - | - |
| `vithct2` control | 20.2 / 22.0 | 40.3 / 38.4 | 11.3 / 11.4 | - | - |
| `vithgea` gears x 0.6 | 20.5 / 26.4 | 38.8 / 39.1 | 11.3 / 11.3 | no effect shown | **wrong** |
| `vithwhm` wheel mass x 10 | 17.2 / 16.9 | 36.5 / 36.6 | 11.7 / 11.7 | **slower**, both runs | right |
| `vithlow` low-speed traction loss x 3 | 20.7 / 19.1 | 39.4 / 39.2 | 11.4 / 11.3 | no effect shown | **wrong** |
| `vithbrb` brake bias 0.1 | 21.4 / 19.5 | 40.2 / 40.3 | 11.6 / 11.5 | no effect shown on speed or circle | see below |
| `vithtrb` traction bias 0.8 | 19.4 / 20.2 | 39.7 / 39.7 | 1.4 and 2.3 / 0.8 and 2.1 | **spins on the spot** under full lock and full gas, both sides, both runs | half right: the start isn't slower |
| `vithups` shift point 0.6 | 17.2 / 17.1 | 33.3 / 31.6 | 11.4 / 11.4 | **slower**, both runs | right |

**Braking:** most cars still rolled when the view ended, so the usual number is missing. The slope of the speed instead: brake bias 0.1 gives 14.4 / 13.1 m/s2, the two controls 18.1 / 15.8 and 16.4 / 14.6. Lower in both runs, but the other changed cars lie at 14.2 to 18.7, so it is a hint and no result.

**Read with E010:** gear ratios x 0.6 and gearbox speed x 0.5 both change next to nothing in a 7 s sprint from standing. So the acceleration of this car doesn't follow the ratios of the file directly. Why is open. What does change it: mass, torque, shift point, wheel mass, drag.
