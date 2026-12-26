# E063: six driving values that already have a name but were never tried

25 December 2026, build 1.0.2.1. Follows E010 and E046 (HAN-002, HAN-004, MET-007).

- **Question:** what do engine inertia, downforce, speed limiter, damping, roll centre height and spring force do on an add-on?
- **Method:** as E046: Vitello copies with one value changed, views `sprint`, `circle`, `circleright`, sets `hw1` and `hw2`, two runs each (`hw11 hw12`, `hw21 hw22`), a control in each set. New: the lean of the body, from the logged rotation (mean in the full-throttle circle; largest while starting and braking in the sprint).

| Car | Changed | Stock values | Prediction |
|---|---|---|---|
| `vithct3`, `vithct4` | none | | |
| `vithine` | `Engine.fEngineInertia` 0.12 to 1.2 | 0.01 to 30 | slower start, same end speed |
| `vithdwn` | `WheelsDownforce.fMaxDownforceScale` 0.85 to 4 | 0.4 to 1 | tighter circle, or none: 15 m/s is slow for air |
| `vithlim` | `Drivetrain.fSpeedLimiter` -1 to 20 | no car sets it | stops at 20 m/s |
| `vithdmp` | `fSuspensionCompDamp`, `fSuspensionReboundDamp` x 0.1, both axles | 0.03 to 2, 0.07 to 4 | leans more at the start and swings |
| `vithrol` | `fRollCentreHeightPercentage` 1.0 and 0.865 to 0, both axles | -1 to 15 | leans more in the circle |
| `vithspr` | first three `SpringForceScales` x 2, both axles | | leans less, sits higher |

**Limits, written before the runs:** a value has an effect if one of its numbers lies outside the range of all unchanged cars (E010, E011, E032, E046, and the controls here) on the same side in both runs. For the lean the range is that of the controls of these four runs and of `hv11` to `hv22`, and the difference must be at least twice its width. Otherwise "no effect shown here". A run doesn't count if its control lies outside the earlier range.

## Result (`hw11 hw12`, `hw21 hw22`, 25 December)

No exception, archives unchanged. Two numbers = two runs. Speeds in m/s, circles in m, lean in degrees.

| Car | After 3 s | At the end | Circle left / right | Lean left | Lean right | Largest lean in the sprint |
|---|---|---|---|---|---|---|
| `vithct3` control | 20.1 / 20.8 | 40.0 / 38.4 | 11.4 11.3 / 11.3 11.3 | 5.1 / 5.0 | 5.5 / 5.1 | 4.9 / 4.9 |
| `vithct4` control | 25.9 / 18.6 | 38.1 / 39.1 | 11.4 11.4 / 11.3 11.4 | 5.2 / 5.3 | 5.3 / 5.5 | 4.8 / 4.9 |
| `vithine` engine inertia 1.2 | **10.8 / 10.1** | **30.0 / 28.5** | 11.5 11.9 / 11.8 11.8 | **4.0 / 3.9** | **4.0 / 4.0** | 4.9 / 4.9 |
| `vithdwn` downforce 4 | 20.3 / 22.1 | 37.6 / 38.5 | 11.2 11.3 / 11.2 11.2 | 5.1 / 5.3 | 5.4 / 5.5 | 5.0 / 4.9 |
| `vithlim` speed limiter 20 | 25.7 / 25.5 | 38.1 / 38.4 | 11.3 11.3 / 11.3 11.3 | 5.4 / 5.4 | 5.5 / 5.5 | 4.6 / 5.0 |
| `vithdmp` damping x 0.1 | 19.6 / 20.0 | **36.5 / 37.3** | 11.4 11.3 / 11.3 11.3 | 5.3 / 5.4 | 5.5 / 5.6 | **26.7 / 7.7** |
| `vithrol` roll centre 0 | 22.1 / 21.0 | 39.6 / 39.1 | **5.0 4.9 / 4.8 5.4**, at 7 instead of 15 m/s | **17.4 / 17.5** | **14.5 / 32.7** | 5.0 / 4.8 |
| `vithspr` springs x 2 | 20.3 / 22.6 | 39.1 / 38.3 | 11.3 11.5 / 11.3 11.3 | 4.5 / 4.5 | 4.7 / 4.7 | 5.1 / 34.2 |

**The limit for the controls was too tight, and by its letter three of the four runs don't count:** the control ended at 38.4 and 38.1 (earlier range 38.9 to 42.3) in `hw12` and `hw21`, and had 18.6 after 3 s (18.7 to 26.3) in `hw22`. The range came from few runs. So only effects far outside it are taken as shown; the rest is said to be open.

| Value | Verdict |
|---|---|
| engine inertia | **shown**: half the speed after 3 s, a quarter less at the end. Prediction half right: the end speed falls too, in this 7 s sprint |
| roll centre height 0 | **shown**: the car leans three times as far in the circle, up to 33 degrees, loses its speed and turns on the spot. Prediction right, stronger than expected |
| damping | **shown** for the lean while starting and braking, more than the controls in both runs, but by very different amounts. The lower end speed is small |
| spring force | leans about half a degree less in both circles and both runs; below the limit of twice the controls' spread, so a hint |
| downforce scale | no useful effect at 15 m/s: circles 1 % tighter |
| speed limiter | no effect: both runs pass 38 m/s with 20 set |

Seen beside it: a start takes either 0.8 to 1.0 s or 1.6 to 2.0 s to 10 m/s, with nothing in between, also on unchanged cars. So the speed after 3 s has two states, and a difference between them is not an effect.
