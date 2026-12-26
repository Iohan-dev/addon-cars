# E035: can an add-on have a shop item of its own?

24 December 2026, build 1.0.2.1. Follows E022, where our own key was not a valid item.

- **Q1** What is a car's item made of, and where does it stand?
- **Q2** Does the game take our key for an item if the test mod answers its item lookup for it, with no archive touched?
- **Q3** Does such an item also have a price?

## Read before the runs

- `catalog.py fc4e8c1a`: the Vitello's item stands in three of the four item files of `pack/story000/story000.rpf`: one row in the main table (22,412 items; three tags, two of them the item itself), a price row (750,000, and a second value of 43,750), a row of sell prices (seven values), a list of the parts it comes with, and two award rows. It stands in **no** shop list; neither does the Phoenix.
- Code: +0xb1ed80 looks a 32-bit key up in the item manager's sorted table (rows of 0x68 bytes at +0x58, count at +0x60) and answers with the row, or nothing. 129 places call it.
- Public notes (VISE, clothes only): a copied row given out at this lookup makes a new item valid; prices are read from another table without this lookup; items in a save that the game doesn't know are dropped when it loads.

## Test

`phoenix77gt/drive/item.rs`: if the lookup finds nothing for our key, it answers with a copy of the donor's row under our key. Set `it1` as in E022 (`vititmo` has the key `a8b2c974`), view `tryitems`: donor, own key, a made-up number.

| Run | Lookup answered |
|---|---|
| `it21`, `it23` | yes, own key = copy of `fc4e8c1a` |
| `it22` (control) | no |

**Predictions, written before the runs**

1. The own key is valid in `it21` and `it23`, not in `it22`.
2. It has no price, since prices stand in another table.
3. The made-up number stays invalid in all three.

**Limits, fixed before the runs**

- Passed: 1 and 3 hold in all three runs, no exception, archives unchanged.
- Failed: the own key stays invalid in both runs although the lookup was asked for it (counted by the mod).
- Doesn't count: the donor's key is invalid, or the lookup was never asked for our key.

## Results

| Run | Lookup answered | Donor `fc4e8c1a` | Own key `a8b2c974` | Made-up `12345678` |
|---|---|---|---|---|
| `it21` | yes, asked for 2 times | valid, cost call says 3 | **valid**, cost call says 0 | not valid |
| `it22` (control) | no | valid, 3 | not valid, 0 | not valid |
| `it23` | yes, asked for 2 times | valid, 3 | **valid**, 0 | not valid |

No exception, `packs.rpf` unchanged. **Passed**, all three predictions hold: a mod can make the game accept an item of an add-on's own without touching an archive. It has no price and stands in no shop.

The Vitello's item has three price rows (`catalog.py fc4e8c1a`), so the cost call probably counts them; it is not the price itself (750,000).

**Not tried:** a price. Prices are read from a table of their own (at +0xabb9aa8, +0x30, rows of 0x28 bytes) that this lookup doesn't reach, and a purchase also asks for unlocks (+0x2ec3ca0) and for the list of the store (+0x3e9b220). A row of ours would have to be put into the game's live table, which needs the user's word first. So does a save with a bought add-on.

