# E023: does the workshop accept an add-on?

- **Question (study 14):** fitting a part is a call with car and part. Does it work on a copy as on the stock car, and does the game refuse parts that are not in the family's list?
- **Method:** view `tryparts` fits, one after another: spoiler `a660ea1a`, bonnet `578c8531`, roll cage `06efbdf3`, livery `1d065115`, takes the spoiler off, and tries a spoiler of the Deviant (`e27a06fe`). After each step it reads the slot. View `trylooks` applies two whole looks (`95767dec`, `3b74e693`).
- **Control:** the stock Vitello in the same run.
- **Runs:** `wk11 wk12` (car `vititmc`, an unchanged copy).
- **Predictions, written before the runs:** the first five steps work on both cars; the Deviant's spoiler is refused on both; both looks appear on both cars, as in E017.

## Results

First run `wk11`:

- All steps work on the copy as on the stock car: spoiler, bonnet, roll cage and livery are fitted and taken off again.
- **Prediction wrong:** the Deviant's spoiler is accepted on both cars. This call does not check the family's list; if there is a check it is in the workshop's own menu.
- **Prediction wrong for looks:** both whole looks work on the stock Vitello (dark carbon, racing livery). The copy falls back to its default look, because the looks belong to the donor's family. An add-on needs looks of its own (WOR-001).

**Second run `wk12`, 23 December:** the same on every step. The copy takes spoiler, bonnet, livery and the Deviant's spoiler, and falls back to its plain look; the stock car wears both whole looks. The livery fits the look a car starts with: two black stripes on the copy (both runs) and the stock car of `wk11`, a full orange paint on the stock car of `wk12`, which started with other rims. The dark spots on the copy's front bumper in `wk11` are gone in `wk12`, where the textures were requested (MAT-005).
