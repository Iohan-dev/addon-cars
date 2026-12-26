> History: written on 21 to 23 December 2026, before most of the work. What holds today is in [README.md](../README.md) and [OPEN.md](../OPEN.md).

# Per-car brief and acceptance checklist

Copy this sheet for each proposed vehicle. Fill it out against the nearest stock car on the **same build, save conditions and graphics settings**. Mark a box only when there is evidence. Record a reason for every inapplicable feature and keep unsupported stock features visible as gaps.

[Collection plan](../docs/plan.md) · [Store integration](../docs/shops.md)

## 1. Define the car

| Decision | Record before production |
|---|---|
| Working title and revision | ___ |
| Fictional make, model, year, trim and class | ___ |
| Driver, price bracket and reason to buy it over a stock car | ___ |
| Closest stock reference and a second car for price/performance comparison | ___ |
| Three distinguishing details, visible from front, rear and cabin | ___ |
| Body, doors, seats, wheelbase, track, tire sizes and ride height | ___ |
| Engine character, drive layout, gearbox, weight and intended handling | ___ |
| Factory colors, trims, interior options and signature shop upgrade | ___ |
| Game build, host, loading method, VISE and storefront versions | ___ |
| Source files, local resource references, authors and permissions | ___ |

**Example design test.** For a period street coupe, a touring build might use quiet exhausts, narrow wheels and bright trim. A club build might pair a vented hood with stiffer suspension and a matching exhaust. Both should look intentional in the dealership, in motion and with the doors open. The player must be able to return to factory specification.

## 2. Register and package

Complete the [PengVIn registration test](../docs/pengvin.md#smallest-decisive-test-for-a-future-development-phase) before approving a new loading method. Keep archive verification enabled. Record any stock models that could not be checked.

| Record once | Value |
|---|---|
| Permanent internal model name, full 64-bit hash, low 32 bits | ___ |
| Vehicle specification item key, garage eligibility and acquisition check | ___ |
| Vehicle and light definitions, handling ID, audio profile, rig and seat layout | ___ |
| Fitted kit, stock preset, part and variant IDs | ___ |
| Display label keys and fallback language | ___ |
| Store price, photo keys, category, performance figures and ratings | ___ |
| Shared dependencies, package version, supported upgrade path | ___ |
| Optional traffic groups, relative frequency and allowed presets | Off by default |

- [ ] Check identifiers against all stock and installed add-on entries. Keep released IDs stable through cosmetic renames, price updates and catalog sorting.
- [ ] Compare the baseline, enabled and disabled model sets. Require exactly the intended new IDs and no changes to stock vehicle identities, resource assignments or handling. Record the runtime evidence separately from SDK and store catalog checks.
- [ ] Resolve each resource, part, animation, sound, label and thumbnail. Install on a clean profile with only declared dependencies. Verify the original car still resolves independently.
- [ ] With the stock car and add-on parked side by side, record each model ID and body. Operate each door, hood and trunk or hatch individually, then together. Verify that only the selected car responds. Repeat after both cars leave and re-enter streaming range.
- [ ] Record the actual owned vehicle ID **after purchase** in the test results. Never assign a shared serial or identify an owned car by its plate, model or temporary world handle.

## 3. Match stock production quality

| Area | Pass when compared side by side |
|---|---|
| Exterior and underbody | Proportions, panel gaps, wheel arches, seams and surface reflections hold up at camera distance. Door jambs, underside, engine bay and trunk are finished wherever visible. |
| Cabin and cameras | The dashboard, instruments, steering wheel, pedals, mirrors and glass match the reference's behavior. First-person, chase and reverse views have no obstructing geometry. |
| Materials and wear | Paint, metal, rubber, fabric, glass and plastics respond appropriately in sun, shade, rain and headlights. Dirt, wetness, scratches, decals and repairs affect the intended surfaces. No stretched or mirrored text. |
| Doors and occupants | Test every seat with player and NPCs. Doors, hood and trunk pivot and latch correctly. Hands meet the wheel, feet clear the body, passengers sit at the right height and entry/exit works against curbs. |
| Wheels and suspension | Steering, rolling, brake components and suspension travel remain aligned at full lock, heavy braking, curb impacts and maximum compression. Test the widest allowed wheel with the lowest ride height. |
| Lighting and effects | Check running lights, both beams, indicators, hazards, brake, reverse, interior and plate lights where fitted. Lamp color, emissive surface and projected light agree. Exhaust, smoke and tire effects originate in the right places. |
| Physics and damage | Verify body and ground contact, wall clearance, broken glass, tire failure, dented or detached panels and repairs. No invisible obstacles, floating debris, reverted badges or crashes on destruction. |
| Driving and sound | Compare starts, idle, shifts, acceleration, braking, cornering, wet grip, reversing and high speed. Engine, exhaust, horn, impact and door sounds suit the class inside and outside. Document intentional differences. |
| Everyday use | Check the displayed name, HUD, radio, horn, locks, parking, refueling and repair wherever the stock reference supports them. Confirm owner access and normal NPC driving, passenger pickup and exit. |
| Streaming | Inspect every supported level of detail, texture mip, shadow and reflection from near to far and back. Watch for missing wheels, lamps or parts, abrupt silhouette changes and flicker, including on damaged and modified cars. |

## 4. Match the real workshop

Visit the normal shop with the stock reference first. Record each offered category, number of meaningful choices, prices, prerequisites and conflicts. Match its breadth and depth per applicable category. Expand each row into individual slots as needed. An unavailable category on the reference may be marked inapplicable with evidence.

| Category to check | Reference options | Add-on options | Fit, effect, revert, reload |
|---|---|---|---|
| Paint channels, finishes, wraps, liveries and decals | ___ | ___ | ___ |
| Wheels, tires, rim finish, sizes and stance | ___ | ___ | ___ |
| Bumpers, grille, splitters, side skirts, arches and rear aero | ___ | ___ | ___ |
| Hood, roof, mirrors, trim, exhaust tips and badges | ___ | ___ | ___ |
| Lamps, tint, plate text and plate styles | ___ | ___ | ___ |
| Seats, upholstery, steering wheel, instruments and cabin trim | ___ | ___ | ___ |
| Engine, intake, exhaust, gearbox, brakes and suspension | ___ | ___ | ___ |
| Other reference-specific features and factory presets | ___ | ___ | ___ |

For each part, record its slot, item, category, stock fallback, cost, prerequisites, incompatible parts, resource and intended effect. [VISE's kit reader](https://github.com/letilav0/VISE/blob/main/core/include/vise/vehicle_mod_shop.hpp#L3-L7) describes how the fitted kit groups slots and items. A preset list alone does not establish which choices a player can purchase.

- [ ] Every advertised part is discoverable through normal play. Preview and cancel leave the car and balance unchanged. Confirm charges once. Refitting stock removes the effect.
- [ ] Test all offered parts individually, then pairs that share space or behavior. Check wide wheels against fenders, exhaust against bumpers, spoilers against trunk motion and liveries across replacement panels. Prevent invalid combinations in the shop.
- [ ] Compare stock and upgraded runs on the same route. Verify each performance change has its intended effect. A cosmetic change must leave handling alone unless a trade-off is explicitly described.
- [ ] Save two visibly different builds, reload and request them again. Check installed parts, paint, plate and driving behavior after repair and redelivery. Use separate saves where a shop limits duplicate ownership.

## 5. Prove purchase, persistence and recovery

Run this sequence independently from **PandaMart** and **Palmshift**, then repeat with both enabled. Follow the [store test cases](../docs/shops.md#proposed-integration-work).

1. Find the correct photo, name, price, class, filters and stats. Record the starting balance and garage contents. Buy, confirm one charge, verify registration and request delivery.
2. Change the plate, paint, one fitted body component and one performance item. Record the receipt and installed state. Store the car, save, quit completely and reload.
3. Request the same car again. Compare owner, serial, garage assignment, installed state and balance, accounting for any separately disclosed delivery fee. Recheck both paint channels after delivery finishes. Factory defaults must never repaint a customized car or a nearby NPC vehicle.
4. Test cancellation, full storage, insufficient money, double confirmation, interrupted checkout, character change and unavailable car data. An uncertain payment must block retries until reconciled.
5. Upgrade the package with an owned car present. Then verify the [safe removal procedure](../docs/plan.md#save-safety) on a disposable save. Keep a recoverable backup throughout.

## 6. Measure and sign off

Use fixed weather, time, camera, traffic settings, route, resolution, frame limit and upscaling. On PengVIn, use a repeatable story-mode drive and [verify the mod is loaded](../docs/plan.md#what-uno-vi-changes-for-linux) before timing. Warm up first. Alternate stock and add-on runs three times each, capturing 60 seconds parked and 120 seconds driving per run. Repeat with the same number of visible cars for the dense scene.

| Measurement | Stock | Add-on | Result or evidence |
|---|---|---|---|
| Triangles, material slots, texture memory and draw calls per detail level, where measurable | ___ | ___ | ___ |
| Peak graphics memory and 95th-percentile frame time, parked and driving | ___ | ___ | ___ |
| Visible stalls, missing resources and memory after repeated load/unload | ___ | ___ | ___ |
| Acceleration, stopping distance and corner speed on the comparison route | ___ | ___ | ___ |
| Two store receipts, ownership after restart and original car unchanged | ___ | ___ | ___ |

**Proposed performance target.** Keep the median of the three driving runs' 95th-percentile frame times within 5% of the stock comparison or better. If stock results vary by more than that, improve repeatability before drawing a conclusion. Investigate higher memory use, recurring stalls or continuous growth. Mark missing measurements as unverified. These are project targets, not engine limits.

**Release decision** — ☐ In development · ☐ Core passed · ☐ Optional traffic passed

**Build, evidence folder, open defects and retest date** — ___

Core requires a stable independent vehicle, feature parity with the chosen reference, both purchase routes, save recovery and coexistence with other cars. Keep traffic disabled until its [separate acceptance test](../docs/plan.md#optional-ambient-traffic) passes.
