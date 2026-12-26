# E015: do the joint limits decide how far doors and lids open?

- **Question (study 6):** E008 showed both lids stop at 49.2–49.4°, and the file holds a limit of 50°. Is the limit the cause, and does the latch or the prompt depend on it?
- **Method:** Vitello copies with the limits of the lids, the doors or both scaled in all three model files (`lab/edits.sh do1`).
- **Control:** `vitctrl` in E007 and the untouched doors or lids of the other cars of the run.
- **Runs:** `do11 do12`, views right, doors, out, in, in2, in3, nose, hood.
- **Predictions, written before the runs:** `vitdlid` (lids ×0.5) stops at 24–25°, doors as before; `vitddor` (doors ×0.5) stops at 35–36°, the player still gets out, perhaps through the door;
  `vitdbig` (all ×1.5) lids reach 74–75°, doors up to 108°. Prompts appear for all.

## Results

Runs `do11` and `do12`, 23 December. Angles in degrees, two runs:

| Car | Driver's door | Bonnet | Boot | Prediction |
|---|---|---|---|---|
| untouched value | 72.0 | 49.2 | 49.4 | |
| `vitdbig` all x1.5 | 107.5 / 107.6 | 74.5 / 74.5 | 74.7 / 74.7 | right |
| `vitddor` doors x0.5 | 36.0 / 35.4 | 49.2 / 49.2 | 49.4 / 49.4 | right |
| `vitdlid` lids x0.5 | 72.0 / 72.0 | 24.1 / 24.1 | 24.2 / 24.2 | right |

The player gets out and in through a door that opens half as far. The lids were opened by script here; how far the prompt opens them is DOO-003.
