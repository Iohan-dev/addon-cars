# E049: what do shots do to glass and body?

24 December 2026, build 1.0.2.1. Follows E019 (the shot left no mark on any car) and E021, E029 (glass in a crash).

- **Why the shots of E019 left no mark, most likely:** two mistakes of ours. `weapon_pistol` isn't in the game's weapon data (real names are like `weapon_smg_micro`), and the VISE notes (letilav0, `docs/re-deep/outfits-and-peds-tasks`) report that a shot owned by a person is never fired, while one owned by nobody is. Now: nobody as owner, weapon `5875b5dc` (the police sidearm of the same notes).
- **Cars:** `vitgqan` (Vitello copy with a wrong skin number in its panes, which stay whole in any crash), `vitgqbn` (copy whose panes break like stock), stock Vitello.
- **View `tryshot`:** one shot at the windscreen, one at the right side window, one at the door, then three more at the windscreen, 1.4 s apart. Logged each time: which of the ten windows are whole, health of engine and body.
- **Runs:** `sh1`, `sh2`.

**Limits, written before the runs**

| | |
|---|---|
| Counts | the stock car shows a mark or loses a window |
| A copy behaves like stock | marks at the same places in the pictures, the same windows whole after the last shot, in both runs |
| The skin number matters for shots | `vitgqan` differs from both others in the same way in both runs |

**Predictions, written before the runs:** the side window of the stock car and of `vitgqbn` goes at one shot, the windscreen shows holes or cracks and stays in. `vitgqan` keeps its side window and shows no cracks, at most a round mark.

## Results

`sh1` and `sh2` count: the stock car shows marks and loses a window. No exception, `packs.rpf` unchanged. Both runs agree:

| | Stock Vitello | `vitgqbn` (breaks like stock) | `vitgqan` (wrong skin number) |
|---|---|---|---|
| One shot at the right side window | gone | gone | whole |
| Four shots at the windscreen | white star at the first hole, then more cracks; stays in | the same | no mark at all |
| One shot at the door | small dent with a hole | the same | the same |
| Engine health after six shots | 0.989 | 0.989 | 0.989 |

As predicted, except that `vitgqan` doesn't even show a round mark. So a normal copy behaves like stock, and the skin number matters for shots as it does for crashes. That the first shot (E019) left nothing was our mistake: a weapon name the game doesn't have, and a person as owner.
