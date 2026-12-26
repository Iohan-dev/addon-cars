# E054: collision pieces, distance grids, and the donor's name in the handling file

24 December 2026, build 1.0.2.1, Vitello copies. Rows 20 (ANA-001, COL-004) and 18 (HAN-003).

| Set, runs | Car | Change | Question |
|---|---|---|---|
| `gd1`: `gd11`, `gd12` | `vitgdct` | none | control |
| | `vitgdnp` | the 19 collision meshes with a tree of cuts no longer point to it | what are the pieces for (COL-004)? |
| | `vitgdfr` | all 30 distance grids of the damage cage say "10 m away" | what are the grids for? |
| `hd1a`, `hd2a` | `vitctrl` with the donor's name in its handling file (`startup-control`) | | does it lose its own suspension geometry (HAN-003)? |
| `hd1b`, `hd2b` | the same car with its own name (`startup-ownname`) | | control |

Views of `gd1`: left, circle, crash, after, bump, doors. Of the handling runs: sprint, crawl, circle, circleright, with the way from the front hubs to the windscreen in the log. No stock Vitello is spawned in these runs, as that pair is known to crash the game (LOA-005).

**Predictions, written before the runs**

- Without the pieces nothing changes until parts tear; perhaps torn parts fall through the ground. With the grids "far away" the car dents less or not at all, since the grids tell a cell how near the hard shapes are.
- The donor's name changes nothing one can measure: the copied file holds the same geometry as the donor's, and the default is only used if no file of that name is loaded.

**Limits, written before the runs**

| | |
|---|---|
| A record matters | the game doesn't load the car, or the same visible difference from the control in both runs. Damage varies a lot (DAM-008), so only yes-or-no effects count: no dents at all, no part comes off, a part passes through the ground |
| It has no visible effect | everything in the pictures and the log within what the control shows, both runs |
| The name matters for driving | radius of the slow or fast circle differs by more than 5 %, or the mean way from hub to windscreen by more than 5 mm, both runs |
| It doesn't | all below that, both runs |

`gd11` counts for the circle only: its view "crash" hit nothing, all three cars kept full health. Written before the runs: `gd12` and `gd13` use `wear1` and `wear2` (25 m/s into the obstacle of E045) in its place; same limits.

## Results (`packs.rpf` unchanged)

**Pieces and grids: no visible effect.** `gd12`, `gd13`, four crashes per car. Both changed cars dented, tore open at the nose, lost one to five parts and burned, and nothing sank into the ground. The control lost one part each time and kept more health (0.51 to 0.58 against 0.00 to 0.92), but it was always the first car, before the obstacle had been pushed about, and equal crashes differ as much (E045). So only the yes-or-no answer counts. My prediction for the grids (fewer dents) was wrong, the one for the pieces right.

**The donor's name in the handling file:**

| | slow circle, m | fast left, m | fast right, m | hubs to windscreen, mm (fast left) |
|---|---|---|---|---|
| donor's name `hd1a` / `hd2a` | 4.86 / 5.14 | 13.52 / 13.53 | 13.91 / 13.66 | 1099.4, 1098.4 / 1099.3, 1098.7 |
| own name `hd1b` / `hd2b` | 4.89 / 5.18 | 14.94 / 13.57 | 13.56 / 13.62 | 1099.8, 1098.6 / 1099.6, 1098.5 |

**No effect that repeats.** One value of the first pair, the fast left circle, differs by 10 %; it was driven 1 m/s slower, and the second pair agrees within 0.3 %. The hubs agree within 0.7 mm. By the limits the name doesn't matter for driving; strictly, one of eight comparisons was over 5 %.
