+++
claim = "The head of a triangle list says whether all corners of the mesh hang on one joint: bit 29, with the joint's number in bits 16 to 28. Every mesh of a workshop part has it. Without the bit the game reads a joint number at each corner, and a part has none, so its corners fly about."
system = "models"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "thrax"]
scope = "any vehicle"
depends_on = ["MES-004"]
affects = ["WOR-005"]
unknown = ["What bit 30 says; it is set on nearly all meshes, and a part without it was distorted too"]

[[evidence]]
kind = "command"
run = 'python onejoint.py vitello_spoiler_01 vitello_splitter_histr_04 vitello_diffuser_01 vitello'
expect = '(?s)spoiler_01: (\d+) meshes, \1 on one joint.*histr_04: (\d+) meshes, \2 on one joint.*diffuser_01: (\d+) meshes, \3 on one joint.*\nvitello: 93 meshes, 15 on one joint'

[[evidence]]
kind = "game"
experiment = "E077-parts-with-a-new-shape.md"
runs = 4
seen = "pa3, pa4, pn1: part without the bits, distorted and changing from picture to picture; pv2, pa5, pn2: same part with bits 29 and 30, right in every picture; pg1: bit 29 alone not drawn, bit 30 alone distorted"
+++
Bit 31 is always set, and the word of the list's holder (+12) has its bit 31 set as well when bit 30 is.

**For producers:** `addparts.py` writes them and checks them. The compiler (Vehicle Forge) writes only bit 31, which is right for a car's body, whose corners carry joint numbers. A part made with the compiler alone needs the bits set afterwards.

**How it shows:** a part that is a tangle of long triangles, different in each picture, while its shadow and collision are right.
