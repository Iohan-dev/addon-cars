# E005: what does the game do with the joint count stored before the joint list?

- **Found by:** E002. In the first shuffled cars the wrong record stood before the joint list. In `_hi` its first bytes read `ff 00 01 00`, so its low 16 bits are 255. Both front wings and the red strip of the tail lamps were missing (joints 304 to 307, 315 and 316), and the game crashed when it unloaded the car.
- **Question:** is the 32-bit number 16 bytes before the joint list the limit for drawing?
- **Prediction (written before the runs):** a copy in which only this number in `_hi` changes from 329 to 255 loses the same parts near the camera, and only those. Everything on joints 0 to 254 stays.
- **One change:** `copycar.py ... --write=_hi:0x100:ff00` (`4901` becomes `ff00`). No other byte differs; `stagecopy.py` proves this.
- **Control:** the unmodified copy in the same run.

## Result

| Run | Wings and tail lamps | Unloading |
|---|---|---|
| `j255a1`, `j255a2` | present, like the control | no crash |

- **The prediction was wrong.** The number before the joint list does not limit what is drawn. That the wrong number in the first shuffled cars happened to end in 255 was chance.
- **What remains true:** the shuffled cars that kept the number with its list no longer crash when they are unloaded. The unload code walks that many joints. A number that is too small, like 255, does no visible harm; one that is far too large runs into foreign memory.
- The missing wings have another cause; see E002.
