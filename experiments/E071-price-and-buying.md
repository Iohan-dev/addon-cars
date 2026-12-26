# E071: can an add-on have a price of its own and be bought?

- **Approved by the user on 25 December 2026** ("you can add the price"): one row in the running game's price list, in the test profile with a scratch save. No file is changed; the original list goes back before the game ends.
- **Known before:** the game takes an own item key while a mod answers its item lookup, but it has no price (E035). What an item costs is a sorted list in memory (+0x30, number of rows +0x38, rows of 0x28 bytes: key, +0x18 costs, +0x20 number of costs; a cost of 0x30 bytes: its key, +0x10 what is paid, +0x18 how many; E060). PandaMart (Leering, MIT) does the same for cars the game never sells; its source was read for the layout of the requests, the code here is our own.
- **Way, `phoenix77gt/drive/buy.rs`:**
  1. Read the loaded list and compare it with the file: 25,064 rows in order, the same keys, the Vitello's three costs. If anything differs: stop, write nothing.
  2. A longer copy with one more row: the Vitello's costs under the Furai's key `vehiclespec_dyfurai_base_spec_item`. 750,000 like the Vitello, until the user names another price.
  3. Ask the game for the costs of the Furai, the Vitello and 20 other items, before and after.
  4. Buy with the game's own calls: add the item at the full price (`c96fec6b`), paid from a stack of cash in the save; attach the car's garage record; move it to a free place in a garage. Save. Load that save in a second start.
  5. The original pointer and number go back.
- **Limits, written before the first run, both runs:**

| Step | Passed | Failed |
|---|---|---|
| list | step 1 holds | anything differs: stop |
| price | Furai 750,000; Vitello and the 20 others as before | another price anywhere |
| buying | cash 750,000 less, exactly once; exactly one car more, with the Furai's key, in a garage place that was free | money without car, car without money, two of either |
| after loading | the same car in the same place, cash unchanged | it is gone, or the game doesn't load |
| all | no exception; `packs.rpf` unchanged; the original list back at the end | |

- **If a purchase fails:** the list goes back, nothing further is written. At most three attempts at a cause.
- **Not part of this:** a shop the user can use, and buying on their own save.

## Results

All runs: `startup-furaiprice`, test profile, scratch save of the player's first hours: 17,261 in cash, one car in the storage, **no garage of their own**. `packs.rpf` unchanged, no exception.

| Run | Asked | Result |
|---|---|---|
| `by1`, `by2` | row | list and prices read as expected; stopped at the inventory because of a wrong digit in our own code (name of a call). Nothing written |
| `by3`, `by4` | row | **passed twice:** list 25,064 rows, sorted, the same keys as the file (`f9a43a5bbecefd4d`). Before: Furai no costs, Vitello 750,000. With the row: Furai 750,000, the 21 other items unchanged. Afterwards the original list is back, the Furai without costs again |
| `bu1` | buy at 10,000 | a price of our own choice works: Furai 10,000, Vitello still 750,000, others unchanged. Stopped by itself: no garage |
| `bu2`, `bu4` | buy into the storage | the game takes the request (number `b0000`), no car, no money gone |
| `bu5` | the same, the request followed every frame | **refused, code `1ae73071`, for both kinds of cost** (`c96fec6b`, `f84593a4`). Cash 17,261 before and after, list put back |

**Why (read in the program):** the purchase first looks the item up in another list of the same loaded file, +0x18 with its number at +0x20 (map `77378909`, 26,696 rows of 0x40 bytes: what an item consists of, for a car the places for its parts). The function at +0x33397f0 searches it; if the key is missing, +0x2eb5cd0 writes exactly this code. Our key has no row there. PandaMart never needed one, since every car it sells is one of the game's own.

## Verdict

- **Price: passed** in both runs. An add-on can have any price, without a changed file.
- **Buying: not passed, not failed for good.** It needs a second row, in the list of items. The approval of 25 December names the price row only, so this waits for the user's word.
- The test save has no garage, so "car in a garage" can't be shown with it; the storage, where the player's other car stands, would be the place.
