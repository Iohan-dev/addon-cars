# E016: which record gives a car its sound?

- **Question (study 13):** the field `audioNameHash` is empty in all 327 types. Does the game take the sound from the type's name, or from another field?
- **Method:** Vitello copies with one field changed (`lab/fields.sh so1 so2`). The game's own sound is recorded, muted, while the car revs on the spot (`PHOENIX_SOUND=1`, view `rev`), then compared by `lab/sound.py`.
- **Control:** `vitsctl`, `vitsct2` (copies without change), and the stock Vitello and Sanchez in the same run.
- **Runs:** `so11 so12` (control, name = vitello), `so31 so32` (name = sanchez, field `22220dd5` of the Sanchez), `so21 so22` (fields `27b00dc1`, `6d78782f` of the Sanchez, class motorcycle).
- **Predictions, written before the runs:**
  1. The unchanged copy sounds different from the stock Vitello (a general engine), because no sound record is found under its new name. If it sounds the same, the link is a field we copied.
  2. `audioNameHash = vitello` brings the Vitello's sound back; `= sanchez` gives a motorcycle.
  3. Of the three fields without names, at most one changes the sound. The class changes nothing audible.
- **Limits:** two recordings of the same car must be more alike than two different cars, else the method can't tell and the question stays open.

## Results

First run `so11`. Difference of the recorded spectrum in dB, for idle / revs / horn:

| Pair | Difference |
|---|---|
| plain copy : copy with `audioNameHash = vitello` | 4.0 / 3.7 / 5.5 |
| plain copy : stock Vitello | 6.4 / 6.6 / 5.8 |
| stock Vitello : stock Sanchez | 4.2 / 5.8 / 10.5 |

A stock Vitello differs less from a motorcycle than from its own copy at idle. By the limit set above, the method can't tell cars apart yet; no conclusion. Idle is about -48 dB for the stock cars and -37 / -34 dB for the copies, which may be an effect of the order of the cars. `so12` repeats it.

Runs `so12`, `so21 so22`, `so31 so32`, 23 December. The limit is not met: the same car in two runs differs by 3 to 9 dB at idle and 3 to 6 dB while revving, as much as two different cars. Only the motorcycle repeats itself (1.9 / 0.9 dB), and it stands apart from the cars in every run (5 to 9 dB).

| Same car, two runs | idle | revs |
|---|---|---|
| `vitssan` name = sanchez | 5.0 | 4.4 |
| `vits240` field `22220dd5` | 5.5 | 5.2 |
| stock Vitello | 5.6 | 6.4 |
| stock Sanchez | 1.9 | 0.9 |

One thing can be said, with care: `vitssan` stays 6 to 8 dB away from the real Sanchez in both runs, so the name `sanchez` in `audioNameHash` did **not** give a motorcycle's sound as clearly as the motorcycle itself. Whether it changed anything can't be told.

**Predictions 1 to 3: not decided.** Three rounds used, method unfit. What it would take: a person who listens, or finding the sound object of a car in memory.
