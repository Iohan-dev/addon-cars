# Measuring scripts for the Furai faults of 2026-12-22

Read only. Findings: `vfs-port/forge-linux/notes/furai-faults.md`. Run from the Forge clone (`vfs-port/build/vehicle-forge-furai`) with
`LOCALAPPDATA=~/.local/share/vehicle-forge-linux-vitello`, `DIR=<that>/VehicleForge/Builds/dyfurai-<newest>/native` and
`../forge-venv/bin/python -B -W ignore ../../tools/gta5/diagnose/<script>.py`. They read stock files in `~/.cache/donors`.

| Script | Shows | Good when |
|---|---|---|
| `cage.py` | how far each body vertex's damage record is from the vertex | about 0 cm, as on the stock car |
| `dent.py` | how far the visible nose follows a 20 cm dent | near the stock car's 16.6 cm, not 3.9 |
| `first_person.py` | what blocks the sight line, by angle | open around -2 to +5 degrees |
| `passenger_feet.py` | joints near the feet | - |
| `hood_joints.py` | hood joints, stock against Furai | hinge and latch at opposite ends |
| `crash_joints.py LOG` | joint shifts in a `crash,after` run (`phoenix-drive.log`) | - |

In game (test mod views): `PHOENIX_COMPARE=vitello PHOENIX_LOOK_S=<s> run.py stage6-look-extra --run --no-stock --views ...` with
`first`; `swap,window,seat,beside,back` (passenger); `crash,after`; `health` (27 s); `hood` (27 s, `PHOENIX_PRESS=0x47496305`).
