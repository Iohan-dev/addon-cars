+++
claim = "A window breaks in a crash only if two things are there: its record, and a skin number (0 to 3) in the last byte of channel 25 of its vertices. With another number, or without the record, it stays whole in any crash, and shots leave no mark on it."
system = "glass"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "any vehicle with windows"
depends_on = ["GLA-001"]
affects = []
unknown = ["Which code reads the number", "Whether a pane with one skin breaks as finely as one with two", "Stones and blows with a weapon"]

[[evidence]]
kind = "game"
experiment = "E021-damage-records.md"
runs = 2
seen = "dm11, gl11: Vitello without the table of records keeps all windows (body health 0.85, 0.82); the control beside it loses five and three of six (0.63, 0.82)"

[[evidence]]
kind = "game"
experiment = "E029-body-from-nothing.md"
runs = 2
seen = "gl21, gl31: Vitello copies with a wrong skin number keep all windows (0.69, 0.85), four copies with other values changed lose three to five of six"

[[evidence]]
kind = "game"
experiment = "E049-shots.md"
runs = 2
seen = "sh1, sh2: side window gone after one shot and windscreen cracked on the stock car and a normal copy; with a wrong skin number the window stays and the windscreen shows no mark"

[[evidence]]
kind = "command"
run = 'python panes.py all'
expect = '(?s)window_lf: channel 24 first .101. last .255., channel 25 last .0, 1, 2, 3..*first byte of channel 24 in all files:'
+++
Stock panes, the same in all twelve vehicles with glass:

| Channel | Value | Meaning, as far as seen |
|---|---|---|
| 25 | 255, 255, 0, n | n = 0 outer skin, 1 inner skin 5 mm behind it; 2 and 3 a second pair, on side windows of doors |
| 24 | N, shade, 255, 255 | N = number of the window: 93 and 94 left and right half of the windscreen, 97 and 98 the rear one, 101 left door, 105 right door, 102 to 108 the others, 63 inner panes. Changing it does not stop the breaking (`gl21`) |

**For producers:** the compiler fills channels it has no data for with the first vertex of the donor, which gives glass the number 63 or 33. `own-glass.patch` writes 255, 255, 0, 0 on every pane named in `own_windows`; one skin with n = 0 breaks (`bx23`). `checkcar.py` warns about any other number.
