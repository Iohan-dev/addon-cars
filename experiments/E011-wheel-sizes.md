# E011: what does each of the six wheel numbers do?

- **Question (study 4):** the wheel table holds width, radius, rim width, rim radius and two unnamed numbers per wheel. What does each change, in looks and in driving?
- **Method:** Vitello copies with one number changed on all four wheels. `lab/control.sh` with `--sizes`. Sets `wh1`, `wh2`; views right, wheelfr, sprint, crawl, circle.
- **Predictions, written before the runs:**

| Car | Changed (front / rear) | Prediction |
|---|---|---|
| `vitwhwd` | tyre width .255 / .335 -> .5 / .6 | wider tyres; same driving |
| `vitwhtr` | tyre radius .331 / .36 -> .25 / .27 | smaller wheels, car sits lower |
| `vitwhbg` | tyre radius -> .45 / .48 | larger wheels, car sits higher |
| `vitwhrw` | rim width -> .1 | narrower rim |
| `vitwhrr` | rim radius .231 / .252 -> .12 | small rim in a thick tyre |
| `vitwhbw` | fifth number .027 -> .1 | thicker brake disc |
| `vitwhbr` | sixth number .16 -> .08 | brake disc of half the size |

## Results

### First run `wh11`

| Car | Result | Prediction |
|---|---|---|
| `vitwhwd` tyre width | not visible from the side; driving the same, circle 11.9 m | driving right, looks open |
| `vitwhrw` rim width .1 | the rim is drawn narrower, so the brake disc shows behind it | right |
| `vitwhrr` rim radius .12 | the rim looks the same; a bright edge shows on the tyre | **wrong** |
| `vitwhbr` sixth number .08 | brake disc of half the size | right |

### First run `wh21`

| Car | Result | Prediction |
|---|---|---|
| `vitwhtr` tyre radius .25 / .27 | wheels look the same, car sits the same; drives like the others (41.9 m/s, circle 11.9 m) | **wrong** |
| `vitwhbg` tyre radius .45 / .48 | same picture; slightly slower (38.9 m/s), within the control's range | **wrong** |
| `vitwhbw` fifth number .1 | brake disc and caliper stand further out, right behind the spokes | right |

So the table's tyre width and radius neither draw the tyre nor lift the car. Their size on the road must come from elsewhere: the wheel discs of the collision data (WHE-001) or the tyre part of the look (WOR-004).

`wh12` shows the same four pictures as `wh11`; driving is again the same within the normal range.

`wh22` shows the same as `wh21`: tyre radius smaller or larger changes nothing in the picture, and the driving is alike (`vitwhbg` 42.0 m/s, circle 11.3 m); the fifth number moves disc and caliper out to the spokes. All seven changes are now seen twice.

