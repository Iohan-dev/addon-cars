# E003: does the donor's name inside an add-on's handling file crash the game?

- **Question:** why does the game sometimes crash at `+0x1c3a4de` when a stock car follows an add-on made from it (LOA-005)?
- **What was seen before:** five separate runs crashed, all at this address, all with the donor's name hash in a register. The code there looks up a handling table in a list of loaded handling files, by the 64-bit hash of a name. The add-on's `_handlinginfo` file still holds the donor's hash at file offset `0x3fc8`; its `_vehicleinfostr` file holds its own.
- **Explanation to test:** the add-on's file is listed under the donor's name. When the add-on is unloaded, the list keeps pointing at freed memory, and the stock car then reads it.
- **Prediction (written before the runs):** with the donor's hash, a run that spawns add-on and donor in turn, clearing each car away, crashes at the same address before it ends. With the add-on's own hash the same run ends normally.
- **One change:** the eight bytes at `0x3fc8` of `vitctrl_handlinginfo.zmt`.
- **Control:** the unmodified Vitello copy as Vehicle Forge builds it.
- **Test:** `alternate.sh NAME SET 4`: copy, stock Vitello, copy, ... eight cars, twice per set.

## Result (build 1.0.2.1)

| Run | Name in the handling file | Cars spawned | End |
|---|---|---|---|
| 1 | donor's | 3 of 8 | hung thread, write to 0 at `+0x2215c35` |
| 2 | own | 8 of 8 | normal |
| 3 | donor's | 6 of 8 | read of freed memory at `+0x1c3a4de` |
| 4 | own | 8 of 8 | normal |

The prediction holds, except that run 1 stopped at another address. Freed memory that is used again can fail in more than one place, so this fits, but it is not proven for run 1.
From here on the control car has its own name in the handling file (`tools/ownname.py`, set `startup-ownname`).
