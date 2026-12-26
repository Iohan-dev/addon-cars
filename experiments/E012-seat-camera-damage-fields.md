# E012: layout, camera offset and damage scales of the type record

- **Questions (studies 7 and 11):** does the layout alone decide how people enter and sit? What does the first per-view camera offset move? What do the two damage scales do?
- **Method:** Vitello copies with one field changed (`lab/fields.sh`, set `sd1`). Views dash, eye, first, out, in, in2, in3, crash, after.
- **Predictions, written before the runs:**

| Car | Changed | Prediction |
|---|---|---|
| `vitlayt` | layout of the sedan asterope2 | other way of entering, upright pose; the seat stays, so the head comes closer to the roof |
| `vitpovc` | camera offset 81257757 up by 0.43 m | first-person view 0.43 m higher |
| `vitdmap` | `damageMapScale` 0.6 -> 0 | no dents after the crash |
| `vitdofs` | `damageOffsetScale` 0.8 -> 0 | dents smaller, or no loose panels |

## Results

First run `sd11`, all four cars pass:

| Car | Seen | Prediction |
|---|---|---|
| `vitlayt` layout of asterope2 | the hips sit 14 cm higher and 11 cm further back, the head comes out through the roof | right, and stronger: the layout also moves the hips, not only the pose |
| `vitpovc` offset 81257757 up 0.43 m | the game's own first-person view sits that much higher and looks over the car; everything else equal | right |
| `vitdmap` damageMapScale 0 | dents, loses bumper parts, engine 0.59 left | **wrong** |
| `vitdofs` damageOffsetScale 0 | the same, engine 0.54 left | **wrong** |

**For producers:** the first-person view can be raised or lowered by data alone, without moving the steering wheel (compare SEA-002).

Second run `sd12`: the same for all four cars. Hips and head sit where they sat in `sd11`, the view of `vitpovc` looks over the car, and both cars without damage scales dent and lose parts.
