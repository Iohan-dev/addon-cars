# Add-on cars for GTA VI: how they work and how to make one

Research notes, tools and test mods for vehicles in GTA VI story mode, game build 1.0.2.1, on Linux with PengVIn. An add-on car here is a **new** vehicle under its own name, beside the stock cars: it spawns, drives, crashes, breaks its windows, opens its doors, lights its lamps, takes a respray and shows its name. No stock car is replaced and no game archive is changed.

## Where to start

| You want to | Read |
|---|---|
| bring an existing model into the game (GTA V mod, .glb, .blend, .fbx, .obj) | [IMPORT.md](IMPORT.md). Agents start at [skills/import-car/SKILL.md](skills/import-car/SKILL.md) |
| add parts for the workshop and know what can go wrong with them | [IMPORT.md, chapter 7](IMPORT.md#7-workshop-parts) and [What can go wrong with parts](IMPORT.md#what-can-go-wrong-with-parts) |
| make a car | [WORKFLOW.md](WORKFLOW.md), from an empty folder to a tested car; set-up in [kit/README.md](kit/README.md) |
| know what may change on a donor car, and why | [RULES.md](RULES.md), [LIFE.md](LIFE.md), [TYPES.md](TYPES.md) |
| look up one fact | [findings/INDEX.md](findings/INDEX.md): one file per claim, with its evidence |
| know what doesn't work yet | [OPEN.md](OPEN.md) |
| see it done on a real body | [cars/furai](cars/furai/README.md): a finished port and its faults, causes and cures |
| see an original model | [cars/phoenix-gt](cars/phoenix-gt/README.md): the first car, with its model and scripts |
| know how the project got here | [HISTORY.md](HISTORY.md) |

## What is here

| Folder | Content |
|---|---|
| `findings/`, `experiments/`, `reviews/`, `tables/` | what was measured, how, and how sure it is. How to read them: [RESEARCH.md](RESEARCH.md) |
| `tools/` | readers and builders for vehicle files and metadata |
| `kit/` | registration mod, test mods, Vehicle Forge patches for Linux, test runner and lab |
| `cars/` | the two cars of this project |
| `docs/` | first plans and studies: car brief, shops, PengVIn. History, kept because they explain decisions |
| `checks/` | `check_findings.py` repeats the commands behind the findings; `check_public.py` keeps private data and game data out |

## State

| Works | Works with limits | Doesn't work yet |
|---|---|---|
| registration, name, driving, damage, glass, doors, lids, paint, stock textures, trunk, night lamps, a far shape of its own, dials in a new dashboard, sounds of any stock car; import of other people's models, tried with three cars; workshop parts with a shape, name and price of their own, whole after a crash; a race livery as an extra part; cars that are bought, stand in the garage of a test save and keep their parts; a card that puts the real car's figures beside the game's | the game's own liveries show on added cars and so do the workshop's stripes and windscreen stickers; the liveries are coarser close up than on stock cars; the game's workshop sells own parts only while the mods run; buying (works as a test call, there is no shop yet); street traffic (as often as each other model of its group; needs one more entry changed in memory); passenger's feet stay where the donor has them | new parts for stock cars, engine sounds of its own, rims of its own that surely turn, new bodies for motorcycles and lorries |

Tested on one computer, one game build and one host. Read a finding's level before you rely on it.

## Rules of this project

1. The game's archive signature check is never switched off or gone around, and no archive is changed. One metadata entry (`packs.rpf`, the vehicle table) is replaced in memory, with a hash check before; the traffic test replaces a second one (`data.rpf`) and is off by default; closing the game undoes it.
2. Stock vehicles are never replaced.
3. Tests run in a separate profile with throwaway saves. Offline story mode only.
4. **No game files, stock models, textures, keys, saves or decompiled code in this repository,** and no models by other people. Please keep it that way in pull requests: `tools/setup.sh` installs the check that refuses them.

You bring your own legally obtained copy of the game. This project isn't connected with Rockstar Games or Take-Two Interactive; names of the game and its cars belong to their owners.

## Licence and credits

GPL-3.0, see [LICENSE](LICENSE). Whose work this rests on: [CREDITS.md](CREDITS.md). Written with AI agents (Claude, Codex, Gemini) under a person who drove, listened, judged and decided.
