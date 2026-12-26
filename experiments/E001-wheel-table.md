# E001: car with and without its wheel table

- **Question:** what does the wheel table (component catalog record `0x06b510a2`) do?
- **Prediction:** without it, only the look of the wheels changes, since the model files are the same.
- **Test cars:** two unmodified Vitello copies under new names, one without and one with the table. **Control:** the stock Vitello in the same run.
- **One change:** `copycar.py vitello NAME OUT` with and without `--wheels`.
- **Site:** airport apron, noon, clear.
- **Measured:** pictures of all wheels, views `wheelfl`, `wheelfr`, `right`.

| Run (22 Dec 2026) | Without table | With table | Stock |
|---|---|---|---|
| 1 | brakes stick through the body, right rims face inwards | not in this run | correct |
| 2 | same fault | correct | correct |
| 3 | not in this run | correct | correct |

**Result:** as predicted; the table fixes both faults. Seen in two runs without and two runs with the table.

**Limits:** judged by eye from pictures. Tried in game on the Vitello only. The two faults could still come from separate numbers inside the table.
