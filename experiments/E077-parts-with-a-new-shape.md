# E077: workshop parts of our own, with a shape of their own

- **Question:** can an add-on car get a new part (own shape, own name, own price) that the game's workshop shows, sells and fits, and that is still on the car after loading?
- **Known before:** a copy of a stock part works as an add-on's own part (E040), also with moved vertices (E062, E065), but it used up a spare car's records. The workshop lets add-on cars in and sells them the donor's parts (E076).
- **New tool:** `tools/addparts.py`. It takes the three files of a stock part, keeps their collision and damage cage, puts a mesh from a `.glb` into them at three distances, and adds the part, its element and its model record to the vehicle table. All other records stay as they are; the tool compares them.
- **Test part:** `testwing`, a wing out of boxes: blade 1.80 m wide at 1.00 m above the car's origin, two end plates, two black feet. It follows the stock part `vitello_spoiler_01`. Car: the Furai's test copy `startup-pa1`, not the one the user drives.

**Limits, written before the runs** (each kind twice, one change at a time)

| Runs | What | Passed in both | Failed |
|---|---|---|---|
| `pa1 pa2` | part put on and taken off by the game's own call, view `tryparts`; stock spoiler as control | wing seen whole, blade in the car's paint and level above the tail, black feet; gone when taken off; no exception | not seen, torn, elsewhere, or an exception |
| `pm1 pm2` | the same part in the workshop's menu, still with the stock part's item | listed under Spoiler, bought, money down by the shown price, wing on the car outside | not listed, not fitted, other sum |
| `pn1 pn2` | own item: own name and own price through rows in the three lists | our name and price shown, exactly that sum taken; prices of the other spoilers as in `pm1`; rows gone at the end | stock name, other sum, other prices changed |
| `ps1 ps2` | saved with the part, game started again | the part is on the car | part gone |
| `pc1 pc2` | crash at the airport beside a stock Vitello with its own spoiler | no exception; the part stays or comes off as the stock one does | exception; part left in the air |

## Results

Runs of 27 December 2026, no exception in any of them; the user's own saves and `packs.rpf` unchanged after each.

| Runs | Result |
|---|---|
| `pa1`, `pa2` | no pictures: a fault of the test, not of the part. Not counted |
| `pa3`, `pa4` | the part goes on and comes off by the game's own call, but its shape flies about and looks different in every picture |
| `pg1`, `pv1`, `pv2`, `pv3` | looking for the cause: the head of a stock part's triangle lists says "all corners on one joint" (bits 29 and 30), ours didn't (MES-005) |
| `pa5` | the same part with both bits: whole, blade in the car's paint and level, black feet; gone when taken off |
| `pm1` | listed under Spoiler and bought with the stock part's item, at the stock price |
| `pn1`, `pn2` | "Test Wing $1,234" listed, bought, exactly 1,234 taken, on the car after leaving; prices of the other spoilers unchanged |
| saving | done with the bought Furai instead of `ps1`, `ps2`: the part is there after a new start, twice (E078) |
| `pc1`, `pc2` | the car hit nothing in the 6 s of the run. Not counted; repeated with more time as `pc3`, `pc4` |
| `pc3`, `pc4` | hard crashes (Furai and Vitello at 0 to 0.06 engine health, three parts off each): no exception, the own wing stays whole and in place on both, like the car around it. **Passed** |
| `pa6` | second run of `pa5`: the same part, whole, on and off by the game's own call. **Passed** |
