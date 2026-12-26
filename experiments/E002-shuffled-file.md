# E002: does the game accept a model file whose records are all in another order?

- **Question:** is the byte map right about every pointer, also in the eyes of the game?
- **Prediction (written before the runs):** the car behaves like the control: it loads, drives, opens its lids and takes the same damage. A pointer the map misses would point into the wrong record, and would show as a crash, a torn mesh or a broken part.
- **One change:** `copycar.py ... --shuffle=1`. All pieces of the three files except the root move (about 1,800 to 2,400 each), and every pointer is rewritten. No other byte differs. `stagecopy.py` proves this before it accepts the car.
- **Control:** the unmodified copy and the stock Vitello in the same run.


## Result

The prediction failed three times, each time for another reason. Each was a rule the map did not know:

| Runs | What happened | Rule found |
|---|---|---|
| `shufa1`, `shufb1`, `shuf2a1`, `shuf2b1` | crash while loading, `+0x4da6315`, a number read as a pointer | the shader group's head is 0x40 bytes; at +0x30 stands a second list, read until its zero entry |
| `shuf3a1`, `shuf4a1`, `shuf4b1` (not `shuf3b1`) | crash on unloading, `+0x4fb0715` | the number of joints stands 16 bytes before the joint list and belongs to it (ANA-003) |
| the same and `shuf5a1`, `shuf5a2` | front wings missing, in some runs a front wheel missing or torn into spikes; engine health falls while driving | no record may cross the seam between the two blocks the game loads (ANA-004, E006) |

`shuf3b1` crashed at a third place, `+0x4df380e`, after its last crash test and before unloading. That is not explained by itself; the torn records are the likely cause.

How the third was found: shuffling one file at a time showed that only the base file matters (`tiers1`). Shuffling only its collision and damage records crashed the game (`kinds1`), on a record that began 32 bytes before a 64 KiB boundary.

A wrong turn: all missing parts hang on joints above 255, and the wrong joint count ended in 255. That fitted well and was still chance; experiment E005 refuted it.
