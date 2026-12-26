+++
claim = "The model file has a record for each pane that can break (table HWGV at 0xf0): collision part, mesh section, a frame on the pane, and a map of the distance to the edge in cells of 2.5 cm."
system = "glass"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle with windows"
depends_on = ["SKE-004", "COL-001", "MAT-002"]
affects = ["DAM-004", "GLA-002"]
unknown = ["The exact function behind the map: the distance to the outline explains 59 % of the cells (median), up to 86 % on windscreens", "What kind 1 (most side windows of supercars) changes", "What tiling 0 (small quarter panes) changes", "Why two maps of the Thrax pack differently", "Which tool or rule decides which panes get a record: two of the Emerus have an unusual one"]

[[evidence]]
kind = "command"
run = 'python glass.py all'
expect = '''71 of 73 maps packed again to the same bytes'''

[[evidence]]
kind = "record"
source = "Vehicle Forge compiler/vehicle_glass.py (GPL-3.0) for the outer table and the matrix; the inner format was solved here"
+++
Record (`CWGV`), offsets from its start:

| At | Content |
|---|---|
| 0x00 | 4 x 4 matrix: car axes to (column, row, distance from the pane) |
| 0x44 | number of the collision part (12 bytes long, the pane's shape) |
| 0x46 | mesh section of the pane in the `_hi` file |
| 0x48 | columns, rows, bytes of the map |
| 0x58 | two distances in metres, about -0.06 (map value 0) and +0.085 (255) |
| 0x60 | kind (0 or 1), tiling of the crack texture (6 to 8.6, or 0 for small panes) |
| 0x70 | a 16-bit offset for each row, counted after the list, then the rows |

A row is: first column, last column, one byte per cell between them; then either `ff` or a second run in the same form. Cells between two runs lie deep inside the pane. Every vehicle with glass has four to eight such panes; the motorcycle has none.

**For producers:** a pane that is new needs a record of its own, and the right vertex data (GLA-002). The compiler reuses the donor's only if the pane is the donor's, else it switches breaking off and says so (*no unique glass match*). `own-glass.patch` writes records for new panes (project setting `own_windows`); `tools/newcar.py` asks for it for every pane that carries a donor's window name. `tools/glass.py --model FILE_hi.zft` shows what a built car has.
