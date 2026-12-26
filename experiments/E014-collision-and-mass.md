# E014: what do the collision links and the inertia numbers of the model file do?

- **Question (study 3):** which records of the collision block does the game need, and does the inertia stored in the model file count, or only the handling file?
- **Method:** Vitello copies with one group of numbers changed in the base file (`tools/edits.py`, `lab/edits.sh co1`). `lab/measure.py` for driving numbers.
- **Control:** `hd13` control numbers (E010, same views) and the other two cars of the same run.
- **Runs:** `co11 co12`, views right, sprint, circle, crash, after.
- **Predictions, written before the runs:**

| Car | Change | Prediction |
|---|---|---|
| `vitkmas` | the four inertia numbers of the model file ×3, inverses to match | no change in 0–20 m/s; turns into the circle later; or no change at all if the handling file decides |
| `vitkhit` | the numbers for "what each part hits" set to 0 | the car falls through the ground or nothing hits it |
| `vitkshp` | the hashes that link shapes to joints set to 0 | driving normal; the crash loosens no panel and the wheels' shapes stay in place |

## Results

Runs `co11` and `co12`, 23 December, the same both times. All three cars stay inside the range of equal cars (E010, E011): 0 to 20 m/s in 1.9 to 3.1 s, full-throttle circle 11 to 12 m, braking 15 to 25 m/s2.

| Car | Seen | Prediction |
|---|---|---|
| `vitkmas` inertia x3 | drives and turns in like the control | right in its second half: the number in the model file has no effect we can see |
| `vitkhit` what each part hits = 0 | stands on the ground, hits the block, dents | **wrong** |
| `vitkshp` shape hashes = 0 | drives normally; after the crash its panels stand open 0 to 6 degrees only | right for driving. The panels can't be told from the control, whose crashes vary as much (DAM-008) |

**Limits:** flat ground, one kind of crash. Shots, people and other cars were not tried against `vitkhit`.
