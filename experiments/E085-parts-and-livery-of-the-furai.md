# E085: the Furai's own workshop parts, and its race stickers as a livery

28 December 2026, build 1.0.2.1. Wish of the user: the car comes clean, without wing flap, splitter, canards and stickers; all four can be had in the workshop.

- **Stickers:** one material with one picture (1024 x 1024), 1,618 triangles on the body, 277 on the nose lid, 108 on the wing. `furai_stickers.py` takes them off a copy of the model; the labels in the engine bay stay. The user's Blender file isn't touched.
- **Livery:** one part of three pieces, on chassis, nose lid (`boot`) and engine cover (`bonnet`), each a file of its own with the picture inside. The shader comes from the stock Vitello's file (`partpicture.py`). The pieces dent with the same cells of the car's cage as the surface below them.
- **Slot:** `livery`, like the stock livery `2cd5a6dd`, but without its look.
- **Wing flap:** on the engine cover, where the car's wing stands. It reaches 24 cm out of that body's cage, so it stays stiff on the joint. **Splitter, canards:** on the chassis (E082).

**Limits, written before the runs** `fl1`, `fl2` (set `startup-garage`), then the workshop:

| Passed, both runs | Failed |
|---|---|
| car clean at the start; livery and the three parts on the car after they are put on, all stickers in place as before; no exception. In the workshop: each listed with name and price, bought, comes off again; livery follows the nose lid; respray still works | sticker missing, floating, black, or no page |

If the livery stays invisible: look first at whether its picture is loaded (bumper-stickers 0.2.0 describes that).

## Before the first picture: the game stopped while loading

- `fp1`, `fp2` (the names `fl1`, `fl2` were taken): stop at +0x4da6315, before the menu. Sets with only one of the parts stopped as well, so it wasn't a part.
- **Cause:** the header of the vehicle table names one more table that is no pool (+0x28). `addparts.py` kept the space behind the last pool free for it. With two cars in a set it lies between two pools, and a longer pool was written over it.
- **First repair,** the table alone: the stop moved to +0xc110f0 (`fp3`, `fca`-`fcd`). The compiler's entries in that table point to 128 bytes just before it, which were still overwritten. The vehicle table is what matters, not the list of shop items (`fcd1` stops without our item, `fcd2` runs with it).
- **Second repair:** everything from the first of those bytes to the end of the table stays. `checkcar.py` now looks for this damage; it fails the bad set and passes the good ones.
- The sets `startup-st1` and `startup-st1b` (E080) carried the first damage too, though the game started with them. The refusal there came from the mod's own check of the running game's lists, so its cause stays as written.

## On the finished set `startup-both`

- `fp5`, `fp6` (test set with the stickers still on the car): no exception, all four parts in their slots.
- `gp1`: **the car comes clean,** no sticker, no flap, no splitter, no canards. Then livery and three parts on: lettering on both flanks, roof band, nose, wing and end plates; with the lids open the nose lettering stands on the lifted lid and the wing's on the engine cover. No exception.
- `gp2`: the same; all four parts in their slots, no exception. **Passed in both runs,** except for the workshop itself, which comes next.

## In the workshop

- `sh28b`: the wing flap stands on "Spoiler / Style" as "Upper Wing Flap", $3,200, and shows on the car, seen from behind by the page's camera. "Front Bumper" has entries of its own for "Canards" and "Splitters".
- `sh28a`, `sh28c`: **the livery is on no page.** "Customizable Liveries" holds coloured stripes (they show on the Furai too), "Decals" stickers for the windscreen. The workshop's list for the slot `livery` has 30 parts, ours not among them.
- **Cause:** every part names the kinds of shop that sell it (`modShopAvailability`, one bit a kind). Euroform Automotive asks for the kinds 2, 11 and 16. The stock livery `2cd5a6dd`, whose record ours follows, has only kind 10; the wing flap got 11 from its own model. Three stock liveries for other cars have kind 11, so this workshop does sell whole liveries.
- **Change:** `shops = [2, 7, 10, 11]` for a part in `addparts.py`. Test set `startup-shops`: only this field differs.
- `sh28d`: the workshop's list for `livery` now has 31 parts, ours among them, **but still no page shows it.** The pages of a slot are sorted by the part's `category`: the 30 others are stripes of two categories (`6c98d5bd`, `34d2f3fc`); ours has the category of the game's whole liveries (`b20a72b0`), for which this workshop has no page with this car.
- **Second change:** `slot = "ae6293fd"`, `category = ""` (new setting in `addparts.py`), as the stickers of the page "Decals" have. Test set `startup-shops2`.
- `sh28e`: "Decals" has 50 entries instead of 49.
- `sh28f`: **the livery is the last one, "Factory Livery", shows on the whole car, and is bought for $5,005** ($5,000 and $5 for the clear sunstrip that this page sells with every sticker; 863,000 before, 857,995 after). The camera steps back to the whole car. Its tile in the list stays grey, because we have no small picture for it. Since it lies in that slot, it can't be worn together with a stock sticker on the windscreen.
- **Final set** `startup-garage` (built as `startup-garage2`), built from the recipe: `startup.deflate` equals the one of `startup-shops2` byte for byte.
- `sh28g`, one visit: wing flap 3,200, canards 1,200, splitter 2,600, livery 5,005; 863,000 before, 859,800, 858,600, 856,000 and 850,995 after each purchase. Each page's camera looks at the part. Then a respray in black for 475 from the wallet: the body and the flap turn black, the stickers stay as they are.
- `sh28j`: flap, canards and splitter bought once more and each taken off again ("Stock" or "None", $50 each); the car is as before.
- `sh28h`: livery bought, taken off with "No Stickers" ($50), and put on again: on and off every time. **A fault beside it:** after that the stock design "Twin Stripe" painted the whole car instead of two stripes. In `sh28a` and `sh28d`, without our livery on the car before, it drew its stripes. Our livery isn't the cause: E087, last part.

