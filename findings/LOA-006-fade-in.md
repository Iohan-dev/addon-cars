+++
claim = "For about 1.0 s after its spawn, and for good if its vehicleinfostr file is missing, a car is shown as its far-distance model: a coarse file of its own in levels.rpf, named in the type record at 576 (5749bd29) as <car>_batchlod."
system = "loading"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "mule", "all 327 stock vehicles"]
scope = "any vehicle"
depends_on = ["MET-003"]
affects = []
unknown = ["Whether the batch stays filled after another save is loaded in the same session: the game then makes all batches anew, and our shape is known by then (read in the code, not tried)", "From which distance a car is drawn with this shape: at 80 m it still has the fine model"]

[[evidence]]
kind = "command"
run = 'python farmodel.py'
expect = '327 type records, 652 files; 327 records name a file, 326 different ones, 321 of them called <car>_batchlod'

[[evidence]]
kind = "command"
run = 'python farmodel.py vitello mule'
expect = '(?s)vitello: vitello_batchlod, box 2.03 4.79 1.10 m.*mule: mule_batchlod, box 2.12 6.48 2.22 m'

[[evidence]]
kind = "record"
source = "project log, 22 Dec 2026: stock Vitello and add-on show the shell for 1.0 s, to the frame"

[[evidence]]
kind = "game"
experiment = "E055-first-second-shell.md"
runs = 2
seen = "sl11, sl12: a Vitello copy that keeps the shell for good shows the Mule's cab and frame once the field names mule_batchlod; with the Vitello's name (lo11, lo12) the Vitello's shape"

[[evidence]]
kind = "game"
experiment = "E055-first-second-shell.md"
runs = 4
seen = "of71, of72: a Vitello copy shows a far shape of its own (the Sanchez's, under the copy's name) once stage 3 has filled the empty model pointer of its batch; without that (of61, of62) nothing. of31, of32: the same with a shape made from the Furai's own mesh, no holes from the side, 22 m, front and rear"

[[evidence]]
kind = "game"
experiment = "E055-first-second-shell.md"
runs = 2
seen = "fs3, fs4: the real Furai fades in with its own outline (four pictures 0.3 to 0.9 s after it appears); before, it was the Vitello's"
+++
The file is a plain model (resource type 2, `.zdr`) without joints, in one material, 2 m wide and 28 KB for the Vitello, with three levels of detail. All of it takes the car's paint, or is dark.

**For producers:** a copy keeps its donor's name in this field, so an add-on turns into its donor for a second after each spawn, and most likely far away too. `setfield.py SET NEW CAR:type.5749bd29=@OTHER` picks the stock car with the most similar shape.

**A far shape of its own** needs four things: the shape (`farshape.py` makes one from the add-on's mesh), a definition that makes it a model and the name in the type record (`ownfar.py` does both), and a filled batch. The game draws far shapes through batches. It makes one per car in a single walk at its start and fills in the model then; an add-on's shape isn't known yet, the pointer stays empty, and nothing tries again. Stage 3 fills it with the game's own functions, for the add-on's cars only. **With the first three but without stage 3 the car is invisible in that second,** so an add-on for another loader keeps a stock name.
