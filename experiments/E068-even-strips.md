# E068: why do the light strips still look like a string of bulbs?

26 December 2026, build 1.0.2.1. The user drove the Furai with the strips of E058: "it still is the Christmas lights", and "the light strips are not continuous, some spots in the middle are darker". A picture by day shows seven white dots in each headlamp and light and dark spots along the lines round the nose.

**E058 e was judged wrongly.** "No separate dots" was read from pictures taken from 4 to 5 m. One of them (`lp1a`, view `beam`) shows the dashes when enlarged. All pictures for lamps are now also taken from 2 m (views `lampnear`, `beamnear`, `stripnear`, `tailnear`).

## Measured before the runs, in the files

| Car | Strip | Distance of its glow points |
|---|---|---|
| Vitello, Thrax, Emerus | day lights, rear lights, indicators | 10 mm, median and mostly the largest too |
| Itali RSX | rear lights, rear indicators | 10 mm |
| Furai | lines round the nose | 27 to 31 mm |
| Furai | side strips | 106 to 119 mm |
| Furai | rear bars, brake lines | 18 to 26 mm |

High beam: on the stock cars 4 or 7 bulbs, each point 3 to 10 mm from a small glowing surface of the lamp. On the Furai 7 points spread over the lens, with no surface on the lamp's joint.

## Guesses, most likely first

1. **Distance of the points.** The lens takes its brightness from the points next to its place on the row, so 30 mm apart gives a dash every 30 mm. If so: with 10 mm the brightness along a strip varies no more than on the Thrax.
2. **High beam without a surface:** the seven dots are the bare points. If so: they go when the lamp has a surface of its own and fewer points.
3. **Flat pieces of the lens,** 4 cm long. If so: spots stay every 4 cm after cure 1, at the edges of the pieces.

## Limits, written before the first run

Views from 2 m, by day and at 22:00, the stock Thrax beside it (strips in front and behind). `tools/lab/evenness.py` of the kit follows a strip in the picture and gives the variation of brightness over less than 12 cm, as a share of the brightness (mean over a band of 15 pixels across the strip: the brightest pixel alone is white everywhere at night). Settled on `hl0n` and `hl0d`, before any change to the car.

| Step | Passed (both runs, day and night) | Failed |
|---|---|---|
| fault shown (`hl0d`, `hl0n`) | dots and dashes visible on the Furai, not on the Thrax | the pictures don't show it: other views first |
| strips, 10 mm | variation at most that of the Thrax's strip plus a fifth | more, or a strip goes dark |
| high beam | no separate dots in the headlamp, high beam still brighter than low beam | dots, or no difference between high and low beam |
| other lamps | brake, indicator, reversing lamps as before | one stops working |

## Runs

**Fault shown** (`hl0n` at 22:00, `hl0d` by day; the Furai as played, the Thrax beside it). In the pictures the Furai's nose lines have bright spots at even distances, and with high beam the headlamp is dark with seven white dots; both don't appear on the Thrax, whose strip and lamps are filled evenly.

| Variation along the front strips | night | day |
|---|---|---|
| Furai, left side, close (`lampnear`) | 8.4 and 9.8 % | 11.7 and 13.8 % |
| Furai, whole nose (`stripnear`) | 5.1 to 11.9 % | 10.9 to 13.0 % |
| stock Thrax (`lampnear`) | 4.4 % | 5.6 % |

So the limit for the strips is 5.3 % at night and 6.7 % by day.

One change at a time on a test copy, each step holds the ones before it. Views `lampnear`, `stripnear`, `tailnear`, `beamnear`, the Thrax beside it.

| Step | Runs | Change | Upper / lower nose line, `lampnear`, night | by day | Pictures |
|---|---|---|---|---|---|
| S1 | `hl1n`, `hl1d` | a point every 10 mm (2,089 points in all, list of 3,000 rows) | 8.1 / 13.2 % | 11.0 / 8.1 % | the even row of bright spots is gone; one gap is left in the lower line |
| S2 | `hl2n`, `hl2d` | high and low beam share the headlamp lens: front half high, rear half low, one point each | 4.3 / 8.3 % | 8.5 / 8.6 % | the headlamp is filled, no dots, night and day |
| S3 | `hl3n`, `hl3d` | plain pictures in place of the mod's lens picture | 4.4 / 8.4 % | 8.7 / 8.9 % | no difference; **guess wrong, taken back** |
| S4 | `hl4n`, `hl4d` | the piece of the indicator line in front of the lower line glows with it | 4.4 / 8.1 % | 8.8 / 8.8 % | gap still there: only one row of corners lies on it, the triangles beside it are 27 mm long |
| S5 | `hl6d` | the stock pattern on every lens corner: one picture place, one colour value | (day only) | see S6 | the lines are evenly white by day; the gap stays |
| S6 | `hl7n`, `hl7d`, `hl8n`, `hl8d` | the indicator line drawn back where it crosses the lower line | 4.9 / 8.5 % both runs | 8.5 / 9.6 % both runs | no change at the gap |
| S7 | `hl9n` | the indicator line drawn back over a longer piece, 5 cm to each side in full | 5.0 / 8.5 % | not run | gap unchanged: **failed** |
| S8 | `hlbn`, `hlbd`, `hlcn`, `hlcd` | the lower line itself 14 mm out where the lines cross, fading over 13 cm | 5.5 / 7.9 %, 7.9 / 10.8 % | 8.3 / 10.9 %, 8.9 / 9.3 % | headlamp filled, lines closed by day; at night a gap of about 1.5 cm is left in the lower line, half of before |

**High beam:** the stock Vitello itself shows seven bare dots and a dark low beam with high beam on (`hl2n`); the Furai had inherited that. On the Thrax each point has its surface. So the seven dots are how this donor is built, not a fault of the lamp step.

**The gap in the lower line, first explanation (wrong).** The middle line, the indicator, passes 23 mm in front of the lower one there and is dark; S4, S6 and S7 were built on that and none closed the gap.

**The gap, measured.** Rays from the camera's place to the lit line (four viewpoints, the car as built): over about 3 cm the lit line lies 3 to 6 mm *behind* the dark backing of the indicator lamp, a piece of the bodyshell, not behind the indicator itself. 14 of 47 small faces of the line are hidden at that spot. With the line lifted by 14 mm there (S8) it is 2 of 47.

**Limit of three tries passed.** S4, S6 and S7 were three cures for this one gap. S8 is a fourth; it was made only because the cause had now been measured and the cure could be checked in the file before a game run. If S8 fails, the gap stays and is told to the user.

**Spots by day:** on every stock lamp of this shader all corners of a lens have the same picture coordinates (Emerus day light 0.32 / 0.43) and the same colour value (0, 128, 128, 63). The Furai's spread over eight repeats of the picture. S5 writes the stock pattern to every lens corner (`edits.py lenses`).

**Other lamps** (`hl5n`, `hl5r` on S4, view order `stop,brake,blinkrear`): tail bars even, brake lines light when braking, the left indicators flash amber in front and behind as on the stock car. The number plate lamp stays dark (known, no surface of its own).

**Why S8 leaves a rest.** Drawn from the built file with the view's own camera, pixel by pixel (first surface on each ray), the crossing looks exactly as in the picture of the game: the indicator line still passes in front of the lower line for about 1.5 cm. In the same drawing the line is closed when it comes out by 26 mm instead of 14 (20 mm: still a sliver open). Not built: that would be a fifth try. The rear left indicator has two gaps of the same kind where it crosses the tail bars.

**The two S8 night runs differ** in the close view because the lamp's glare was still fading in when the picture was taken; the Thrax beside it and the view of the whole nose agree within 0.7 %.

**After a crash** (`kr1`, `kr2`, 90 km/h against a container, S8): the nose bends and its lines bend with it, tail bars, brake lines, left indicator and number plate stay in place and work, the seat moves by 1 to 2 cm (Vice City Studio's fault of lamps and seats jumping back doesn't occur here).

**Far-away file of the played Furai:** 12,091 vertices, below the 15,000 that vicerpf names for the largest stock cars; 13 stock cars measured here have 3,023 to 4,157.

## Verdict

| Step | By the limits above |
|---|---|
| high beam and headlamp | **passed:** no dots, filled, day and night; high beam brighter than low beam |
| strips, 10 mm | whole nose at night **passed** except the lower left line; close up the upper line is just over the limit (5.5 and 7.9 %, glare) and the lower line **failed** in every run (7.0 to 10.8 %, limit 5.3), because of the gap at the crossing. By day the numbers fail too (7.4 to 10.9 %, limit 6.7), though the pictures show closed lines: the dark lens in daylight is as bright as what lies around it |
| other lamps | **passed** in front and behind; the plate lamp stays dark as before |

Much better than the Furai as played (8.4 to 13.8 %, dots everywhere), but not passed, so it isn't installed. The user decides between S8 as it is and one more try.
