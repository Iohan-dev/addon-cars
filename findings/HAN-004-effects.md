+++
claim = "Engine torque is an absolute value: twice the mass halves the acceleration. Brakes and tyre grip scale with the mass. Steering lock sets the slow circle, grip the fast one, drag the end speed; the height of the centre of mass decides whether the car rolls over."
system = "handling"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["HAN-001", "HAN-002"]
affects = []
unknown = ["Why a third of the brake force brakes nearly as hard", "Why half the gearbox speed and gear ratios x 0.6 change so little", "Whether the brake bias weakens braking (a hint in E046)", "Front-wheel drive turned tighter, not wider", "Real top speed, bumps, wet ground, downforce at high speed", "Why a start is either quick or slow on the same car"]

[[evidence]]
kind = "game"
experiment = "E010-handling.md"
runs = 2
seen = "hd12 hd13, hd21 hd22, hd31 hd32: eleven copies with one value changed"

[[evidence]]
kind = "game"
experiment = "E046-more-handling.md"
runs = 2
seen = "hv11 hv12, hv21 hv22: wheel mass, shift point and traction bias change the drive in both runs; gear ratios and low-speed traction loss don't"

[[evidence]]
kind = "game"
experiment = "E063-six-more-values.md"
runs = 2
seen = "hw11 hw12, hw21 hw22: engine inertia x 10 halves the speed after 3 s; roll centre height 0 makes the car lean 15 to 33 degrees in the circle; damping x 0.1 lets it pitch or roll far more while starting and braking; speed limiter 20 does nothing"

[[evidence]]
kind = "record"
source = "ViceHook 4ebd068 (0x000NULL, MIT): names 14 handling values that a script can change on a running car, and the gear ratios; they are names of the script's list, not of the fields in the file, only one hash (138d6563) is in both"
+++
| Change | Effect on the Vitello, two runs |
|---|---|
| mass x 2 | end of the 4.5 s sprint 27 / 25 m/s instead of 40; braking and cornering the same |
| torque x 0.5 | 24 / 25 m/s |
| drag x 40 | 23 / 22 m/s |
| steering lock x 0.5 | slow circle 9.5 m instead of 4.7 m |
| grip x 0.5 | full-throttle circle 20.5 m instead of 11.3 m, sideways 10.9 instead of 19.9 m/s2 |
| front-wheel drive | 0 to 10 m/s in 2.2 s, slower than stock; circle a little tighter |
| suspension raise 0.1 | body visibly higher, drives the same |
| centre of mass +0.71 m | rolls over in the circle |
| wheel mass x 10 (`39a50fe0`, 19 to 190 kg) | 36.5 instead of 40 m/s after 7 s, slower from the start |
| shift point 0.9 to 0.6 (`138d6563`) | 32 to 33 m/s after 7 s |
| traction bias 0.49 to 0.8 | spins on the spot under full lock and full gas; straight ahead the same |
| engine inertia x 10 (`fEngineInertia`, 0.12 to 1.2) | 10.5 instead of 20 m/s after 3 s, 29 instead of 39 at the end |
| roll centre height 0 (`fRollCentreHeightPercentage`, both axles) | leans 15 to 33 instead of 5 degrees in the circle, spins |
| damping x 0.1 (compression and rebound) | rocks far more at start and braking, uneven from run to run |
| springs x 2 (first three `SpringForceScales`) | perhaps half a degree less lean |
| speed limiter 20, downforce scale 4 | no effect up to 40 m/s straight; circle at most 1 % tighter |
| brake force / 3, gearbox speed x 0.5, gear ratios x 0.6, low-speed traction loss x 3, lower limit -0.3 | small or no effect here |

**For producers:** leave the traction bias near the donor's. Set the mass, then scale the torque by the same factor to keep the acceleration. Tune grip and steering lock by the two circles, then drag for the end speed. Views `sprint`, `circle`, `circleright`, `crawl` and `lab/measure.py` give the numbers.
