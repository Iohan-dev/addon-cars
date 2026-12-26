# E009: what do single values of the type record do?

- **Questions (studies 4, 8, 10, 12, 13):** does the game still read these values, and what do they change?
- **Method:** Vitello copies, one value of the type record changed in each. `lab/fields.sh`, `tools/setfield.py`. Sets `ty1` and `ty2`, each run twice with the views right, far22, dash, eye, brake.
- **Control:** the other cars of the same run; `vitctrl` of E007.
- **Predictions, written before the runs:**

| Car | Changed | Prediction |
|---|---|---|
| `vittcha` | `wheelScale` 0.219 -> 0.4 | nothing: the wheel table sets the size (WHE-001) |
| `vittlod` | `lodDistances[0]` 15 -> 3 | at 5.6 m the medium level shows (as without `_hi`) |
| `vittdrt` | `dirtLevelMin` and `Max` -> 1 | the car spawns dirty |
| `vittwht` | `wheelType` sport -> muscle | nothing visible; changes the wheels a workshop offers |
| `vittins` | `instrumentType` of the Thrax | other dials or display |
| `vittvfx` | `vfxInfoName` of the Sanchez | exhaust smoke at another place, nothing in still pictures |
| `vitt240` | the unnamed 64-bit name 22220dd5 of the Thrax | unknown; a car without it exists (48 of 327 have none) |
| `vitt576` | batch-LOD name of the Thrax | from very far away the car looks like a Thrax |

## Results

Runs `ty11 ty21` and repeats `ty12 ty22`, all eight cars pass.

| Car | Seen in both runs | Prediction |
|---|---|---|
| `vittcha` wheelScale | no difference | right |
| `vittlod` lodDistances[0] | no difference at 5.6 m and 22 m | wrong |
| `vittdrt` dirt level | spawns clean | wrong |
| `vittwht` wheelType | no difference | right as far as seen; workshop not looked at |
| `vittins` instrumentType | not judged: the views dash and eye do not show the dials | open |
| `vittvfx` vfxInfoName | no difference in still pictures | right |
| `vitt240` name 22220dd5 | no difference to see; sound in E016 | open |
| `vitt576` batch-LOD name | no difference at 22 m | open: the prediction is about far greater distances |

**Limits:** the cars are placed by script. Dirt and other values may be used only for cars that the game places itself.
