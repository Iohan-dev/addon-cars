+++
claim = "A section that hangs each vertex on one joint stores the joint's number in one or two bytes, and bit 17 of the first word of its meshlet buffer tells the game which. Without the bit two-byte numbers are read as single bytes: half of the vertices follow the low byte, half the high byte. Stock files take two bytes only when a number is above 255."
system = "models"
level = "verified"
build = "1.0.2.1"
vehicles = ["asterope2", "granger3600lx"]
scope = "any vehicle"
depends_on = ["SKE-001"]
affects = ["DOO-001", "LAM-006", "GLA-002"]
unknown = ["Bits 29 to 31 of the same word: bit 30 is set in every stock section with one joint per vertex and never in ours, without a visible effect"]

[[evidence]]
kind = "command"
run = 'python widths.py all'
expect = '706 sections, 0 break the rule'

[[evidence]]
kind = "command"
run = 'python widths.py all'
expect = '0 sections whose flag disagrees with the width'

[[evidence]]
kind = "game"
experiment = "E030-other-donors.md"
runs = 14
seen = "without the bit: comb on doors and lid (bs11, bs20), tail lens and windscreen torn along with an opened door (rd11 to rd14); only the bit set: all whole (rd21 to rd26)"
+++
**For producers:** the compiler does this right with `joint-width.patch` (one byte where it is enough, two bytes with the bit). `checkcar.py` fails a file that lacks the bit; `patchset.py FROM TO CAR wideflag` sets it in a finished car. Every car built before the evening of 23 December 2026 lacks it, the Furai too: mostly in its far file (`base`), because the far file of the Vitello and the Phoenix uses two bytes.

**How it shows:** only while something moves. A lens on joint 338 follows joints 82 and 1; if 82 sits on a door, the lens becomes a bundle of black rods as soon as the door opens.
