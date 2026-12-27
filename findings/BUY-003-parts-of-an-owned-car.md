+++
claim = "An owned car keeps each fitted part as an inventory item of its own below the car's item. The place depends on the car and the kind of part. A car and a part of our own both survive saving and loading while a mod answers for their items."
system = "buying"
level = "verified"
build = "1.0.2.1"
vehicles = ["Furai on vitello"]
scope = "add-ons made from a donor"
depends_on = ["BUY-001", "BUY-002", "WOR-005"]
affects = []
unknown = ["Driving such a car out of its garage", "What happens to the car when only the part's mod is gone"]

[[evidence]]
kind = "game"
experiment = "E078-bought-with-own-part.md"
runs = 2
seen = "bw1, bw2: car 750,000 and part 1,234 paid exactly, part b9634a92 in place 032abf7e below the car; bx1, bx2: both there after a new start"
+++
The places are the second number of each row in the car's item record (`catalog_price_sp`, map `77378909`); the kind of an item (sixth number of its row in `catalog_sp`) names the places it fits. For the Vitello: spoiler `032abf7e`, splitter `36590529`, canards `12076fa1`, tracker `23c538be`.

**For producers:** a part's id is final once somebody's save holds it.
