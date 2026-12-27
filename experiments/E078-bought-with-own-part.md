# E078: buy the Furai at its real price, with a part of our own, save and load

- **Known before:** buying works with three rows in memory, shown at 10,000 (E071). A part of our own is sold in the workshop at its own price (E077). A save drops an item when nobody answers its lookup while loading (E071, `un2`).
- **Where an owned car keeps its parts** (read from the save's four cars, run `bl1`): each fitted part is an item of its own below the car's item, in a place that depends on car and kind of part. The places are the second number of each row in the car's item record (`catalog_price_sp`, map `77378909`), and the kind of an item (sixth number of its row in `catalog_sp`) names the places it fits. For the Vitello, and so for a car with a copy of its record, spoilers go to `032abf7e`.
- **Set `startup-pb1`:** the Furai with a shop item of its own (`da043ef5`) and the test wing (item `b9634a92`, 1,234).
- **Save:** the user's end-of-story save, scratch copy; its largest stack of cash is 1,000,000.
- **Limits, written before the first run, both pairs:**

| Runs | Passed | Failed |
|---|---|---|
| `bw1`, `bw2`: bought at 750,000 and the wing at 1,234 | cash exactly 751,234 less; one Furai more, in the free garage place, with `032abf7e:b9634a92` below it; save accepted; no exception | another amount, two or none of either |
| `bx1`, `bx2`: started from their saves | the same car in the same place with the same part, cash unchanged | car or part gone, or the game doesn't load |
| `by9`: the save of `bw1` without the part's row answered (Furai answered) | no condition: does the game keep the car and drop the part only? A risk for players, written down | |

## Results

Runs of 27 December 2026, none with an exception; the user's own saves and `packs.rpf` unchanged after each.

| Run | Result |
|---|---|
| `bw1`, `bw2` | cash 2,884,134 -> 2,134,134 (750,000) -> 2,132,900 (1,234); five cars instead of four, the new one in place `2255fa35`, with `032abf7e:b9634a92`; save accepted; the three lists back to their stock rows; no other unlock changed |
| `bx1`, `bx2` | after a new start the same Furai stands in `2255fa35`, wearing `b9634a92`; cash 2,332,900 |

- **Bought and paid exactly: passed**, both runs.
- **Car and part after loading: passed**, both runs. The 200,000 more in cash are the game's own "BuckMe" interest, which it pays in every run of this save, also without our mods' purchase (pictures of `i8day`, `tw1`). So "cash unchanged" holds only apart from that.
- **Without the part's row (`by9`):** the car stays in its place, its part `b9634a92` is gone from it (only the licence plate `23c538be` is left), no exception, cash as before. So a player who removes a mod with own parts keeps the car and loses the parts.
- **Not tested:** walking into the garage and driving the car out. The program's own call for it (`0xE964952958DEF7B3`) takes a block of data whose fields we don't know, so this is left to a player.
