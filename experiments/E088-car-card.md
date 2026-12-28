# E088: a card for each car, real figures beside those in the game

28 December 2026, build 1.0.2.1.

- **Tool:** `tools/fidelity.py CARFOLDER --set SET --runs RUN...`. The real figures stand in the car's `real.toml`, each with its source and, where we differ, the reason. Sizes are measured on the finished files (`tyres.py`), acceleration, braking and turning circle on the runs with the views `sprint`, `stop` and `crawl`. The first version was written by the Codex worker; the real figures of the i8 and the Furai were collected by the Antigravity worker.
- **Turning circle:** the runs give the circle of the car's middle; the tool turns it into the kerb-to-kerb figure of the brochures with the real wheelbase and track.

| Passed | Failed |
|---|---|
| every figure measured or marked "not measured"; sizes within 2 %, driving within 10 %, or the reason stands beside it | a figure without a source or a run |

## Results

- **First finding (28 December): the i8 is 5 % shorter than the real car** (4,451 against 4,689 mm), 7 % narrower over the arches, 2 % lower. Reason: the importer fits every body to the donor's wheelbase (Vitello 2,701 mm, i8 2,800 mm), and the model itself is 2 % short and 4 % narrow. Moving the donor's axles instead worked for one test car (E028, `vitpwhb`); for a finished car that is untested.
- **Too quick, and why nobody saw it:** 3.7 and 3.2 s to 100 km/h in `ij1` and `ij2`, mean 3.4 s; the real one needs 4.4 s. E081 had passed the same runs with 4.6 and 4.2 s, because it counted from the start of the view. The car is held for its first second: the throttle comes 1.0 s later. So every "0 to 27.8 m/s" of E081 is one second too long, the Vitello's too.
- **Repair:** `fEngineTorqueMultiplier` 370 (475 x 3.42/4.4). Runs `tq1`, `tq2` with it, `tq3` with 340; everything else as in `startup-both`.
- `tq1` (370): **5.12 s**, too slow; the time doesn't follow the torque evenly. `tq2` and `tq3` were dropped. Between 475 (3.42 s) and 370 (5.12 s), even in 1/time, 4.4 s needs **405**. Runs `tq4`, `tq5`, same limit (mean 4.0 to 4.8 s).

| Passed | Failed |
|---|---|
| mean of two runs 4.0 to 4.8 s | outside; then one more step by the ratio |

- **`tq4`, `tq5` (405): 4.24 s on average, passed** (real 4.4 s). Turning circle 12.0 m (real 12.3 m).
- **Braking** needs longer runs (`br1`, `br2`, 14 s): 20.3 m against 36 to 38 m in the magazine test. That is the game: an unchanged copy of the Vitello stops in 22 to 26 m (`hd12`, `hd13`, `rv02`), a Thrax copy in 20. Left as it is.
- **Rear tyre:** the card showed 185 mm instead of the 205 mm noted before; now 215 mm as on the real car (E084).
- With this every line of both cards has a source and a run, or says "not measured", and each difference beyond the limit has its reason: **passed.**

**Furai** (`fu1`, `fu2`, set `startup-garage` for the sizes): length -1.8 %, wheelbase -3.2 %, width -4.5 %, height +9.7 % (4 cm of it the antenna), each with its reason; 0 to 100 km/h in 2.9 s, braking from 100 km/h in 24 m, turning circle 9.6 m. For driving nobody ever published a figure, and its sizes stand only on Wikipedia. Every line has a source or says "not measured": passed.

**Sources checked again (28 December).** The Antigravity worker could not open pages from its closed sandbox and said so; checked by search and by opening the pages. BMW's data sheet of April 2014 has all i8 sizes (its own text once says 1,715 instead of 1,721 mm for the rear track). The braking figure of 35.6 m could not be confirmed and was replaced: auto motor und sport lists 36.3 and 37.8 m.

## Distant models

- **Today** the farthest model is thinned by an 8 cm grid. **Idea** (Astra XO Modkit does so too): meshoptimizer's simplifier (MIT), at the same number of triangles.
- **Outside the game**, i8 without wheels, 349,923 triangles near, about 15,100 far; wrong area of the outline against the near model:

| View | Grid | Meshoptimizer |
|---|---|---|
| side | 1,240 cm² (3 %) | 162 cm² (0.4 %) |
| front | 326 cm² | 80 cm² |
| top | 516 cm² | 150 cm² |

- **In the game** (set `startup-i8far`, the i8 alone, compiler copy with `compiler/far_simplify.py`; control: the i8 of `startup-garage`), runs `fm1`, `fm2` with 22, 45 and 80 m:

| Passed, both runs | Failed |
|---|---|
| outline closer to the near model, frame rate not lower, dents and lamps as before, no exception | no visible gain, or anything breaks: the grid stays |

- **`fm1` against the control `fmc`: no gain, failed.** At 10, 22, 45 and 80 m the pictures are the same but for 14 to 20 single pixels: up to 80 m the game doesn't show the farthest file at all, and beyond that 1 cm of outline is far less than a pixel. The grid stays; `fm2` was dropped. For a car that reaches the triangle limit the method stays an idea.
