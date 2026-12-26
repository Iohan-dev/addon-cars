+++
claim = "The index buffer cuts a mesh into groups of up to 128 triangles, each with a sphere of its own. The game leaves out a group whose sphere is not in the picture."
system = "models"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "any vehicle"
depends_on = ["MES-001"]
affects = ["WOR-002"]
unknown = ["Whether the picture's edge alone decides or the distance too"]

[[evidence]]
kind = "command"
run = 'python partboxes.py --look vitello phoenix deviant schafter3 italirsx thrax emerus'
expect = '\A(?:\w+: \d+ groups, every vertex inside its sphere but for the rounding of the centres\n){21}\Z'

[[evidence]]
kind = "game"
experiment = "E065-part-larger-than-its-box.md"
runs = 6
seen = "ps91, ps93: vertices moved, spheres left behind (up to 1.0 m outside): the blade of a wing missing in a picture with the car's side in it; ps101, ps102, ps111, ps112: spheres made anew and nothing else: blade whole in the same view"
+++
Row of 16 bytes: `{vertices - 1 | triangles - 1 << 7 | radius << 16 (half float), first vertex (16 bits), first triangle (16 bits), centre in steps (three times 12 bits, exponent of the step in the top 4 bits)}`. The centre stands on a grid of 1/16 m, and stock radii are not enlarged for it, so vertices may lie up to 5.4 cm outside.

**For producers:** the compiler makes the spheres right. Whoever moves vertices in a finished file (`ownshape.py`) must run `partboxes.py FROM TO PART` after it. `checkcar.py` fails a car whose spheres don't hold their vertices.

**How it shows:** whole pieces of the body vanish near the edge of the picture and come back when the camera turns.
