> History: written on 21 to 23 December 2026, before most of the work. What holds today is in [README.md](../README.md) and [OPEN.md](../OPEN.md).

# Buying and keeping an add-on car

[Collection plan](../docs/plan.md) · [Per-car checklist](../docs/car-brief.md)

**Release test** — Buy through either phone app, modify the car in a regular shop, save, quit, reload and request it through *My Vehicles*. The same owned car must return with its upgrades, and the balance must reflect one purchase. Both apps must recognize that purchase when installed together.

## What the two stores do today

This is a source review. The installed PengVIn manifests pin PandaMart 7, Palmshift 0.1.1 and VISE 0.9.1 to community source revision `f3ec0e14786e1981fb9481d2fe420dad84fb577f`. The installed Palmshift script matches the cached copy. The upstream [PandaMart](https://github.com/Leering/PandaMart) and [Palmshift](https://github.com/Piixell/Palmshift/tree/v0.1.1) install guides target Windows. No purchase or new vehicle was tested here.

### PandaMart uses game inventory

- Its [compiled catalog](https://github.com/Leering/PandaMart/blob/v7/apps/larp/src/shop.rs#L1091-L1098) maps a 32-bit vehicle specification item key to a model name. The [price settings](https://github.com/Leering/PandaMart/blob/v7/apps/larp/src/shopconfig.rs#L1146-L1162) refer to that table. Adding an INI price alone cannot introduce a car.
- The [paid order check](https://github.com/Leering/PandaMart/blob/v7/apps/larp/src/shop.rs#L2194-L2227) requires personal storage, garage space and a zero-cost acquisition option because payment is handled separately. [Checkout](https://github.com/Leering/PandaMart/blob/v7/apps/larp/src/shop.rs#L1596-L1630) finds the newly created inventory item by GUID, attaches vehicle data, moves it to a slot and confirms registration. A valid, streamable model alone cannot demonstrate this path.
- Use the stock [Phoenix row](https://github.com/Leering/PandaMart/blob/v7/apps/larp/src/vehicles.tsv#L95) as a control. Its model name is `phoenix` and its item key is `0x6F433A91`. The PengVIn build converts WebP into [the catalog PNG keyed by that item](https://github.com/Leering/PandaMart/blob/v7/apps/larp/src/shopphone.rs#L203-L207). I verified that `catalog/vehicles/6f433a91.png` exists locally. Give each new car its own key and photo.

### Palmshift keeps a separate garage

- The local Luau script contains the vehicle list. The [upstream build](https://github.com/Piixell/Palmshift/blob/v0.1.1/package.py#L50-L59) assumes 155 cars. It maps rows to [25 photos per sheet](https://github.com/Piixell/Palmshift/blob/v0.1.1/tools/photos.ps1#L6-L19) and [packages seven sheets](https://github.com/Piixell/Palmshift/blob/v0.1.1/package.py#L107-L112). Preserve row-to-image alignment and derive counts from the expanded catalog.
- Its [two-slot record](https://github.com/Piixell/Palmshift/blob/v0.1.1/src/scripts/bank.luau#L21-L37) contains model IDs and prices paid. A removed ID or changed nonzero price can invalidate the record. It has no field for a vehicle GUID or installed upgrades. [Delivery](https://github.com/Piixell/Palmshift/blob/v0.1.1/src/scripts/delivery.luau#L8-L42) requests creation by model and acknowledges a queued request. This leaves native ownership and restoration of modifications unproven.

### How a replacement could pass a visual test

[Uno-VI requests the Blista's model](https://github.com/PedroRBC/Uno-VI/blob/c7a52958ac997ba592a0b361bda30d0b2f735ee9/src/lib.rs#L14-L15). [Palmshift 0.1.1 lists `blista2`](https://github.com/Piixell/Palmshift/blob/v0.1.1/src/app/Catalog.cs#L89), while the [PandaMart v7 vehicle table](https://github.com/Leering/PandaMart/blob/v7/apps/larp/src/vehicles.tsv) has no `blista2` row. An Uno-shaped car delivered through the Blista listing would still be a Blista order. For each new model, compare the listing ID, acquired inventory item and delivered model against the expected add-on identifiers. Check the original listing separately wherever it exists.

## Phoenix GT source package

The [GT listing](../cars/phoenix-gt/showroom/listing.json) is an offline draft. Its $41,500 proposal sits between the $39,500 stock Phoenix and $42,500 Deviant in the installed Palmshift catalog. The amount is a design choice. No prices, ratings, garage records, mods or purchases were written to the game.

| Target | Staged asset | Verified locally |
|---|---|---|
| PandaMart 7 | [640 × 360 RGB PNG](../cars/phoenix-gt/showroom/pandamart.png) and [lossless WebP](../cars/phoenix-gt/showroom/pandamart.webp) | Both decode to the same pixels. The size matches the installed Phoenix photo. The GT needs its own inventory key before naming a live photo. |
| Palmshift 0.1.1 | [384 × 216 tile](../cars/phoenix-gt/showroom/palmshift.png) | Prospective row 156 addresses the first column of the second row of `cars6.png`, starting at (0, 216). That cell was blank. All projected vertices fit the three script crops. Recheck before any future merge. |

The [generator](../cars/phoenix-gt/tools/stores.py) reads the 147-row PandaMart source table and 155 installed Palmshift rows, checks name and lookup collisions, and renders the original Factory model. Both photos are framing studies pending an in-game shoot. No stock atlas is included. The proposed row has no reservation in either app. The draft deliberately leaves the GT item key, performance ratings and measured specs empty.

## Proposed integration work

1. **Prove a purchase in PandaMart first.** Verify a distinct game-recognized item, its acquisition rules, and its link to the correct model. Check collisions in the [full model hash, its low 32 bits and the separate item key](https://github.com/Leering/PandaMart/blob/v7/apps/larp/src/shopvalet.rs#L17-L33). Stop paid checkout if the item cannot be registered.
2. **Generate both listings from one car record.** Include stable model ID, item key, localized make and model, class, price, measured specs, ratings for speed, acceleration, grip and braking, and an in-game photo. Match the stores' crop and framing. Update filters, sorting, favorite IDs, translation fallbacks and controller navigation. Plan for versioned store changes or upstream support. Neither reviewed catalog provides a demonstrated drop-in registration interface.
3. **Use one purchase path for add-ons.** Both apps should query the game inventory and use one transaction to charge and assign the car. Palmshift would need a bridge to that path, with its normal [debit and resale logic](https://github.com/Piixell/Palmshift/blob/v0.1.1/src/scripts/bank.luau#L94-L131) excluded for those orders. Preserve existing two-slot records. Track modifications by owner and persistent vehicle ID, including two cars of the same model.
4. **Test each app separately, then together.** On disposable saves check insufficient funds, full garage, repeated confirmation, interrupted payment, delayed delivery and character changes. Verify no double debit, duplicate car or loss of prior vehicles. Test a price change, missing pack and reinstall. Preserve old ownership for recovery and block new purchases until required data is available.

### Required transaction outcomes

| Situation | Expected behavior for add-ons |
|---|---|
| Missing model, invalid kit or item, missing purchase integration, no free slot, or insufficient funds | Make checkout unavailable with a clear reason. Keep existing owned records accessible for recovery. |
| Confirmed purchase | Record the owner, order, agreed price and intended car. Confirm one charge, one new inventory ID and the correct garage slot before reporting success in either app. |
| Interrupted order | Check the recorded order against inventory and balance before retrying. If charged with confirmed failure to acquire, refund once. Keep ambiguous orders pending for reconciliation. |
| Delivery fails after purchase | Keep ownership and fitted parts. Retry delivery against the same record without purchasing again. Disclose any separate delivery fee before confirmation. |
| Catalog update, changed price or resale | Preserve the original amount paid and stable identity. Apply a single removal or resale policy in both apps. Never grant resale credit twice or silently turn removal into a sale. |

Test the shared integration with each store UI enabled by itself. If it depends on a separate service, list that dependency explicitly. The existing Palmshift-only garage is unsuitable as proof of native ownership.
