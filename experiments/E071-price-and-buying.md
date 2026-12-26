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

# Continued on 26 December: the second list

- **Approved by the user on 26 December 2026** ("yes, the same as the vitello"): our row in the item list too, in the running game's memory, test profile, scratch save, price 750,000. A third list isn't approved: if the game asks for one, stop.
- **What the row is** (`buy.rs`, `item_row`): the Vitello's row and its record of 122 places, both copied under the Furai's key. The list is used only if its 26,696 keys give the file's fingerprint `c4a42655997a4364`; otherwise nothing is written.
- **Money:** the scratch save has 17,261. The test player is given 750,000 with the title's own script call for items first (`bag.rs`).
- **Limits, written before the first run:**

| Runs | Passed, both | Failed |
|---|---|---|
| `bi1`, `bi2`: both rows, nothing bought | Furai 750,000, the 21 other prices as before, both lists back and equal to the file's | anything else |
| `bp1`, `bp2`: bought | exactly 750,000 less, exactly one Furai more in the free place of the storage, lists back, no exception | wrong amount, two or none of either |
| `bo1`, `bo2`: started from the save of `bp1`, `bp2` | the Furai stands in the same place, cash unchanged | gone, or the game doesn't load |
| `bn1`: the same save without our mods | what the game does with a car it doesn't know: written down, it is a risk for players and no condition for passing | |

At most three attempts at a cause.

## Results of 26 December, second list

| Run | Result |
|---|---|
| `bi1`, `bi2` | **passed twice:** both lists equal the file's (25,064 and 26,696 rows). With our two rows the Furai costs 750,000 like the Vitello, the 21 other items are unchanged. Afterwards both original lists are back, the item list again equal to the file's |
| `bp1` | bought nothing, stopped by itself: the 750,000 given to the test player never arrived, cash 17,261. Lists back, no exception |

**Why no money:** the title limits what each place for cash holds: 20,000 in the wallet, 400,000 in the BuckMe account of an early save (read in PandaMart's notes, Leering, MIT; its runs, not ours). One purchase takes its money from one place. So this save can't pay 750,000 at all, and neither can a player this early in the story.

**Changed before the next runs:** the buying is tested with our own row at 10,000 (`PHOENIX_PRICE`, as in `bu1`), which the save can pay. The price of 750,000 is shown by `bi1`, `bi2`. Limits for `bq1`, `bq2`: exactly 10,000 less, exactly one Furai more in the free place of the storage, lists back, no exception. Then `bo1`, `bo2` and `bn1` as planned, from their saves.

| Run | Result |
|---|---|
| `bp2` | as `bp1` |
| `bq1` | our row at 10,000, Vitello and 20 others unchanged. **Refused, code `b1362542`, for both kinds of cost.** Cash 17,261 before and after, no car, both lists back, no exception |
| `bq2` | the same |

**One step further than on 25 December:** the item list is passed (code `1ae73071` is gone). The new code comes from the next test in the same function (+0x2ed2440): +0x2ec3ca0 asks for mark 8 ("may be bought") of the item in the title's table of unlocks (pointer at +0xa922f90, a hash table with rows of 16 bytes; +0x6132a0 looks up the key, +0x6132b0 the mark). A key without a row is refused. Extended Shops (its source, facts only) names the same code "not unlocked for purchase".

**Stopped here, as agreed:** the table of unlocks is a third list, and only two are approved. What it would take: one more row in that table, in the running game's memory, for the Furai's key, taken out again at the end; or an answer to that one question for that one key, the way `item.rs` answers the item lookup.

## Verdict of 26 December

- **Price 750,000: passed** (`bi1`, `bi2`), with both rows.
- **Buying: not possible with two rows.** No money was ever taken and no car made. `bo1`, `bo2`, `bn1` weren't run, since there is nothing to load.


# Continued on 26 December, evening: the table of unlocks

- **Approved by the user on 26 December 2026** ("yes, add the furai to the third list"): one row in the running game's table of unlocks, test profile, scratch save, taken out at the end. A fourth list isn't approved.
- **Read in the program before the first run:** the table has a capacity (power of two), a number of rows and rows of 16 bytes: the key and the address of a record, whose first byte holds the marks. The game's own +0x2b24f80 adds a row (called by +0x93e830 when something is unlocked). No function was found that takes out one row. A save stores every row without mark 0x80; loading skips keys that have no row.
- **Way, `phoenix77gt/drive/unlock.rs`:** the game's own function adds the row, under the table's own lock; the Vitello's marks are written into it. The messages of +0x93e830 are left out, so nothing counts as newly unlocked. Taking out is our own code: clear the row, close the gap behind it. Its test goes through some thousand tables; with the rule for the gap removed the test fails. The row goes out **before** the save.
- **Left behind:** the row's record, one byte of the game's pool, stays taken until the game closes.
- **Limits, written before the first run:**

| Runs | Passed, both | Failed |
|---|---|---|
| `ur1`, `ur2`: three rows, nothing bought | the game's own answer to "may the Furai be bought" goes from no to yes and back; it costs 750,000; every other row of the table and the 21 other prices unchanged; at the end all three lists as before | anything else |
| `ub1`, `ub2`: bought at 10,000 | exactly 10,000 less, exactly one Furai more in the free place of the storage, lists back, no exception | wrong amount, two or none of either |
| `uo1`, `uo2`: started from the saves of `ub1`, `ub2` | the Furai stands in the same place, cash unchanged | gone, or the game doesn't load |
| `un1`: the save of `ub1` without our mods | no condition; written down as a risk for players | |

At most three attempts at a cause.

**Added after `un1`, before they ran:** `un1` has no view into the inventory. `un2`: the save of `ub1` with another add-on set (`startup-control`, no Furai, nobody answers for its item); lists the cars, then saves. `un3`: the save of `un2` with the Furai back. No condition for passing; the question is whether a player who removes the mod for a while loses the car.

## Results of 26 December, table of unlocks

`startup-furaiprice`, scratch save with 17,261 in cash. All nine runs ended normally, no exception; `packs.rpf` unchanged (`un1` doesn't compare it itself, the check at the start of the next run does).

| Run | Result |
|---|---|
| `ur1`, `ur2` | **passed twice, the same numbers:** the table has 28,028 rows, 24,543 of them with mark 8; the Vitello's marks are `8e`. With our row 28,029 rows, "may the Furai be bought" goes from no to yes, price 750,000. No other row of the table changed, nor the 21 other prices. Afterwards all three lists as before |
| `ub1`, `ub2` | **passed twice:** the request ends in state 5, code 0. Cash 17,261, then 7,261: exactly 10,000. One Furai more in the free place `1142580e` of the storage. Unlock row out, save accepted, lists back |
| `uo1`, `uo2` | **passed twice:** after a new start from these saves the Furai stands in the same place, cash 7,261. The prices and the unlock row weren't put in for this; only the item lookup was answered |
| `un1` | the save loads without our mods, 60 s without a fault |
| `un2` | **the game drops the car while loading** when nobody answers for its item: one car instead of two, cash still 7,261 |
| `un3` | saved like that and loaded with the mod again: the car stays gone |

The marks `8e` contain 0x80, which a save leaves out. So our row wouldn't have got into a save anyway; the order stays, because another donor's marks may differ.

## Verdict, table of unlocks

- **Buying: passed.** Three rows in memory are enough: price, item, unlock. `bq1`/`bq2` against `ub1`/`ub2` differ in the third row only.
- **Risk for players:** loading and saving once without the mod loses the car, and the money isn't given back. A shop mod has to say so.
- **Not shown:** paying 750,000 (this save can't hold it), taking the bought car out and driving it, a garage, delivery (the save has no garage). Buying ran as a test call, not in a shop a player can use.
