+++
claim = "A car's layout record lists its seats and its entry points. Each seat names its seat joint, each entry point the joints of its door and handle, and the seats it leads to."
system = "seats"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "any vehicle"
depends_on = ["MET-003", "SKE-001"]
affects = ["SEA-005", "SEA-006", "DOO-001"]
unknown = ["Where the player stands is named (EntryTranslation), but its zero point has not been tested in game"]

[[evidence]]
kind = "game"
experiment = "E012-seat-camera-damage-fields.md"
runs = 2
seen = "sd11, sd12: with the layout of asterope2 the hips sit 14 cm higher and 11 cm further back, the head comes through the roof"

[[evidence]]
kind = "command"
run = '''python layout.py vitello'''
expect = '''vitello: layout d9d664fe, 2 seats, 6 entry points, shared by 2 types[\s\S]*seat 0 seat_dside_f[\s\S]*entry  0 \w+ +SIDE_LEFT +to seats \[0\] door door_dside_f handle handle_dside_f'''
+++

The type record holds only the layout's name. The layouts sit in an archive of their own inside `packs.rpf` (at 0x8a4a000), together with seat animation, entry animation, cameras for seats,
hand states and ped scale: 27 small files. `tools/setup.sh` unpacks it. A joint is named by the hash of its lower-case name, the same as in the skeleton, so a producer can check the names before starting the game (`layout.py --joints CAR`).

An add-on that keeps its donor's layout therefore must keep the joints `seat_dside_f`, `seat_pside_f`, `door_*`, `handle_*`, `boot`, `bonnet` and `bonnet_lock` at the places where the new body has these parts.
