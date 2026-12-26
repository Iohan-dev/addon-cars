> History: written on 21 to 23 December 2026, before most of the work. What holds today is in [README.md](../README.md) and [OPEN.md](../OPEN.md).

# Can PengVIn load an extra car without losing a stock one?

[Project plan](../docs/plan.md) · [Vehicle acceptance checklist](../docs/car-brief.md)

**Decision for step 2 — hold the combined loader.** Uno-VI and s21carloader cannot do this together as shipped. PengVIn has useful support for loading mods and requesting vehicles. The missing proof is that the game can accept a new vehicle definition and all its resources under a new ID on Linux with archive verification intact. No supported registration interface for that operation turned up in the reviewed versions.

This is a source review and local catalog comparison for GTA VI build 1.0.2.1. It covers PengVIn `69a3110e9723`, [Uno-VI 0.1.0](https://github.com/PedroRBC/Uno-VI/blob/c7a52958ac997ba592a0b361bda30d0b2f735ee9/mod.toml) and [s21carloader 1.3](https://github.com/Parricidium/s21carloader/blob/2dae9bae3946dcfae1b30593dd41cd356219feb8/README.md). The original loader investigation was read-only.

## Phoenix GT follow-up

The installed PengVIn revision f65a317af101 has the same `crates/pengvin-mod` tree as the first revision above. I rebuilt the [optional diagnostic](../cars/phoenix-gt/README.md#optional-pengvin-model-audit) against it and rechecked the GT candidate against 329 names using the current SDK and the VISE catalog at mod-browser revision `f3ec0e14786e`. No lookup collisions were found. These are local build and catalog checks. No mod was installed and no game session was run.

The two [Vehicle Forge source projects](../cars/phoenix-gt/README.md#vehicle-forge-source-projects) prove the GT body, wheels, panels and lamp roles can be read by the [editor's source tools](https://github.com/zexrox/vehicle-forge/blob/2d09ff39665414dedea75c18e930fa076dc19f77/studio/project.py#L200-L332). The [upstream preview](https://github.com/zexrox/vehicle-forge/tree/2d09ff39665414dedea75c18e930fa076dc19f77) targets Windows x64. The installed Linux VISE port still lists the vehicle index and startup filesystem interface as unavailable. Opening a source archive does not establish that PengVIn can register it. The step 2 decision stands.

On 21 December 2026 the first live runs used an [isolated profile](../cars/phoenix-gt/README.md#isolated-in-game-control) on build 1.0.2.1. In baseline and control runs, 327 of the 329 catalog names were vehicles. `phoenix77gt`, `jetmax` and `annihilator` were absent. The stock Phoenix was requested, streamed and acknowledged through PengVIn's spawn event. This completes step 2 of the [decisive test](#smallest-decisive-test-for-a-future-development-phase) for the sampled vehicles. Step 1, a supported registration path, is still missing.

## Upstream check, 21 December 2026

**Neither project offers vehicle registration on Linux yet. Upstream VISE now has a working registration method on Windows that keeps archive verification on. PengVIn's newest release adds the hooking tools a Linux port would need.**

| Source | Revision checked | Vehicle registration |
|---|---|---|
| PengVIn unstable | `23f454b` (installed: `f65a317`) | None. The mod API grew about 11,500 lines: detour chains, code patches with title threads stopped, the title's original bytes, saves, sessions and a file-watcher `on_object` callback. There is still no vehicle or archive-entry API. |
| PengVIn's VISE port | 0.9.1 (upstream is 0.9.5) | Not ported. Its README lists the Vehicle Forge index as unavailable. The startup filesystem callback is never called because "PengVIn gives mods no filesystem-init moment". |
| [Upstream VISE](https://github.com/letilav0/VISE/blob/9e52e7e687/docs/vehicle-addons.md) | `9e52e7e687` | Yes, on **Windows x64 build 1.0.2.1 only**. `vise-vfs` hooks `strPackfileManager::RegisterStreamingFile` and `fiCollection::GetCollection` in memory and binds loose resources at `common:/sdk_addons/`. It accepts only complete sets (`.zft`, `_hi.zft`, `_mid.zft`, `_vehicleinfostr.zmt`, optional `_handlinginfo.zmt`) and fills only empty streaming slots. It does not patch archives or disable signature checks. The validated reference car is Forge Kestrel (`0xb9b296cd940e3afe`). The docs state that Linux hosts skip this probe. |

**What this changes.** There is now a reproducible registration method that meets the verification rule. Its only gap is the platform. PengVIn's new pre-boot detours could host an equivalent mod: install the same two hooks before game threads start, then register the GT's compiled set. VISE is MIT-licensed, and its addresses are documented in `docs/re-deep/rage9-fidevice-vfs-1.0.2.1.md`.

**Still needed before step 2 can pass.** First, Vehicle Forge must compile the GT into native `.zft`/`.zmt` files. That step runs only on Windows and needs a prepared game catalog. Second, the port must reproduce Forge Kestrel on Linux before any GT test. Third, run the isolated one-car test with `tools/registration.py` and require `phoenix77gt` to change from absent to vehicle.

## Which parts fit?

| Question | Evidence | Consequence |
|---|---|---|
| Can a Linux mod start early? | PengVIn startup loads native mods before game threads run on normal launches. Downtown and flight benchmarks skip them. | Early initialization is available. The point at which the game accepts additional vehicle definitions remains unverified. |
| Does Uno-VI create an identity? | Its [watcher](https://github.com/PedroRBC/Uno-VI/blob/c7a52958ac997ba592a0b361bda30d0b2f735ee9/src/lib.rs#L299-L379) handles matching DirectStorage requests. [Delivery](https://github.com/PedroRBC/Uno-VI/blob/c7a52958ac997ba592a0b361bda30d0b2f735ee9/src/lib.rs#L683-L698) uses the [existing Blista ID](https://github.com/PedroRBC/Uno-VI/blob/c7a52958ac997ba592a0b361bda30d0b2f735ee9/src/lib.rs#L14-L15). | Every Uno uses an existing vehicle identity. Its body, paint and doors can work without adding any model to the game. |
| Can it consume s21 packages directly? | The [s21 builder](https://github.com/Parricidium/s21carloader/blob/2dae9bae3946dcfae1b30593dd41cd356219feb8/src/builder/src/main.rs#L352-L449) combines new records with shared vehicle lists and produces archive patches. [Uno-VI](https://github.com/PedroRBC/Uno-VI/blob/c7a52958ac997ba592a0b361bda30d0b2f735ee9/src/lib.rs#L405-L437) expects its own pack or manifest. PengVIn loads Linux libraries. | Different formats, runtime platforms and responsibilities. There is no direct handoff between the two projects. |
| Is file access sufficient? | PengVIn’s SDK exposes watchers and file overrides. The [s21 loader overview](https://github.com/Parricidium/s21carloader/blob/2dae9bae3946dcfae1b30593dd41cd356219feb8/src/loader/s21carloader.c#L1-L9) says some patches require disabling signature verification. | The projects do not establish an integrity-preserving way to admit new entries. Exclude any path requiring disabled verification. |
| Will the spawner accept a new ID? | The parser accepts a 64-bit key. The event queue forwards it to the game creation request. | The parser does not enforce the SDK’s stock list. The game still decides whether it recognizes the vehicle. A queued request is insufficient evidence. |

### Why the file watcher alone falls short

PengVIn distinguishes ordinary file reads from DirectStorage requests. Source and destination sizes can differ, and a watcher can see decoded output. Uno-VI handles just one of these paths. The ability to supply a requested body says nothing about whether the engine will discover a new name and request its body in the first place.

The installed VISE port also lacks the startup filesystem callback and Vehicle Forge index used by [upstream VISE](https://github.com/letilav0/VISE/blob/main/docs/vehicle-addons.md). Treat the PengVIn watcher and the VISE startup interface as separate capabilities.

## Local catalog comparison

I compared the [three published s21 examples](https://github.com/Parricidium/s21carloader/blob/2dae9bae3946dcfae1b30593dd41cd356219feb8/README.md#cars--voitures) with the PengVIn SDK and cached VISE menu. All 327 SDK model names and IDs agree with VISE. VISE also lists `annihilator` and `jetmax`, giving 329 unique models across both sources.

| Example | Published model ID | Name, full ID or low 32 bits collide with those 329? | Listed in either local store? |
|---|---|---|---|
| `205evo2` | `0xC096617F4AA27449` | No | No |
| `deltas4` | `0x1F9A11715763C3BA` | No | No |
| `golfgti` | `0xFDD573AB679C0CC6` | No | No |

Store checks covered 147 model names in PandaMart’s vehicle table and 155 in Palmshift’s installed script. The Phoenix appeared in both stores and the Blista in Palmshift, as expected. These lists are static snapshots. A free name does not prove registration, inventory eligibility or the absence of collisions elsewhere.

## Smallest decisive test for a future development phase

1. **Require a supported registration path first.** Obtain documentation or a reproducible PengVIn example that accepts an independently authored vehicle with normal verification enabled. A replacement, a Windows demonstration or an extra menu row cannot pass this step. Without it, keep the prototype on hold.
2. **Establish a baseline.** On a disposable story profile, record the runtime model list and stock resource assignments where available. Verify the Phoenix and Blista load correctly and the proposed test ID is absent. Leave traffic, shops, saves and replacement mods out of the test.
3. **Enable one original test car.** Require the full original set plus exactly one new model. Compare IDs and resource assignments, including handling, against baseline. Check the test car, its closest stock reference and an unrelated stock car side by side. Verify each entity’s actual model ID, body, controls and independent behavior.
4. **Repeat after streaming and restart.** Drive away and return, then repeat on a second cold start. Disable the unowned test package and confirm the baseline returns. Missing stock entries, changed stock bodies or a donor alias fail the test. If the complete stock comparison is unavailable, report only the sampled vehicles as verified.
5. **Scale only after that passes.** Test two packages alone and together, then turn one off. Expect exactly the enabled additions, independent of load order. Resume workshop, purchase, save and traffic tests separately.
