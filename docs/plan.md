> History: written on 21 to 23 December 2026, before most of the work. What holds today is in [README.md](../README.md) and [OPEN.md](../OPEN.md).

# GTA VI car add-ons

**Project plan · Offline story mode · Proposed target build 1.0.2.1**

The player should be able to spot a new car in either phone store, buy it once, drive it to a normal mod shop, change its appearance and performance, park it, quit the game and get that same car back. The original vehicles must still work. Ambient traffic is a separate, optional release.

**Updated 23 Dec 2026.** Three things changed since this plan was written:

- **Ports are allowed.** The user wants ports of existing models (first: the Mazda Furai) as well as original cars. A port is rebuilt around a stock donor, as true to the real car as the game allows. Third-party models stay private and are not redistributed. Stock replacements and cars that need a trainer remain excluded.
- **Registration on Linux works.** Two add-on cars load, spawn and drive beside an intact stock set, with archive verification on. See [CONTEXT.md](../HISTORY.md) stages 3 to 6. The feasibility text below is history.
- **An investigation runs before the next car.** Its findings, tools and checks are in `vehicle-research/`, a separate repo meant for publishing. The production workflow derived from them is `vehicle-research/WORKFLOW.md`.

**Native** stays the standard: the car must look, drive, break and be modified like the game's own.

Use the [per-car brief and acceptance checklist](../docs/car-brief.md) for every model. The [store integration plan](../docs/shops.md) covers purchases, delivery and saved ownership.

## Pilot car

The pilot is the [1977 Imponte Phoenix GT](../cars/phoenix-gt/README.md). GT is a working trim name for the independent model `phoenix77gt` (`0xE9B6581308773ED5`). The Factory, Club and Graphite configurations have [editable Vehicle Forge projects](../cars/phoenix-gt/README.md#vehicle-forge-source-projects) and a [panel animation](../cars/phoenix-gt/art/inspection.glb). All three packages passed offline source validation. An [isolated in-game control](../cars/phoenix-gt/README.md#isolated-in-game-control) confirmed the stock set is intact and the GT is absent before any registration work. The [cockpit](../cars/phoenix-gt/README.md#driver-fit-and-handling) and [draft listing](../docs/shops.md#phoenix-gt-source-package) are ready for review. Native registration remains open.

The Phoenix gives us a common reference across [PandaMart](https://github.com/Leering/PandaMart/blob/v7/apps/larp/src/vehicles.tsv#L95), [Palmshift](https://github.com/Piixell/Palmshift/blob/v0.1.1/src/app/Catalog.cs#L47), [VISE's vehicle list](https://github.com/letilav0/VISE/blob/main/plugins/vise-menu/src/vehicle_catalog.hpp#L138) and [Vehicle Forge's default vehicle template](https://github.com/zexrox/vehicle-forge#supported-imports). These entries establish a useful control. They do not establish that a new car can inherit its ownership or customization.

| Stock reference only | Value | Why it matters |
|---|---|---|
| Model name and 64-bit model hash | `phoenix` · `0x7D409A35DAD5745B` | The model the game should load |
| Low 32 bits of that hash | `0xDAD5745B` | A [My Vehicles lookup](https://github.com/Leering/PandaMart/blob/v7/apps/larp/src/shopvalet.rs#L17-L33) that can collide even when full hashes differ |
| Vehicle specification item | `0x6F433A91` | The item PandaMart sells |
| Owned instance | Assigned at purchase | Identifies one person's particular car, including when two look alike |

Reserve new identifiers for the add-on. Test the original and the add-on side by side. A new badge on the original, a menu entry pointing to it or a new model that still purchases the Phoenix fails the test.

## Build in this order

Start with a simple test body. Defer detailed art until steps 1–5 pass. A car that can only be spawned stays a prototype. Begin the next production model after step 7.

| Step | Work | Evidence required to move on |
|---|---|---|
| 1. Establish the baseline | Pin the game, host, loader and mod versions. Back up matching game and mod data. On disposable saves, take the stock reference through each store, the regular workshop and a restart. | Record actual menus, parts, costs, garage behavior, delivery, performance and known differences between stores. |
| 2. Register an independent vehicle | **Done** (stage 3, 21 Dec 2026). It required a supported loading method with archive verification intact. Run the [one-car test](../docs/pengvin.md#smallest-decisive-test-for-a-future-development-phase) before building the workshop or stores. | The original vehicle set remains intact plus exactly one new model. Verify its identity and behavior after streaming and two cold starts. Disabling the unowned test package restores the baseline. |
| 3. Prove workshop support | Resolve the car's fitted kit, accepted slots, parts and shop eligibility. Enter a normal shop and try paint, a wheel change, one model-specific body part and a performance upgrade. | Each is offered, previews correctly, can be bought, takes effect and can be reverted. A change to one car leaves the other untouched. |
| 4. Prove ownership | Resolve a new inventory item, accepted acquisition terms and garage eligibility. Buy through PandaMart, modify, park, save, fully quit, reload and request delivery. | One payment and one owned item. Verify the serial, model, fitted parts and registration after delivery. If the native shop requires ownership, run the purchase proof before step 3. |
| 5. Connect Palmshift | Route add-on orders to the same inventory purchase path. Keep its existing garage data intact. Test orders originating in each app on separate saves, then with both apps active. | A purchase in one app is recognized by the other. No duplicate charge, second entitlement, factory reset on delivery or sale through a stale listing. |
| 6. Finish the car | Complete the [production checklist](../docs/car-brief.md), replace temporary art and take store photos in game. Repeat steps 2–5 on the final build. | All applicable stock features and customization categories pass. Archive comparison captures, purchase records and performance results. |
| 7. Prove the collection | Add a second independently named test car. Test A, B, A+B, a version upgrade and safe removal of one. | Both coexist, shared resources stay valid, and neither car inherits the other's parts, photos, handling or ownership. |
| 8. Test traffic separately | Only after the collection passes, try a small opt-in population change. | The game selects the vehicle naturally and performance stays within budget. Leave traffic off if this cannot be shown. |

## Feasibility on this setup (history, before registration worked)

The local load record lists PandaMart, Palmshift and VISE together. I am treating **PengVIn on Linux** as the first target. Their presence confirms the mods loaded. No add-on, shop transaction or game session was tested for this plan.

**The first technical question is whether PengVIn can register an additional vehicle through its own file-loading system.** The installed VISE 0.9.1 notes list the Vehicle Forge index and the [upstream VISE startup interface](https://github.com/letilav0/VISE/blob/main/docs/vehicle-addons.md#startup-vfs-contract) as unavailable. PengVIn also has a separate native mod interface.

### What Uno-VI changes for Linux

[Uno-VI 0.1.0](https://github.com/PedroRBC/Uno-VI/blob/c7a52958ac997ba592a0b361bda30d0b2f735ee9/mod.toml) is a PengVIn Linux mod. Its [file watcher](https://github.com/PedroRBC/Uno-VI/blob/c7a52958ac997ba592a0b361bda30d0b2f735ee9/src/lib.rs#L299-L379) supplies replacement data for matching DirectStorage reads. Its [delivery command](https://github.com/PedroRBC/Uno-VI/blob/c7a52958ac997ba592a0b361bda30d0b2f735ee9/src/lib.rs#L683-L701) still requests the [stock '85 Blista model](https://github.com/letilav0/VISE/blob/main/plugins/vise-menu/src/vehicle_catalog.hpp#L110). The Uno can therefore appear wherever a Blista would appear. That leaves independent registration, ownership and traffic selection unproven. The [asset notice](https://github.com/PedroRBC/Uno-VI/blob/c7a52958ac997ba592a0b361bda30d0b2f735ee9/NOTICE.txt) identifies an external model and stock vehicle data. Use this as a technical reference only.

The [source comparison](../docs/pengvin.md#which-parts-fit) confirms that PengVIn can load a Linux mod early and pass a 64-bit vehicle ID to the game. Use normal story mode for testing because this build skips native mods on the built-in downtown and flight benchmark routes.

**The missing capability is registration.** Uno-VI supplies data for an existing car. s21 builds additional entries, but its Windows loader has a different package format and [can disable archive signature verification](https://github.com/Parricidium/s21carloader/blob/2dae9bae3946dcfae1b30593dd41cd356219feb8/src/loader/s21carloader.c#L1-L9). Keep verification enabled. Use the two projects as references for independent packaging and vehicle behavior. A supported PengVIn example that registers an additional model would justify revisiting step 2.

### What the examples establish

| Reference | Design decision |
|---|---|
| [s21carloader 1.3](https://github.com/Parricidium/s21carloader#for-car-makers) · [builder](https://github.com/Parricidium/s21carloader/blob/main/src/builder/src/main.rs#L352-L439) | Good precedent for additive cars, independent toggles and merged vehicle lists on Vodka/LarpMoreBetter. Its DLL and builder are a reference for packaging. Workshop, store and traffic support each need separate proof. |
| [Uno-VI](https://github.com/PedroRBC/Uno-VI) | Linux vehicle replacement example. Use its [panel controls](https://github.com/PedroRBC/Uno-VI/blob/c7a52958ac997ba592a0b361bda30d0b2f735ee9/src/lib.rs#L701-L728) and [paint handling](https://github.com/PedroRBC/Uno-VI/blob/c7a52958ac997ba592a0b361bda30d0b2f735ee9/src/lib.rs#L760-L834) to design tests for moving parts and preserved paint. |
| [OpenRAGE](https://github.com/Two-Play/openRAGE#readme) | Inspect comparable models, skeletons, materials, collision and metadata. Its GTA VI support is a read-only preview. Validate paint, liveries and final appearance in game. |
| [Vehicle Forge](https://github.com/zexrox/vehicle-forge#development-status) | Additional reference for compiling a native model. The Windows preview reports limitations in deformation, glass, lights, articulation and collision. Those remain release tests. |
| [VI Modding SDK](https://github.com/liam-mcelhaney122/gta6-modding-sdk#readme) | Use the schemas and mock tests to check assumptions. The reported in-game checks were read-only. Simulated calls cannot certify purchases or saved state. |
| [Real Car Logos](https://github.com/robin00795/gta6-real-car-logos#known-limits) | Check branding on the cabin, wheels, trim, alternate liveries and damaged panels. Keep the fictional identity consistent, including localized labels. |
| [VanIty](https://github.com/properrrr/VanIty#plate-persistence) | Preserve editable plate surfaces. A regenerated plate can break recognition, so ownership must survive plate changes. Treat plugin compatibility as optional. |
| [PandaMart](https://github.com/Leering/PandaMart) · [Palmshift](https://github.com/Piixell/Palmshift) | Both are required storefronts. Their catalog and ownership formats differ. Plan versioned integration work for each. |

## From design to a finished car

1. **Study the stock reference.** Photograph the same angles in daylight, rain and at night. Record proportions, materials, door and seat positions, dashboard behavior, shop options, ground clearance and the distances where detail changes. Use these observations as the quality standard.
2. **Build the basic shape.** Establish scale, axes, wheel centers, seating, cameras, collision and moving pivots before adding detail. Check the test body against the reference with occupants seated and suspension loaded. Choose another compatible vehicle template if the proportions force a poor fit.
3. **Finish the surfaces.** Author the cabin, underside, panel interiors and detachable components. Match stock texture density, paint masks, normal maps, glass, trim and material responses. Plan clean UV layouts for liveries and dirt. Carry the same design through reduced-detail and damaged versions.
4. **Connect behavior.** Bind steering, suspension, doors, instruments, lamp states, damage, exhaust and sound. Tune from a same-class reference. Keep a factory preset, then author each upgrade with its own fit, effects, price, conflicts and removal rules.
5. **Build and inspect the final package.** Recheck every resource and identifier. Compare stock, customized, damaged and repaired versions in game. Capture the actual factory car for both stores after its final materials and stance are approved.

## One standard for every car

Keep **one vehicle record** per model. Use it to produce the loader package, both store listings and optional traffic entry. Keep player purchases and modifications in the game's persistent vehicle records. A rebuilt catalog must never overwrite a player's car.

- **Shared across the collection** — ID registry, version checks, store integration, common materials and test routes. Check duplicate names, hashes, item IDs, kit IDs, conflicting assets and missing references before publishing.
- **Owned by each car** — design brief, editable source art, native resources, vehicle and lighting definitions, handling, audio assignments, kit and presets, labels, imagery, compatibility notes and test results. Every car must work without the other cars installed.
- **Packaging** — keep one versioned manifest per car and a shared list of enabled cars. Validate the whole collection before activation. Reject conflicting IDs or shared resources and retain the last working set. Keep this format independent of the Windows loader until step 2 passes.
- **Distribution** — include only authorized original content, necessary changes, credits and dependencies. Reference locally available stock resources. Keep game files unchanged and document compatible versions, update order, backups and rollback.

## Optional ambient traffic

The [SDK population reference](https://github.com/liam-mcelhaney122/gta6-modding-sdk/blob/main/docs/api/natives/POPULATION.md) and [vehicle controls](https://github.com/liam-mcelhaney122/gta6-modding-sdk/blob/main/docs/api/natives/VEHICLE.md) do not establish how to add an arbitrary model to normal traffic selection. Find and verify the actual vehicle selection data or a supported registration interface before advertising this feature.

Test one civilian group in one suitable district first. Set relative rarity against a similar stock car. Limit appearances to plausible factory trims and colors. Exclude mission, service and emergency pools. Count **moving and parked** appearances separately on repeated routes with and without the option. Verify the model IDs of naturally selected cars. The original must still appear as itself and the add-on must appear under its own ID. Record eligible vehicles observed, add-on share, duplicates, driving and parking behavior, streaming cost and natural despawning. Confirm NPC examples never inherit the player's serial, plate or upgrades. Scripted spawns and global density changes do not count as evidence.

## Save safety

**Never disable an owned or garaged model as a routine uninstall test.** [s21 warns of a black screen on reload](https://github.com/Parricidium/s21carloader#use) if a save still references a missing car. Keep the matching game save, mod state and package versions together. Before removal, turn off new listings and traffic, clear pending deliveries, sell or remove owned copies through the supported path, save separately and verify the cleared state. Then disable the package and reload the test save. If recovery is needed, restore the matching package first and revert to the paired backup if necessary.
