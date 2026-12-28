# E086: our cars stand in the garage of the test save

28 December 2026, build 1.0.2.1.

- **Known before:** a bought add-on and its parts survive saving and loading while a mod answers for their items (E078, BUY-003). A bought car is let into the workshop, a spawned one with an advanced tracker isn't (E076, WOR-005). The test save has free places in three garages.
- **New:** each car of ours gets a shop item of its own when it is built (`tools/shopitem.py`; the set's `index.json` keeps item, donor and price). `run.py` answers for the items of every car in the set. `garage.sh SET` buys the cars, one run each, loads the save once more, counts them, and keeps the result as `build/saves-garage`.
- **Prices:** Furai 750,000 (the price of its donor); i8 136,500, the US list price of the 2015 model year without delivery (BMW's update for that model year names 137,450 with 950 for delivery; the 135,700 of the first announcement is for 2014).
- **`play`** starts from this save and keeps the progress in `build/saves-play`; `--fresh` starts over and keeps the old progress as `saves-play.before`. The person's own saves are only read, for the check at the end that nothing touched them.
- **Not bought:** a stock Vitello. It was meant for testing a new part on it, and that part doesn't work yet (E080).

| Question | Passed | Failed |
|---|---|---|
| 1. Bought (`garage.sh startup-both`) | each car paid exactly, in a place of its own, save accepted; after a new start both are there | wrong amount, a car missing, exception |
| 2. Tracker | no advanced tracker on the bought cars | `23c538be` holds one |
| 3. Progress of `play` | a second start has what the first one left | anything lost |
| 4. Getting into the garage and driving out, 3 attempts | the player sits in our car on the street | not reached: left to the user, the spawn buttons stay |

## Results
**1. Bought: passed.** `garage.sh` with the final set, now `startup-garage` (runs `ga12280920-*`, 28 December):

| Run | Cash before | Paid | Cash after | Place |
|---|---|---|---|---|
| i8 | 2,884,134 | 136,500 | 2,747,634 | the free place in `b614395b`, a garage for one car |
| Furai | 2,947,634 | 750,000 | 2,197,634 | the free place in `87d55cde`, a garage for two |
| new start | | | | six cars instead of four, both of ours in their places |

The 200,000 more before the second purchase are the game's interest, paid at every start of this save (E078). No exception.

**2. Tracker: passed.** Both cars carry `23c538be:37055c7c`, as three of the player's four other cars do, so nothing of an advanced tracker is left on them (the fourth has `53511513`, not looked into). Whether the workshop's door lets them in is for the player to see; for a bought car it did in E076.

**3. Progress of `play`: passed.** `play` was started twice as a player starts it, only on the test workspace, without sound and with an end after two minutes. The first start took `saves-garage`, the second one what the first had left; every end kept the new state and one older one. The person's own saves and `packs.rpf` stayed as they were. The other cases (`--fresh`, a run without saves, a stop in the middle of the copy, two starts at once) are covered by the 15 tests in `test_run.py`.

**4. Driving out of the garage: not reached.** This save starts with the player in a parked car on a street, with no garage in sight, and nothing we read tells where on the map the two garages lie. Finding them by pressed keys isn't possible in a useful time, so this stays with the player. The spawn buttons stay as the second way.
