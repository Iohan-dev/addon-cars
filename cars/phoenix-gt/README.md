# 1977 Imponte Phoenix GT

**0.4.0 · Graphite preset, eight option slots and first in-game control · Offline single-player target**

![Club version of the GT, front three-quarter studio render](art/club.png)

[Club 3D model](../../cars/phoenix-gt/art/club.glb) · [Factory 3D model](../../cars/phoenix-gt/art/factory.glb) · [Graphite 3D model](../../cars/phoenix-gt/art/graphite.glb) · [Editable car record](../../cars/phoenix-gt/car.toml) · [Collection plan](../../docs/plan.md)

GT is a working trim name. The game already has a 1977 Phoenix. The new coupe gets its own identity so that both cars can coexist. The studio renders show the actual exported geometry. No stock models, textures or archive patches are included.

| Identity | Stock reference | GT candidate |
|---|---|---|
| Model | `phoenix` | `phoenix77gt` |
| 64-bit key | `0x7D409A35DAD5745B` | `0xE9B6581308773ED5` |
| Phone lookup | `0xDAD5745B` | `0x08773ED5` |
| Vehicle specification item | `0x6F433A91` | Unassigned |
| Purchase and traffic | Existing game behavior | Disabled |

Factory, Club and Graphite are three configurations of **one** planned car. They share the same model ID. Choose one at a time for editing. PengVIn cannot install these authoring files as cars.

## Vehicle Forge source projects

| Preset | Portable source package | Project beside its GLB | Triangles |
|---|---|---|---:|
| Factory | [factory.vadd](../../cars/phoenix-gt/art/factory.vadd) | [factory.vehicle](../../cars/phoenix-gt/art/factory.vehicle) | 94k |
| Club | [club.vadd](../../cars/phoenix-gt/art/club.vadd) | [club.vehicle](../../cars/phoenix-gt/art/club.vehicle) | 24,318 |
| Graphite | [graphite.vadd](../../cars/phoenix-gt/art/graphite.vadd) | [graphite.vehicle](../../cars/phoenix-gt/art/graphite.vehicle) | 25,870 |

In [Vehicle Forge Studio](https://github.com/zexrox/vehicle-forge/blob/2d09ff39665414dedea75c18e930fa076dc19f77/studio/main.py#L411-L431), use **Open project** and choose a `.vadd`. Each contains its project and the corresponding original GLB. Alternatively, keep the `.vehicle` and same-named `.glb` together. The editor configuration selects the Phoenix template and the GT's own wheels. A half-turn about Y places the nose along Studio's −Z axis and the driver on −X. The template refers to a fitting profile. No stock geometry is bundled.

I used the upstream [source exporter, reader and validator](https://github.com/zexrox/vehicle-forge/blob/2d09ff39665414dedea75c18e930fa076dc19f77/studio/project.py#L200-L332) on Linux in a temporary library. All three archives reopened with identical GLB bytes. The upstream tools read every primitive, resolved [four moving panels](https://github.com/zexrox/vehicle-forge/blob/2d09ff39665414dedea75c18e930fa076dc19f77/compiler/panels.py#L110-L148), located all four hubs and identified [14 lamp roles](https://github.com/zexrox/vehicle-forge/blob/2d09ff39665414dedea75c18e930fa076dc19f77/compiler/vehicle_lighting.py#L203-L214). Each side has low and high beams, a tail lamp, brake lamp, reverse lamp and front and rear indicators. The Windows GUI, native compiler, in-game behavior and lighting response have not been tested.

## Design and fit

The factory coupe has a red finish, bright eight-spoke wheels, a long hood, four round headlights, split grille, triple rear lamps and a saddle-colored cabin mockup. The Club configuration adds a raised induction hood, a lip spoiler, bronze wheel centers and a gold-edged charcoal stripe. The Graphite configuration pairs graphite paint with a parchment interior, five-spoke mag wheels, quad exhausts, gloss-black mirror caps and the Club's hood, spoiler and stripe.

There are eight independent option slots, 256 combinations in total:

| Slot | Choices | Factory | Club | Graphite |
|---|---|---|---|---|
| Paint | ember, graphite | ember | ember | graphite |
| Interior | saddle, parchment | saddle | saddle | parchment |
| Spokes | radial (eight-spoke), mag (five-spoke) | radial | radial | mag |
| Exhaust | dual, quad | dual | dual | quad |
| Hood | smooth, induction | smooth | induction | induction |
| Deck | clean, lip | clean | lip | lip |
| Wheels | bright, bronze | bright | bronze | bright |
| Stripe | plain, gold | plain | gold | gold |

![Factory GT rear three-quarter studio render](art/factory.png)
![Graphite GT front three-quarter studio render](art/graphite.png)

The design uses metres with glTF +Y up, +Z forward and +X to the driver's left. The proposed wheelbase is 2.76 m, track 1.59 m and tire radius 0.334 m. These are design choices pending measurement. The 12 nodes include individual wheels, two doors, hood and trunk with local pivot origins. Tinted glass reveals a four-seat cabin trimmed in the selected upholstery, instruments and shifter. Both doors carry their own glass, armrest, trim and mirror. There is a simplified V8 beneath the hood and a lined luggage compartment.

### Driver fit and handling

![Club view from the proposed driver's eye point](art/cockpit.png)

The [cabin](../../cars/phoenix-gt/tools/cabin.py) has a separate steering wheel, fixed column, instruments, pedals, seats, dashboard, console and shifter. The gauges and mirrors are static. The view above uses the GLB geometry, a proposed driver eye point and a wide perspective lens. Three level rays from that point reach windshield glass first in both configurations. This checks a limited set of sightlines. Game cameras, occupant animations, mirrors, legroom and hand contact still need verification.

The [authoring record](../../cars/phoenix-gt/car.toml) specifies the cushion center, steering hub and trial eye position in metres, with forward, left and up as the three axes. The [project exporter](../../cars/phoenix-gt/tools/forge.py) converts the two front positions and wheel center to Studio space. [Studio's steering selector](https://github.com/zexrox/vehicle-forge/blob/2d09ff39665414dedea75c18e930fa076dc19f77/compiler/seat_group.py#L21-L60) found one wheel, and its measured rim center matched the configured hub. The two rear cushions are geometry only. Seat offsets relative to the game skeleton remain unknown.

Both configurations share a private GT handling profile. It is an exact copy of the stock Imponte Phoenix profile from the game's handling catalog, with no overrides: 1,660 kg, brake force 0.375, engine inertia 0.165 and steering lock 0.725. The GT uses the Phoenix frame, collision and wheels, so this keeps its driving in line with the game's own cars. The earlier 1,640 kg and 0.400 trial values were removed. [tools/handling.py](../../cars/phoenix-gt/tools/handling.py) prints the stock values and the muscle-class ranges.

### Panel inspection

Play [inspection.glb](../../cars/phoenix-gt/art/inspection.glb) in an animation-capable glTF viewer. In 4.5 seconds the Club's doors swing out 53°, the hood rises 56° and the trunk rises 59°, then the panels hold and return to rest. The two editor projects use the closed models without the inspection clip.

![Club front view with hood and doors open](art/inspection.png)
![Club rear view with the raised trunk and cabin visible](art/trunk.png)

This motion study checks hinge placement visually. Physical clearance throughout travel, seat and hand alignment, native collision and damage, game materials, UV textures, lower detail levels, handling and audio remain open.

## Store artwork

![Factory GT catalog preview](showroom/pandamart.png)

The [disabled listing](../../cars/phoenix-gt/showroom/listing.json) and [Palmshift tile](../../cars/phoenix-gt/showroom/palmshift.png) use the Factory configuration. The proposed price is $41,500. The [store review](../../docs/shops.md#phoenix-gt-source-package) describes the reference prices, photo locations and remaining purchase work. No store files have been changed.

## Rebuild the source models

Run these commands from this directory with Python 3.11+, NumPy, Pillow and Blender 5.x on `PATH` (or `BLENDER=/path/to/blender`). The following commands rebuild all three presets, the motion study, the plain editor projects and the renders. The last command generates an optional `art/custom.glb` using factory defaults for any omitted option.

```sh
python3 -B tools/body.py
python3 -B tools/forge.py
python3 -B tools/render.py
python3 -B tools/body.py --paint graphite --spokes mag --hood induction --stripe gold
```

To regenerate the portable archives after edits, use a trusted local [Studio checkout at 2d09ff3](https://github.com/zexrox/vehicle-forge/tree/2d09ff39665414dedea75c18e930fa076dc19f77) with NumPy, Pillow and mmh3 5.3.2. Replace the example path with the checkout root. The [export tool](../../cars/phoenix-gt/tools/forge.py) imports Python modules from that directory, uses temporary Studio settings and calls only source tools. No runner or game files are needed. The test command can also run independently on the supplied files. It flags stale archives.

```sh
python3 -B tools/forge.py --studio /path/to/vehicle-forge
python3 -B tools/test_gt.py -v
```

In editor projects, mirror caps and engine enamel use the accent role and the charcoal stripe uses the matte role. A body respray therefore leaves the Graphite's black mirror caps and the red engine unchanged.

To regenerate the store artwork with the reviewed local PengVIn installations and cached PandaMart sources, run `python3 -B tools/stores.py`. Pillow needs WebP support. The generator checks versions, existing IDs, atlas occupancy and crop bounds, and writes only to `showroom/`. The supplied assets can be tested without those local store installations.

The editable source is in [body.py](../../cars/phoenix-gt/tools/body.py) and [geometry.py](../../cars/phoenix-gt/tools/geometry.py).

**Smooth body (21 Dec 2026).** The generator now writes smooth panels and soft trim through a refine pass:
- [body.py](../../cars/phoenix-gt/tools/body.py) lofts the flanks through monotone-cubic station curves. Each section is a Bezier curve with a rocker tuck, a convex flank, a shoulder line and a rounded fillet onto the top. The hood and trunk have a 20 mm camber.
- Pillars and roof rails are flat bars. The roof has a lining.
- The bumpers are swept chrome blades that wrap round the corners, with rubber rub strips.
- Headlamps have chrome bezels, reflector buckets and domed lenses. The tail lamps have chrome surrounds.
- Tyres have rounded shoulders.
- Every box is tagged for bevelling, and seats and trim pads are tagged as soft. [refine.py](../../cars/phoenix-gt/tools/refine.py) runs [blender_refine.py](../../cars/phoenix-gt/tools/blender_refine.py) headless in Blender. That script bevels each box, gives soft parts one chamfer and two Catmull-Clark levels, and the refine pass then computes area-weighted smooth normals with a 38° crease limit.
- Results are cached in `build/refine/` by input hash.
- Overall bounds, wheel centres, panels, lamps and the driver view are unchanged, and the tests check that. The factory preset has 94k triangles; it had 24k before.
- [preview.py](../../cars/phoenix-gt/tools/preview.py) renders Cycles studio views: `blender -b --factory-startup --python tools/preview.py -- art/factory.glb /tmp/preview`. See [blender-preview.png](../../cars/phoenix-gt/art/blender-preview.png).
- Not done yet: textures (plates, gauges, tyre lettering).

 Save edits to generated meshes under another name before rebuilding. The 0.3.0 GLBs passed Khronos glTF Validator 2.0.0-dev.3.10 with zero errors and warnings. The validator has not been rerun on the 0.4.0 files. The tests exercise all 256 combinations, including paint and upholstery colors, pinstripe placement and exhaust count, and check the exported presets for geometry, wheel centers, panel axes and ground contact. They also check archive contents, rigid motion, stationary fenders, exact return to the closed pose, identifier collisions and simulated reports. These checks do not certify physical fit.

## Optional PengVIn model audit

The [Rust diagnostic](../../kit/phoenix77gt/probe/lib.rs) checks model eligibility in story mode. It does **not** install the car, register a model, spawn entities, patch reads, spend game money or change a save. It writes a CSV report only on request. The binary was built and unit tested locally, with no live installation or in-game test.

- `python3 -B tools/probe.py` (in the published folder: from `kit/phoenix77gt`) builds the diagnostic under `build/phoenix-audit/` using the locally installed PengVIn Rust SDK, Rust 1.100.1 and cached VISE catalog. The latest checked host revision is `f65a317af101`. The target game build is 1.0.2.1.
- For a future isolated test profile, the entire `phoenix-audit` directory is the optional mod package. With it enabled, use **Pause → Settings → PengVIn → Mods → Phoenix GT • Model audit → Check Phoenix GT models** and resume story mode. The mod checks up to four candidate IDs per ready script tick. Reports go to the profile's `mods/.pengvin/data/phoenix-audit/` folder.
- An unmodified baseline should show the GT as absent. A missing predicate, wrong build, or unknown result cannot count as absence. To assess a later registration build, run `python3 -B tools/probe.py baseline.csv enabled.csv` with the two actual report paths. The comparison requires every listed stock ID to remain a vehicle and the GT to change from absent to vehicle.
- Coverage is the 329 known names in the [SDK and VISE snapshots](../../docs/pengvin.md#local-catalog-comparison) plus the proposed GT. The audit cannot enumerate unknown models or detect a body swap that retained the same ID.

### Model sizes

The audit's optional dimensions use the local GPS HUD calling convention and VISE streaming predicates. Version 0.2.0 reads bounds only for the Phoenix, Deviant and GT if the model is a vehicle and already loaded. This never requests a model. Missing measurements are marked skipped, unloaded, unknown or invalid. They do not imply a zero size or a failed registration.

Run `python3 -B tools/fit.py` for the two closed exterior envelopes, or `python3 -B tools/fit.py report.csv` with a new audit file to compare measured spans. Both source meshes are 2.100 m wide including mirrors, 4.921 m long and 1.309 m tall. Native bounds may cover different parts. Interpret the differences before changing scale. No live report is included.

## Isolated in-game control

[registration.py](../../cars/phoenix-gt/tools/registration.py) runs PengVIn with a temporary profile: its own `mods` folder, a scratch copy of the saves, muted 1280×720 window and a fixed scene. It performs a dry run first and refuses to launch unless the mods, saves and log paths all point into the run folder. `--run` starts the game. `--control` adds the [registration test mod](../../kit/phoenix77gt/drive/lib.rs).

The test mod never aliases a model, redirects files or patches registration. In normal use it requests the GT only after the game reports it as a vehicle, and offers no fallback. In the isolated control it does the reverse: it confirms the GT is **absent**, then requests the stock Phoenix to prove that the request path works.

Results on 21 December 2026, build 1.0.2.1, PengVIn `f65a317af101`:

| Run | Mods | Reports | Stock vehicles | `phoenix77gt` | Result |
|---|---|---:|---|---|---|
| Baseline | Audit only | 2 | 327 of 329 present | absent | Reports written; scene reported unfinished |
| Control | Audit and test mod | 9 | 327 of 329 present | absent | Stock Phoenix requested, streamed and acknowledged |

`jetmax` and `annihilator`, the two VISE-only names, were absent in every report. In the control, the stock Phoenix measured 2.027 × 5.179 × 1.307 m, close to the GT's 2.100 × 4.921 × 1.309 m source envelope. The scene screenshot shows the Phoenix spawned on the beach beside the player. The spawn acknowledgement carries no request ID, so it does not identify the vehicle by itself. Driving confirmation by model ID has not been run.

These runs confirm that the stock vehicle set and the GT's absence match before any registration work. They do not register the GT.

## Production gate

The [Linux registration investigation](../../docs/pengvin.md) still applies. Written before 21 December 2026; since then our own registration mod adds the car with verification intact (`vfs-port/stage3`). Use a disposable story profile for the [one-car test](../../docs/pengvin.md#smallest-decisive-test-for-a-future-development-phase). Check visually that the GT, Phoenix and Blista remain distinct after streaming, restart and safe removal. Keep the [vehicle checklist](../../docs/car-brief.md) and [store requirements](../../docs/shops.md) open. The Factory, Club and Graphite options currently exist only in the authoring tools.
