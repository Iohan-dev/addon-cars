+++
claim = "Stock model files hold no pictures, only the 64-bit names of textures that lie elsewhere in the archives. Pictures of our own travel inside the model files, once per detail file, so their size must fall with distance."
system = "materials"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "any vehicle"
depends_on = ["ANA-001", "MAT-005"]
affects = ["MES-001"]
unknown = []

[[evidence]]
kind = "command"
run = 'python texturelist.py --check vitello thrax'
expect = 'vitello_hi 60 names, 60 in the list, 59 the same'

[[evidence]]
kind = "record"
source = "project log, 22 Dec: with all textures full size in each file the test car's base file was 15.5 MB and _mid 29.3 MB, with limits 3.1 and 21.4 MB (stock Vitello: 0.9 and 7.1 MB); it spawned both ways"
+++
The byte map of the 21 files (ANA-001) finds texture references (address, name, 6, slot) and no pixels.

**For producers:** the compiler limits pictures to 512 pixels in `_mid` and 64 in the base file. Give it 1,024 or less for `_hi`. Too large files cost memory and loading time; no run showed another harm.
