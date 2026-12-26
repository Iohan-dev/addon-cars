# How GTA VI vehicles work

Research notes and read-only tools for add-on vehicles, game build 1.0.2.1. They end in a production workflow that a person or an AI agent can follow alone, from an empty folder to a tested car: **[WORKFLOW.md](WORKFLOW.md)**. Each of its steps names the findings it rests on.

**Status:** the studies of [PLAN.md](PLAN.md) are done as far as they can be without new permissions; what stays open is in [OPEN.md](OPEN.md). The workflow has been tried with cars of boxes, not yet by an agent that knows nothing of this work.

## What is here

| Folder | Content |
|---|---|
| `WORKFLOW.md` | How to make a new vehicle, step by step |
| `RULES.md`, `TYPES.md`, `LIFE.md`, `OPEN.md` | What may change on a donor; other vehicle types; the life of a vehicle in the game; what nobody knows |
| `findings/` | One file per claim, with its evidence and what is still open. Overview: [findings/INDEX.md](findings/INDEX.md) |
| `experiments/` | Game experiments: question, prediction, the one change, result, limits |
| `tools/` | Readers for archives, vehicle files and metadata. They only read the game |
| `kit/` | Builds a test car and runs it in the game: registration mod, test mods, compiler patches, runner. Start with [kit/README.md](kit/README.md) |
| `checks/` | `check_findings.py` repeats every command; `check_public.py` keeps private data out of commits |

## Levels

| Level | Needed |
|---|---|
| **verified** | One change at a time in the game, next to an unchanged control, seen twice, larger than normal variation |
| **consistent** | The same in the files of every copied vehicle it applies to, or read directly in the game's code |
| **inferred** | Fits the evidence but was not tested this way. Every "why" starts here |
| **unknown** | An open question, with where we looked |

Findings entered from older notes stay at *inferred* until they are repeated, even where they are probably right.

## Set up

You need your own copy of the game, Rust, git and Python 3.11 or newer.

0. `kit/vfs-port/tools/lab/setup.sh` makes the patched Vehicle Forge clones, the Python environment and the game's reference data ([kit/README.md](kit/README.md)).
1. Copy `settings.example.toml` to `settings.toml` and fill in the paths.
2. `tools/setup.sh` builds the archive reader and installs the commit check; `tools/stock.py all` then copies the stock vehicles the findings use into your private folder.
3. `python3 checks/check_findings.py` repeats all commands. `python3 checks/test_checks.py` tests the checks.
4. `tools/ghidra.sh import` (once), then `tools/ghidra.sh decompile RVA...` for single functions.
5. Metadata: `tools/schema.py NAME` (any structure of the game), `tools/meta.py CAR` (type record, handling, catalog), `tools/layout.py CAR` (seats, doors, lids), `tools/model.py` (types, recipes, presets), `tools/compare.py` (add-on against donor), `tools/where.py --names CAR` (its metadata files).

## Rules

- No game files, models, textures, keys, saves or decompiled code in this repo. Findings describe formats in words and numbers.
- Game archives are never changed, and their signature check is never switched off. Experiments use copies under new names in a separate test profile with throwaway saves.
- Stock vehicles are never replaced.

## Credits

[Vehicle Forge](https://github.com/zexrox/vehicle-forge) (GPL-3.0; the archive reader uses its code), OpenRage (MIT; many record layouts, commit 5f5c0d5), [VISE](https://github.com/letilav0/VISE) (MIT; the registration route), PengVIn (the Linux host).

Read as references for facts, no code taken: [PROJECT-OASIS](https://github.com/zzXTion/PROJECT-OASIS) (PolyForm Noncommercial 1.0.0; lamp stations, brake numbers, names of handling fields), [VIStancer](https://github.com/Bepsiii/VIStancer) (MIT; wheel object), [bumper-stickers](https://github.com/DarthPotato/bumper-stickers) (MIT) and its author's gta6-mod-research notes (CC BY 4.0; parts, slots, owned cars), [realistic-trunks](https://github.com/Tokochev23/realistic-trunks) (MIT; the trunk size field), [Back-Seat-Bags](https://github.com/ZBGC/Back-Seat-Bags) (where bags can go), [vicerpf](https://github.com/0x000NULL/vicerpf) (MIT; converting GTA V cars), [PandaMart](https://github.com/Leering/PandaMart) (MIT; how a car without a price gets one), [Vice City Studio](https://github.com/DVS-code/Vice-City-Studio) (moved lamps, plates and seats that jump back after a crash).

Licence: GPL-3.0.
