# E004: how much do results differ when nothing is changed?

- **Question:** how large must an effect be before it counts?
- **Set-up:** the control car (unmodified Vitello copy with its own handling name) and the stock Vitello, three runs each: `lab/normal.sh NAME 3` in the project repo. Part A: drive a circle, then open both lids by prompt. Part B: three equal head-on crashes at about 25 m/s, repaired in between. `lab/measure.py` compares the runs.
- **Helper active:** the loader mod keeps both lids of the copy shut while it moves. The stock car has no such help, so lid angles in crashes can't be compared between the two.

| Measure | Copy: three runs | Stock: three runs | Largest spread |
|---|---|---|---|
| Nose trunk by prompt, degrees | 50.1, 50.1, 49.9 | 49.5, 49.7, 50.1 | 0.6 |
| Engine cover by prompt, degrees | 29.9, 30.0, 29.9 | 30.0, 30.0, 30.0 | 0.2 |
| Speed before the crash, m/s | 25.3, 25.3, 26.5 | 26.4, 25.3, 26.3 | 1.2 |
| Engine health after one crash (nine crashes) | 0.15 to 0.66 | 0.00 to 0.71 | 0.7 |
| Front bumper joint moved, cm (nine crashes) | 1.7 to 20.9 | 3.0 to 31.2 | 28 |
| Body shell moved, cm (nine crashes) | 1.3 to 8.5 | 2.1 to 11.9 | 10 |

- **Result:** lid angles and speeds repeat well. Damage does not: the same crash gives anything from a scratch to a dead engine.
- **Rule for later experiments:** a single crash proves nothing about strength. Use yes/no effects (a part comes off or not, an engine dies or not) over many crashes, or a gentler and better aimed hit.
- **Correction, same day:** the first version gave 48.8 degrees for one stock cover. An aeroplane taxiing over the apron had rammed the parked car. This happened to 8 of the 16 parked cars measured so far, once to both cars of a run. `measure.py` now drops every sample after such a hit and says so. The crash runs of part B were checked too: in none of their 30 crashes did the car move again after coming to rest.
- **Rule for later experiments:** never use a number from a parked car without checking that it stayed in place.
- **Place in the run matters, perhaps.** The first car of a run never lost its engine (0 of 21 crashes of the control, E004 and E006). Cars in the second or third place did: the stock car in 3 of 15 crashes, a shuffled car in 4 of 6. The third car, also shuffled, came close twice in 6. In 2 of the 12 crashes of the shuffled cars the car hit something before the wall, and pictures show a lorry at the place of impact. Traffic arrives with time. Before two cars are compared by damage, both must run in both places.
- **Known numbers reproduced** (`furaia2`): Furai cover -0.506 rad, trunk 0.882 rad.
