+++
claim = "Every vertex of the main shader carries a part number (0 to 255) as the fourth byte of its colour. A table of 256 rows in the car's vehicleinfostr file names the material of each number."
system = "materials"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["MAT-001", "MET-006"]
affects = ["MAT-004"]
unknown = ["What the second and third column (default black, default) are for", "Names of 19 of the 70 materials without one"]

[[evidence]]
kind = "game"
experiment = "E020-part-materials.md"
runs = 2
seen = "su11, su12: row 10 changed, trim in copper on that one car of four; rows 1, 5, 59, 60 without effect"

[[evidence]]
kind = "command"
run = 'python surfaces.py vitello'
expect = '''(?s)black default black e4df46d5 73 .*chrome default black e4df46d5 18 \[11, 12, 17'''

[[evidence]]
kind = "record"
source = "project log, stage 6d: faces of the Phoenix GT moved to parts 0, 11, 23, 36, 46 took paint, chrome, rubber, black and upholstery"
+++
The table is a directory entry (`3d9aef8b`, 256 rows of three hashes) of the resource. `tools/surfaces.py` reads it, `tools/partmap.py FILE` lists where each part number lies on the car, and `lab/fields.sh SET NAME:surface.N=HASH` changes it.

Materials are plain names: `black`, `chrome`, `graphite black`, `chassis black1` to `3`, `black plastic1` to `7`, `leather black1` to `3` (also blue, brown, cream, grey, orange, red), `exhaust1` to `4`, `manifold1`, `cables red`, `stainless steel`, `wood1`. 51 of them were found by trying words, 24 December; about one in fifty may be a chance match, the numbered families hardly.

Without the file the game shows only a rough shell (E007). In E020 a changed row for dark trim (part 10) turned just that trim to copper, on that car only. Changed rows for doors and lids change nothing: these parts take the paint of the look.
