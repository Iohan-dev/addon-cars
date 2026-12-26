# E047: why are the instruments of an add-on dead?

24 December 2026, build 1.0.2.1. Follows E031.

**Seen in `di1` and `di2` (E031, second round):** with the game's own first-person camera the stock Vitello shows a lit rev band that grows with the gas (about 0.5 at rest, 8.5 at full gas), the gear (P, then 1), the speed and a fuel bar. All three Vitello copies show only the printed dial, `vittia0` with the unchanged dial set too. So the method works, and the question of the dial set can't be decided before an add-on has live dials at all.

## Read before the runs

- `CVehicleInstrumentComponent` (`0x3d3c3a0`) asks a manager for a film when the player's car needs one (`0x58d0000`), with the dial set of the car's type. The manager looks the set up in `data/ui/loose/vehicleinstrumentdata` (29 sets, each names a film; `0x27f93a0`) and draws into a texture `vehicle_instruments_N`. The key is the dial set, not the car, so an add-on passes here.
- The film is then tied to the car (`0x1f6bdd0`, `0x19ea370`). That code looks the **model's 64-bit name** up in tables, and one of them (`0x1476611a8`) is filled from files of type 600, `RENDER_TARGET_PRESET_FILE` (`0x25c7720` loads, `0x25c7850` unloads).
- The stock file `data/rendertargetpresets` holds 390 models, 254 of them vehicles, all with the same entry (a name `134dd308`, a texture `a800afccf01aa36b`, 1024 by 1024). The vehicle types it leaves out are trailers, bicycles, trains and the like. An add-on's name isn't in it.
- The file type is one a changeset may name, like the `HANDLING_FILE` and `STREAMING_FILE` entries every add-on brings.

## Test

`tools/dialscreens.py SET` writes a preset file of the set's own with one entry per add-on, a copy of the common one, and declares it in the set's changeset. No archive is touched and no stock entry replaced.

Set `rt1`: that of `di1` (`vittia0`, `vittia1` dial set of the Thrax, `vittia2` of the Phoenix), only this file added. Same views and stock car. Runs `dj1`, `dj2`.

**Prediction, written before the runs:** `vittia0` shows rev band, gear and speed like the stock Vitello. `vittia1` and `vittia2` show the films of the Thrax and the Phoenix over the Vitello's printed dial, so they look wrong.

**Limits, written before the runs**

| | |
|---|---|
| Passed | `vittia0` shows the rev band at both states, more at full gas, in both runs |
| Failed | the copies stay as in `di1`, in both runs |
| Dial set matters | in a passed run the needles or numbers of `vittia1` or `vittia2` differ visibly from `vittia0`, in both runs |
| Doesn't count | the stock car's dials are dead, or an exception |

At most three attempts.

## Result

**`dj1`, `dj2`, 24 December: passed, 2 of 2, as predicted.** `vittia0` shows the rev band (about 0.7 at rest, 8.3 at full gas), the gear (P, then 1), the speed and the fuel bar, the same as the stock Vitello beside it. No exception, archive unchanged.

**The dial set matters, 2 of 2:** `vittia1` shows the red needle and the arcs of the Thrax, `vittia2` the thin pointer and small marks of the Phoenix, both in the wrong place over the Vitello's printed dial. So the dial set of the type record names the film. It must belong to the printed dial of the model.

**Where the film is drawn (read in the model files):** every one of five stock cars looked at has two surfaces with shader `5a693bbe` behind the steering wheel: the printed dial with its own picture, and a second one whose first texture is `a800afccf01aa36b`, the one named in the preset file. That is the film's place. On the Vitello it is a flat piece of 0.295 by 0.10 m, 50 vertices, centre 0.417 m left, 0.693 m ahead, 0.479 m up.

**Not cured:** the printed numbers stay blurred on the copies (MAT-005); the film itself is sharp.
