# E083: the BMW i8 buys one of its own parts in the workshop

- **Known before:** the workshop lists, sells and fits own parts on the Furai (E077). The i8 came through the guide alone, with eight parts of its own; none was bought in a workshop yet.
- **Set `startup-cars`:** i8 and Furai together. The i8 drives into Euroform Automotive and buys from the spoiler page.
- **Limits, written before the first run, both `ih5` and `ih6`:**

| Passed | Failed |
|---|---|
| the page shows the i8's three spoilers with their own names and prices (850, 2,400, 3,900) and none shaped for the Vitello; exactly the shown price taken; the part on the car after leaving; no exception | a part missing or under a wrong name; another sum; no part on the car; exception |

## Results

Runs of 27 December 2026, no exception; the user's own saves and `packs.rpf` unchanged after each.

| Run | Bought | Bank balance |
|---|---|---|
| `ih5` | "Track Wing" at 2,400 | 863,000 -> 860,600 |
| `ih6` | "GT Wing" at 3,900 (one step further, so that the page's last part is seen too) | 863,000 -> 859,100 |

- The page has four entries: "Stock", "Rear Lip" 850, "Track Wing" 2,400, "GT Wing" 3,900. No Vitello part is left in it, and the car is named "BMW i8 (2015)".
- The bought wing is on the car after it leaves the workshop, in both runs. **Passed.**
- **Not bought:** the other six parts (rear lip, two splitters, diffuser, skirts, roof scoop). Their rows are in the lists with their prices; each was seen on the car by the game's own call.
