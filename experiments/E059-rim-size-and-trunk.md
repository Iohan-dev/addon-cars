# E059: rim size, and what a trunk offers

25 December 2026, build 1.0.2.1. Two things the user knows from playing: a larger rim from the auto shop leaves the car's height alone and only makes the tyre's wall thinner; and a trunk lets the player choose a loadout or stow stash bags.

## Rim size: read before the runs

The slot `wheel_rim_size` (39d5e253) has 39 shared parts in `_common/wheel_rim_sizes`. Each names one feature record: 36 carry `rimRatio` from 0.50 to 0.90, three carry `rimSize` 0.6, 0.8 and 1.0. The Vitello's looks use 0.73 to 0.82. So the rim is a share of the tyre, and the tyre itself isn't named in these parts.

**Prediction:** with the parts 3ecc3497 (0.50) and 30f7ca29 (0.90) the rim changes, the tyre and the hub don't, on the stock Vitello and on the Furai alike.

**Limits, written before the runs.** `rza1`, `rza2`: part 0.50, `rzb1`, `rzb2`: part 0.90, each on the Furai and the stock Vitello, pictures `wheelfr` before and `wheelfl` after the part is fitted.

| Result | Limit, both runs, both cars |
|---|---|
| Passed | the rim is visibly smaller at 0.50 and larger at 0.90; the hub's height and the tyre's radius stay within 5 mm of the same car before; the tyre's wall is thinner at 0.90 |
| Failed | hub or tyre moves by more, or nothing changes on the add-on while it does on the Vitello |
| Doesn't count | the slot doesn't report the part, or the Vitello shows no change |

**Passed, all four runs, both cars** (`rza1`, `rza2` with 0.50, `rzb1`, `rzb2` with 0.90). The slot reports the part. The rim, and the brake disc with it, is drawn small at 0.50 and large at 0.90, with a thick and a very thin tyre wall. The hub stays at the same height in the car to the millimetre (0.018 m in every reading), and the tyre's lower edge in the picture moves by at most one pixel, about 1.2 mm, between small and large rim. So it is as the user said: the rim size changes the tyre's wall, not the car's height, and it works on the add-on without anything added to it.

## Trunk size: read before the runs

realistic-trunks (Tokochev23, 1.0.1, facts only) reports five trunk sizes, chosen by a field of the car's record at +0x138 when loaded; empty means the medium one. In the files that is field `90fd77d1` of the type record. One function (+0x3706f50) turns it into the number of places, less one:

| Value | Stock types | Examples |
|---|---|---|
| empty or effb6d24 | 172 and 37 | saloons; boats, lorries and bikes leave it empty |
| 5a35c197 | 56 | sports cars: Vitello, Emerus, Furia, Phoenix, Deviant |
| a53b57a1 | 50 | pickups and off-roaders |
| f8c87d86 | 12 | vans |
| 141d3563 | none | known to the program only |

The project's source gives 2, 3, 4, 6 and 10 bags. **Prediction** from which cars use them: 141d3563 = 2, 5a35c197 = 3, effb6d24 = 4, a53b57a1 = 6, f8c87d86 = 10.

**Limits, written before the runs** `tka1`, `tka2`: four Vitello copies, one per value other than the Vitello's. The test mod asks the title's own function once per car. Passed: every copy answers the predicted number in both runs, and the Furai the same as the Vitello (3) in the runs of E058. Failed: the copies answer the Vitello's number.

**`tka1`, `tka2`: the field decides, but my numbers were wrong.** Both runs give the same answers, so the number follows the field and not the car (four copies of one car). By the limit above the test did not pass as written, because three of the five predicted numbers hold and two don't:

| Value | Predicted | Free places reported |
|---|---|---|
| 5a35c197 (Vitello, Furai) | 3 | **2** |
| effb6d24 | 4 | 4 |
| a53b57a1 | 6 | 6 |
| 141d3563 | 2 | **8** |
| f8c87d86 | 10 | 10 |

So 5a35c197, the sports cars' value, is the smallest, and 141d3563, which no stock car uses, lies between pickups and vans. The function takes the places of an item that stands for the size, less one, plus the change for what already lies in the trunk; the numbers are what it reports for a car that has just been spawned. The items stand in the game's price file with 3, 5, 7, 9 and 11 places, exactly one more than reported (`tools/trunksizes.py`, looked up after the runs). Nobody has put a bag into these trunks yet, so that the game accepts as many as it reports is not shown.

## Trunk choices: loadout and stash bags

**Seen in older pictures (`ld11`, 24 December):** at the open nose trunk the stock Vitello and its copy both show a pistol, cash and "Clear trunk". Neither offers a loadout or a place for a bag. So the choices the user knows from the game are missing on the stock car too, in this test.

**Guess:** they belong to a car that counts as the player's own. The title has a call for that (`SET_VEHICLE_HAS_BEEN_OWNED_BY_PLAYER`, 0x12C6863A44A5C057, by its public name).

**Runs, written before them:** `nl1`, `nl2` as they are, `tow1`, `tow2` with that call before the trunk is opened (`PHOENIX_OWNED=1`); Furai (`startup-fx3`) and stock Vitello.

- Furai as good as stock: the same prompts as the Vitello in the same run, both runs.
- The guess holds: the stock Vitello offers something in `tow1` and `tow2` that it doesn't in `nl1` and `nl2`.
- If nothing changes on the stock car, the call isn't what decides, and the user is asked in which car and place they see the choice.

**`nl1`, `nl2`, `tow1`, `tow2`: the guess is wrong.** With and without the call the stock Vitello shows the same: a pistol, cash, "Clear trunk", never a loadout or a place for a bag. So being marked as the player's isn't what decides, and by the limit set above the user is asked where they see the choice. The Furai's prompts to close and to clear the trunk work in all four runs, but nothing lies in it; that is a fault of the Furai, see E058.
