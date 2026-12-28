+++
claim = "An owned car keeps each fitted part as an inventory item of its own below the car's item. The place depends on the car and the kind of part. A car and a part of our own both survive saving and loading while a mod answers for their items. If the part alone is unknown when the save is loaded, the car stays with its other parts and only that part is missing."
system = "buying"
level = "verified"
build = "1.0.2.1"
vehicles = ["Furai on vitello", "BMW i8"]
scope = "add-ons made from a donor"
depends_on = ["BUY-001", "BUY-002", "WOR-005"]
affects = []
unknown = ["Driving such a car out of its garage", "Whether the part comes back if the game was saved in between without it (likely not)"]

[[evidence]]
kind = "game"
experiment = "E078-bought-with-own-part.md"
runs = 2
seen = "bw1, bw2: car 750,000 and part 1,234 paid exactly, part b9634a92 in place 032abf7e below the car; bx1, bx2: both there after a new start"

[[evidence]]
kind = "game"
experiment = "E089-what-can-go-wrong-with-parts.md"
runs = 4
seen = "rd0: i8 136,500 and Track Wing 2,400 bought and saved; rd1, rd2: the same save with a set that lacks the wing's row: car in its garage, wing gone, no exception; rd3: with the row, car and wing"
+++
The places are the second number of each row in the car's item record (`catalog_price_sp`, map `77378909`); the kind of an item (sixth number of its row in `catalog_sp`) names the places it fits. For the Vitello: spoiler `032abf7e`, splitter `36590529`, canards `12076fa1`, tracker `23c538be`.

**For producers:** a part's id is final once somebody's save holds it. A part that leaves the set is lost to whoever saves without it, and so is the money; the car isn't.
