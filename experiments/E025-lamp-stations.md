# E025: does a lens need its station address and part number to glow?

- **Question (study 10):** stock lamps glow through a surface with part number 11 and a station address (LAM-006). The Furai's lenses have neither and stay dim (LAM-002). Is that the cause?
- **Method:** Vitello copies with the left headlamp and the middle brake lamp changed in all detail levels (`lab/edits.sh la2`, op `lamp`), views front, rear, beam, brake.
  - `vitlamu`: address set to (0, 0), as on the Furai
  - `vitlamp`: part number 60 in place of 11, as on the Furai
- **Control:** `vitlctm`, a plain copy; and in every car the right headlamp and the outer brake lamps, which are unchanged.
- **Runs:** `la21` by day (useless, no lamp can be judged), `la21n` at 22:00 (`PHOENIX_CLOCK=22:00`), `la22` at 22:00 (queued).
- **Predictions, written before the runs:** the changed lamps of both cars are clearly darker than the unchanged ones; light on the ground stays (LAM-001).
- **Not tested here:** the shader itself. The Furai's lenses also use another one.

## Results

`la21n` and `la22`, 23 December, the same both times:

| Car | Left headlamp | Prediction |
|---|---|---|
| `vitlctm` | white glow, bright | |
| `vitlamu` (address 0, 0) | same as the control | **wrong** |
| `vitlamp` (part 60) | as bright, but **green like the car's paint** | **wrong** (not darker) |

Light on the ground is the same in all three, as predicted. The middle brake lamp can't be judged: it is not seen lit in the control either.

**Learned:** the part number colours the glow. The address is not needed for a lamp with one point. Neither explains the Furai's dim lenses; the shader is the next suspect.
