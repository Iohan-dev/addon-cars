# E072: does a foreign model reach the game without code written for it?

- **Question:** can a car model by somebody else become an add-on with `IMPORT.md` and `importcar.py` alone, with every decision in `map.toml`?
- **Cars:** the Furai again, from the original GTA V file (`mod.sh convert`), name `dyfurai2`; the Khronos sample model Car Concept (CC-BY 4.0; one driver's seat in the middle, two doors, a front lid), name `conceptcar1`. Donor of both: Vitello.
- **Then:** the Gemini worker with nothing but the published folder and the second model, steps 1 to 5, in its cage.

**Limits, written before the first game run:**

| | Passed (two runs per car, beside the donor) | Failed |
|---|---|---|
| in the game | both cars spawn, drive and open doors and lid; paint, glass and lamps right beside the donor; no exception | a part missing, a lamp dark that has a lens, a door turning into the car |
| the way | decisions only in `map.toml` | code for one car was needed |
| the worker | reaches a `body.glb` that `newcar.sh --check` takes without `FAIL`, without help | needs a fact that isn't in the folder, or a file outside |

Not asked: how good the cars look, engine sound, turning rims of their own.

## Results

**The worker, 26 December.** The Gemini worker got the published folder and the concept car's file, nothing else, and did steps 1 to 5 in 25 minutes: its own `map.toml`, a `body.glb`, `newcar.sh --check` without `FAIL`, all pictures looked at. No code written, no help asked. **Passed.** It read the tool's source in places where the guide was unclear.

Its findings, checked by hand, and what was changed:

| Found | Changed |
|---|---|
| its own sandbox stopped `bwrap` and writing | the guide says what these messages mean |
| `CHECK` lines sound as if they always came | reworded |
| `parts` and `heights` need `map.toml` first | said so, and the tool says it instead of an exception |
| "engine at the same end comes first" would have led to the Phoenix, 18.7 % outside its damage cage; the Vitello has 2.9 % | rule now only for lids that open; a front of one piece stays shut |
| a glowing screen under `keep` becomes black | said so |
| names of quarter windows, a driver in the middle | added |
| guesses: number plate, brakes and axles kept, black trim taken for paint, steering wheel badge left on the body, two side panes taken for a rear window | the tool guesses these right now; compared on both test cars |

Kept: the tool can't know which lid is a clamshell with lamps in it; the agent has to see it.

**First full build of the worker's car:** stopped by the compiler, after `--check` had passed. The worker had given the two rear side panes the Vitello's quarter windows, which is right; the compiler's last check knew only four panes of that car. `small-windows.patch` corrects the check, and the car then builds with 0 failed and 6 warnings. No file of the worker's was changed.

## Game runs

All beside the stock Vitello, `packs.rpf` unchanged, exit code 0, no exception in the log.

| Car | By day | At night | Getting in and out |
|---|---|---|---|
| `dyfurai2`, the Furai again | `fa1a`, `fa1b` | `fa2a`, `fa2b` | `fa1c`, `fa1d`, `fa3a`, `fa3b` |
| `conceptcar1`, my own map | `cc1a` | `cc2a` | |
| `conceptcar2`, the worker's map | `cw1`, `cw2` | `cw3`, `cw4` | `cw5`, `cw6` |

The second runs of my concept car (`cc1b`, `cc2b`) were left out on purpose, because the worker's version of the same car got all of its own.

| Seen | Furai again | Concept car (worker) |
|---|---|---|
| spawns, drives, name in the panel | yes | yes |
| paint, glass, cabin | right, takes the respray colour like the Vitello | right |
| lamps | nose lines closed, headlamp filled, tail, brake, left indicator work | head, tail, brake lamps and the left rear indicator work; the model has no indicators in front |
| doors | swing up at the roof like the original's | open to the front, clear of the wing |
| lids | engine cover opens with the wing on it | none, by the worker's decision (a front of one piece with the lamps in it). In `cc1a` my map opened the whole front |
| hands | above the small racing wheel | at the wheel |

**Fault found: a brown thing on the Furai's nose** (`fa1a` to `fa1d`), of changing size, once a white one. It isn't part of the model: the game lays things into the donor's luggage space also when no lid is there, and this nose is lower than the Vitello's (17 cm of room above the place). `newcar.sh --check` now measures that room and says `CHECK luggage`; the cure is one line `storage` in `map.toml`. With it (`fa3a`, `fa3b`) the nose is clean in every picture.

**Left as it is, written into the guide:** mirrored lettering on turned pieces, hands above a small wheel, the donor's plate screws without a plate.

**Not looked into:** in `cc1a` the game said "Engine damaged" while the car stood with its front open; in the four runs of the worker's version it didn't.

## Verdict

| Limit | |
|---|---|
| in the game | **passed** for both cars, two runs each: spawn, drive, doors, paint, glass, lamps. The concept car has no opening lid, by decision |
| the way | **passed**: every decision is in `map.toml`, no code for one car. Two faults of the tools were corrected on the way (quarter windows in the compiler's check, the luggage warning) |
| the worker | **passed**, steps 1 to 5 |

Two cars and one donor: other donors, saloons and models in one mesh haven't been tried through this door yet.
