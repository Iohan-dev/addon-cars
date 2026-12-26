# Investigation: how a GTA VI vehicle works, and why

## Context

The goal is a vehicle production pipeline that any AI agent can follow alone. Today we can port one car (the Furai on the Vitello),
but much of it was found by fixing faults one at a time. We know *that* many things work, not always *why*, and whole systems
(sound, workshop, buying, traffic) have not been looked at. Yesterday's helper scripts and evidence sat in `/tmp` and were lost at reboot.

This plan covers the **investigation only**. It produces checked findings. The workflow is written afterwards, from those findings, in its own plan.

**Decisions of the project owner**

| Topic | Decision |
|---|---|
| Subject | Vitello taken apart fully; findings checked on Phoenix, Deviant, Schafter3, Itali RSX, Thrax and Emerus; Furai as test car |
| Future vehicles | Ports, original Blender models, four-door and other bodies, motorcycles, trucks |
| Extra stock models | `asterope2` (sedan), `granger3600lx` (SUV), `yosemite1500` (pickup), `rumpo` (van), `sanchez` (motorcycle), `mule` (truck) |
| Extra systems | Sound and effects, workshop, buying/garage/saving, traffic and NPCs |
| Tools | Ghidra in its own folder; local commits; separate folder that can be published later |
| Final proof | One fresh Claude agent builds a new vehicle from the workflow alone |

**Changed by the project owner on 23 December, after phase 1**

- The reviews between the studies are dropped: all work that needs no answer is finished first, then questions are asked together.
- The workflow is derived right after the evidence review, without a second plan. An agent in an empty workspace, without this conversation and
  without the original model of any car, must be able to make a new, working vehicle from it.
- No finished vehicle is built now. So the final proof by a fresh agent stays open and is a task for later.
- Every discovery, failed experiment, technical decision and open question is written down as it happens: `findings/`, `experiments/`,
  `DECISIONS.md` and `OPEN.md`.
- One fault was fixed outside the "only observe" rule, on request: the crash after an add-on is unloaded (LOA-005).

## Rules

- All hard rules in `CONTEXT.md` stay: no signature bypass, no archive patching, no replaced stock cars, isolated profile and scratch saves only.
- The only approved in-memory override is the vehicle metadata entry in `packs.rpf`. If sound, workshop or traffic data needs another one, **I stop and ask**.
- Game runs on workspace 10 without focus, at the airport apron; dry run first. `furai.blend` is never written.
- Stock data and the Furai mod stay private in `~/.cache/donors` and `vfs-port/build`. Nothing is pushed or posted.
- I only observe and experiment. Faults found on the way go on `FURAI-CHECKLIST.md`; they are not fixed here.

## How a finding is made

One file per finding in `findings/`, with: ID, claim, evidence (file, hash, offset or picture), command to reproduce it, expected result,
vehicles checked, what it depends on, what it affects, and what remains unknown.

| Level | Needed |
|---|---|
| **Verified** | One-variable experiment in game against a control, seen twice, larger than normal variation |
| **Consistent** | Same in the files of all copied vehicles it applies to, or read directly in the game code |
| **Inferred** | Fits the evidence, not tested. Every "why" starts here |
| **Unknown** | Question written down, with where I looked |

- A "why" moves above *Inferred* only with two independent signs: how it varies between vehicles, which code reads it, or what breaks without it.
- Each experiment states its prediction first. A wrong prediction is recorded too.
- The control is the **unmodified Vitello copy under a new name** (`tools/donors/copycar.py`, `stagecopy.py`). Experiments change one thing on that copy.
  The Furai is used second, to see whether the finding holds for a foreign body.
- After three failed attempts on one question: mark it unknown, move on, and list it at the next review.

## Phase 0. Foundations

1. **Private repo:** `.gitignore` first (build output, game data, mod files, `furai.blend`, downloads), then the first local commit on branch `research`.
2. **Public folder:** `vehicle-research/`, its own git repo, ignored by the private one, so private history can never leak.
   - Contents: findings, experiment descriptions, readers and test tools, later the workflow. The vehicle format is described; no game files, model dumps, keys or mod files.
   - Licence GPL-3.0, because `rtread` builds on Vehicle Forge code. Third-party sources credited.
   - Personal paths replaced by settings (`GAME_DIR`, `DONOR_DIR`, ...). Commits use a neutral name and address; you choose the public one before publishing.
   - `check_public.py` stops a commit that contains personal paths, email addresses, binaries or files from the private folders.
3. **Recover the lost helpers** (`build.sh`, `use.sh`, `go.sh`, `tests.sh`, `callers.py`, `legs.py`, `env.sh`) from the session log into `vfs-port/tools/lab/`. No tool may
   depend on `/tmp` any more; `donors/{info,facts}.py` still do.
4. **Free disk space:** save file hashes and the log lines and pictures our notes rely on, then delete the `mods` and `logs` subfolders inside `vfs-port/build/stage*`
   (about 37 GB). Kept: the latest acceptance runs, all `views` and `saves-after`, every `play-*` folder. New runs clean up their own `mods` copy afterwards.
5. **Ghidra** in `~/.local/opt/ghidra`, download checked against its published hash. Java 27 is already installed; a separate JDK 25 is added only if Ghidra refuses it.
   The game file (120 MB) is imported once; long analysis runs in the background. If REA needs a restart to see Ghidra, I tell you.
6. **Measure normal variation:** run the control against itself three times. Record spread for joint angles, dents, speeds and engine health.
7. **Findings tools:** `check_findings.py` checks the format and reruns every static command. Existing knowledge from `CONTEXT.md`, `vfs-port/forge-linux/notes/` and
   `FURAI-CHECKLIST.md` is entered as findings, at the level its evidence supports today.
8. **Documents:** `README.md` still forbids real-car ports and calls Linux registration unproven. Correct both.

**Done when**
- [x] A fresh clone of the private repo plus the game folder can build and run the control car — 23 Dec: `lab/setup.sh`, `lab/control.sh`; the set is byte-identical to the one that runs. The Forge workspace with prepared game data stays outside the repo
- [x] Recovered helpers reproduce known numbers (Furai cover -0.506 rad; trunk 0.882, Vitello 0.867) — `furaia2`, see E004
- [x] `check_public.py` rejects a planted personal path, an email address and a model file — `checks/test_checks.py`
- [x] Ghidra finds a function we already know (text lookup caller `0x00C3F5D0`) — used since for the pointer fix-up (E002)
- [x] Normal variation recorded; at least 60 GB free — E004. Disk: 56 GB free at first, 108 GB at the end of the investigation
- [x] Every old claim entered, with those lacking evidence marked — findings/INDEX.md

## Phase 1. Full anatomy of the Vitello

Everything that belongs to one car, down to the byte.

1. **Inventory:** each file, metadata row, text label, texture and archive entry that names or serves the Vitello, using `tools/donors/{xref,rows,catalog,links,facts}.py`.
2. **Byte map** of `vitello.zft`, `_mid`, `_hi` and the ray-tracing file: each range is *known*, *structure known* or *unknown*. Priority is the undocumented
   root blocks `0x20, 0x28, 0x38, 0xe8, 0xf0, 0x140, 0x190, 0x1e0`.
3. **Joint list:** purpose, parent, limits and users of all 329 joints. 176 exist in all seven cars, so what is shared and what is optional can be separated.
4. **Detail levels:** what each level contains and at which distance it changes.
5. **Metadata:** each field of the vehicle info, family, layout, handling, wheel table and component catalog: meaning, range across cars, and who reads it.
6. Cross-check on the six other cars. A field's meaning must explain its values in all seven.

**Done when**
- [x] Byte map covers 100% of all four files, with unknown ranges listed by size — ANA-001; the ray-tracing files are LAM-005
- [x] A copy taken apart and rebuilt from the map is byte-identical, or each difference is explained — ANA-002; shuffled copies also run in game (E002, E006)
- [x] Every root block has a finding, even if it says "unknown, searched here" — ANA-003
- [x] Joint and metadata tables complete for all seven cars — `tables/joints.tsv`, `tables/fields.tsv`; many handling values have no name yet
- [x] **Review with you:** what we now know, and the largest gaps — `reviews/phase-1.md`, 23 Dec

## Phase 2. One study per system

Each study answers: what parts it has, which data drives them, which code reads that data, what breaks without it, why it is probably built this way,
and what it needs from other systems. The order follows dependency.

| # | System | Main open questions | First experiment |
|---|---|---|---|
| 1 | Loading and registration | What must exist before a car can spawn? Why the unexplained stage 4 crash? | Leave out one registration record at a time |
| 2 | Skeleton and body parts | Which joints are required? What makes a part separate? | Remove one optional joint group per build |
| 3 | Collision and mass | What shapes are needed, how do they affect handling? | Change only shape, then only mass |
| 4 | Wheels and suspension | Why don't custom rims turn? What do the other 5 wheel numbers do? | Change one wheel number; swap only the rim mesh |
| 5 | Handling and drivetrain | Effect of each value; why Forge differs from stock | One value at a time, timed runs on the apron |
| 6 | Doors, lids, storage | Latch strength, limits, prompts, loot | Vary latch and limit; take and store an item |
| 7 | Seats, entry, camera, hands | What places the feet? What fixes the passenger clipping? | Swap one layout or animation set at a time |
| 8 | Materials, paint, textures | Which shader and settings per surface; dirt, wetness, wear | Swap one material on one panel |
| 9 | Glass | Tint, cracking, breaking | Same hit on stock and foreign glass |
| 10 | Lamps and light | Night strips, reflections, ray-tracing file | Remove the ray-tracing file; change one lamp |
| 11 | Damage | Loose bumpers and panels, engine wear, fire | Same crash, one part's damage record changed |
| 12 | Instruments and gadgets | Fuel gauge, dials, Advanced Tracker | Change the linked record only |
| 13 | Sound and effects | How engine, horn, exhaust and tyre sounds are assigned | Give the copy another stock car's sound link |
| 14 | Workshop | How kits, parts, colours and stats belong to a car | Fit one part on the copy and compare with stock |
| 15 | Buying, garage, saving | What identity a bought add-on needs; what happens if the mod is removed | Buy, modify, save, reload on a scratch save |
| 16 | Traffic and NPCs | Who chooses traffic cars; can an NPC drive ours | NPC driver on the apron, then traffic selection |

Method per study: read the data in all cars, form three to five ranked hypotheses, look up the code that reads it (Ghidra/REA), then test in game.
Tools: `run.py`, `go.sh` paired runs, the views in `phoenix77gt/drive/views.rs`, `handling_map.py`, `partmap.py`, `lab.py`, `store-integration.md` for study 15.
New views are added where none exists (sound, workshop, garage, NPC driver). Pictures are always checked beside stock.
Sound can't be judged from pictures: I record which sound records load and, if possible, capture audio; you make the listening check.

**Done when, for each study**
- [x] Every main question answered, partly answered or unknown, with finding IDs — `reviews/studies.md`
- [ ] At least one one-variable experiment in game, with control, seen twice — done for 13 of 16; not for sound (needs a listener), buying (needs its own item) and traffic (outside the permitted entry)
- [x] Checked on all seven cars, exceptions explained — files: the vehicles in the head of each finding; game: mostly the Vitello, `reviews/studies.md`
- [x] Checked on the Furai where it has that system — or on a car of boxes
- [x] Links to other systems recorded — `MAP.md`
- [x] `packs.rpf` unchanged; tests show no failures beyond the 8 known ones — every run
- [x] Findings committed; publishable part copied to `vehicle-research/` — 23 Dec

~~Review with you after studies 1 and 2, and again after study 12.~~ Dropped on 23 December.

## Phase 3. Other vehicle types

1. Copy the six approved models read-only with `find.py`, `fetch.py` and `decode.py`.
2. Compare with the seven cars: joints, collision, seats and entry, wheels, damage, detail levels, metadata, sound and workshop links.
3. Mark every earlier finding as **general**, **cars only** or **this type only**.
4. Spawn an unmodified copy of each type under a new name. This shows whether our loading path works beyond sports cars.
5. Study what is new: four doors and back seats, front engine, load bed, sliding or rear doors, rider pose and leaning, dual wheels and separate cab.

**Done when**
- [x] All thirteen vehicles in one comparison table — `tables/types.tsv`, `tables/joints.tsv`
- [x] Each finding has its scope — 23 Dec, widened where the six other types were checked
- [x] Six copies spawned, entered and driven, or the blocker recorded — E013, two runs each
- [x] For each type: what a producer must do differently, by finding ID — `TYPES.md`

## Phase 4. How it all works together

1. **Dependency map:** built from the "depends on" and "affects" fields, not from memory.
2. **Life of a vehicle:** from archive entry through spawn, entry, driving, damage, saving and removal.
3. **Test the map:** choose five links that matter most, predict what a change does elsewhere, then run it. For example: moving the seat affects camera, hands and exit.
4. **Foreign bodies:** list what may change freely, what must follow a rule, and what must stay from the donor. Compare port and from-scratch routes.
5. **Checks:** for each rule, how a producer could test it automatically before starting the game.

**Done when**
- [x] Every system is on the map, and every arrow has a finding ID — `MAP.md`
- [x] Five predictions tested; at least four correct, and each miss investigated — E028: four right, one right except for the feet
- [x] The Furai's known faults are all explained by the map, or named as gaps — `reviews/test-car-faults.md`: 26 rows, two of them gaps as a whole (Advanced Tracker, hull data)

## Phase 5. Gate, then the workflow

The workflow may be started only if:
- [x] `check_findings.py` passes from a clean clone — 23 Dec, 62 commands, 0 problems; repeated at the end: 80 commands, 0 problems
- [x] No step a producer needs rests only on an *Inferred* finding, unless marked as a risk — `reviews/evidence.md`
- [x] Unknowns are listed with their effect on production — `OPEN.md`, checked by `check_findings.py`
- [ ] You have reviewed the findings

Then I present a **separate plan** for the workflow. Each step in it must name its findings, its automatic check and its acceptance test
(`vehicle-brief.md` is the starting point). It is finished when a fresh Claude agent, given only the workflow and a new vehicle, delivers a working car.
Every place where that agent gets stuck is a fault in the workflow.

## Files

| Path | Change |
|---|---|
| `vehicle-research/` | New, separate repo: findings, experiments, tools, checks |
| `vfs-port/tools/lab/` | New: recovered helpers, experiment builder |
| `vfs-port/tools/donors/` | Extended: byte map, joint and metadata tables; no `/tmp` paths |
| `vfs-port/tools/run.py`, `phoenix77gt/drive/views.rs` | New views, clean-up after runs |
| `README.md`, `CONTEXT.md`, `.gitignore` | Corrected policy, progress log, private data excluded |

## Verification of the whole investigation

1. Clone both repos into an empty folder and run `check_findings.py`: all static findings reproduce. **Done:** 80 commands, 0 problems; control car and box cars built from the clone.
2. Repeat ten randomly chosen game experiments from their written description only. At least nine must give the recorded result; each miss lowers that finding's level. **Done:** ten of ten (E032).
3. Run `check_public.py` over the complete history of `vehicle-research/`. **Done:** nothing private found.
4. Drive the Furai and the control once more, to show that nothing we had has broken. **Done:** `rvfurai` (E032).

## Main risks

- **Data outside the approved override** (sound, workshop, traffic): those studies may end at reading, until you decide.
- **Size of the game file:** full decompilation may take too long or too much memory. Then I analyse only the functions we need.
- **Design intent can't be read from files.** The "why" answers stay marked as inferred unless the evidence supports more.
- **Game updates** can change offsets. Every finding names build 1.0.2.1.
