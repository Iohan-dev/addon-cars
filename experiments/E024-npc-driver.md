# E024: can someone else drive an add-on?

- **Question (study 16):** traffic needs drivers. Can a person from the surroundings sit in an add-on and drive it about?
- **Method:** view `trynpc`: the player leaves the car, the nearest person within 400 m is put on the driver's seat and told to drive about at 12 m/s; place and speed are logged each 0.7 s.
- **Control:** the stock Vitello in the same run.
- **Runs:** `np11 np12`.
- **Prediction, written before the runs:** both cars move off. The donor's layout and driving profile are enough for an NPC, since the game's own drive task already works with the player's character (view `gas`).

## Results

First run `np11` is void: the call for the nearest person found nobody within 400 m on either car. The airport apron is empty. The view is rewritten before the next run.

`np12`, search through an entity set (radius 2,500 m): 34 cars, none with a driver, and one person, the player. So the first search was right: nobody else is loaded at the airport. For `np13` the view creates a person itself (`phoenix77gt/drive/person.rs`, after PengVIn's mod villain-wear, GPL-3.0), with the player's own model since its data is loaded.

`np13`, 23 December: **a created person drives the add-on.** On `vititmc` the person existed 0.7 s after the call, took the driver's seat, and the car moved off: 0, 2.3, 3.9, 5.6, 7.4, 8.8 m/s in steps of 0.7 s, towards the asked 12 m/s, with a turn. As predicted. On the stock Vitello, second in the run, the person was asked for but not found before the view ended (7.3 s), so the control is missing. Repeat with 14 s per view: `np14`.

`np14`, repeat: the add-on again drives off with the created person (2.7, 4.7, 6.8, 8.3, 9.7 m/s). Seen twice. The stock car stood still again; the cause is ours: the view kept the first car's person and never looked for the second one's. Fixed for `np15`, which gives the missing control.

`np15`, 23 December, a new person for every car: **the control is there and behaves the same.**

| Time after the order | Add-on `vititmc` | Stock Vitello |
|---|---|---|
| 0.7 s | 2.63 m/s | 2.67 m/s |
| 1.4 s | 4.47 | 4.62 |
| 2.1 s | 6.43 | 6.74 |
| 2.8 s | 7.97 | 8.18 |
| 3.5 s | 9.35 | 9.67 |

Both take the same curve. Add-on driven by a created person: three runs (`np13`, `np14`, `np15`); the stock car: one. The prediction was right.
