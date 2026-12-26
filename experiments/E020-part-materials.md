# E020: does the part table decide what a surface is made of?

- **Question (study 8):** each vertex carries a part number, and `vehicleinfostr` holds a table of 256 materials. Does changing one row change that part and nothing else? Does paint obey the table too?
- **Method:** Vitello copies in which only some rows of the table differ (`lab/fields.sh su1 NAME:surface.N,M=HASH`). The model files are untouched.
- **Control:** the other three cars of the same run.
- **Runs:** `su11 su12`, views right, front, top, doors, dash.
- **Predictions, written before the runs:**

| Car | Rows | Change | Prediction |
|---|---|---|---|
| `vitmdoo` | 59, 60 (doors) | black → chrome | no change: these faces use the paint colour of the look, and the table only holds what an unpainted car gets |
| `vitmbon` | 1, 5 (both lids) | paint / black → chrome | no change, for the same reason |
| `vitmtri` | 10 (dark trim) | 68631cb6 → a1d46c55 | trim around lamps, floor and sills turns copper on this car only |
| `vitmsea` | 46, 47, 48 (seats) | 2ddf822e / 5eb6c0d5 → chrome | shiny metal seats |

## Results

First run `su11`:

| Car | Seen | Prediction |
|---|---|---|
| `vitmdoo` | no change | right |
| `vitmbon` | no change | right |
| `vitmtri` | copper trim around the lamps, at the bonnet edge and inside, on this car only | right |
| `vitmsea` | no difference in these views | not shown; seats hardly visible |

**Second run `su12`, 23 December:** the same in all four cars: copper trim around the lamps of `vitmtri`, no change on the other three. The seats still can't be judged.
