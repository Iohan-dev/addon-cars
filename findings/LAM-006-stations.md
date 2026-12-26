+++
claim = "A stock lamp glows through a surface of its own under the cover. The component catalogue lists the points of each lamp where the glow is made (coronaPositions, coronaLUT); a bulb's vertices name their point by an address in stream 15 and carry part number 11."
system = "lamps"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["LAM-001", "MAT-002", "MAT-004"]
affects = ["LAM-002"]
unknown = ["Why eight lamps differ, among them the Vitello's middle brake lamp"]

[[evidence]]
kind = "command"
run = 'python stations.py all'
expect = '''all: 253 of 261 lamps as described'''

[[evidence]]
kind = "command"
run = 'python stations.py strips'
expect = '17 strip surfaces with an address, farthest 16 mm; 33 of shader 29648098 without one'

[[evidence]]
kind = "game"
experiment = "E025-lamp-stations.md"
runs = 2
seen = "la21n, la22: part 60 in place of 11 makes the headlamp shine green on a green car; address 0,0 changes nothing"

[[evidence]]
kind = "game"
experiment = "E058-furai-fixes.md"
runs = 3
seen = "lp1a, lp1b, lp1c: tail bars, nose lines, indicators and brake lines of a new body, each vertex with its own place on the row: lines from afar, but a row of brighter dots from 2 m, which the user saw and these pictures were judged too early; the same lenses with one address for all vertices showed rows of dots from afar too (ft6a, fr5)"

[[evidence]]
kind = "game"
experiment = "E068-even-strips.md"
runs = 10
seen = "hl0n to hl4d: points 27 to 119 mm apart show as dots; a point every 10 mm glows as evenly as the stock strip of the Thrax (4.4 % variation both at night)"

[[evidence]]
kind = "record"
source = "found through PROJECT-OASIS 58745e3 (zzXTion, read as a reference, its code is not used)"

[[evidence]]
kind = "record"
source = "GTA-VI-Car-Tool 4e3bb3b, version 3.5 (TH-ScriptsOfficial): moves the points of the donor's lamps into the new car's lamps, 4 cm in front of the surface, so that the light falls on the lamp too; not tried by us"
+++
How it fits together, for a lamp joint such as `headlight_l`:

| Piece | Where | Content |
|---|---|---|
| Glowing surface | all levels of `_hi` and `_mid`, on the joint `NAME` | shader `03b27476` (bulb) or `29648098` (strip) |
| Cover | same files, joint `NAME_glass` | shader `389206d1`, part 255; no address of its own |
| Points | catalogue, `coronaPositions` | x, y, z in the car's axes, u = (i + 0.5) / number of points |
| Table | catalogue, `coronaLUT` | hash of the joint name, first point, number of points, flag 0 (bulb) or 0x40000 (strip) |
| Address | vertex stream 15 (channel 31), two 16-bit numbers / 8192 | x = u of the point, y = 1. On a strip of shader `03b27476` x runs along the row of points; shader `29648098` has no such stream |

The table is an open hash: banks of 272 bytes with 16 control bytes (80 = free), 15 rows of 16 bytes and 16 spare. Points lie within 5 cm of their surface, mostly within 1 cm. A small bulb has one point, long lamps up to 264.

The part number gives the glow its colour: with part 60 (door paint) in place of 11 a headlamp shines green on a green car (E025, two runs).

A strip therefore works like a long bulb: each vertex names its own place on the row, to 16 mm at worst on all 17 stock surfaces of this kind (Itali RSX, Thrax, Emerus). The Vitello's strips have only the surface without addresses. A strip built this way on a new body glows as one line: lens on the lamp's joint, shader `03b27476`, part 11, flag 0x40000 and **a point every 10 mm** along the middle of the lens, as on stock strips; with 27 mm and more between them each point shows as a dot (E068). By day the lens looks blotchy unless all its corners share one picture coordinate and one colour, as on stock lamps (E068). With one address for the whole lens only the points themselves show, as dots.

**For producers:** copy the whole stock pattern: the shader, part 11, the address, and points in the catalogue at the place of *your* lamp. The points shine even without a surface (E027); the surface alone does not glow by itself as brightly. `tools/stations.py --model FILE.zft DONOR` checks a built car. `vfs-port/tools/lab/newcar.sh` lights every lens at least 25 cm long and four times as long as wide as such a strip by itself (`tools/lamppoints.py`, E064, E068), with a point every 10 mm. One lens corner belongs to one lamp: a second lamp on the same lens shines from its points alone, as a row of dots.
