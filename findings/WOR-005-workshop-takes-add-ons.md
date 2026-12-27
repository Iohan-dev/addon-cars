+++
claim = "The game's own workshop takes an add-on car, asks for the same slots as for its donor, lists and sells the parts of the car's own list, and also parts of our own with a new shape, name and price. The name and price need rows in the running game's item lists."
system = "workshop"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "Furai", "BMW i8"]
scope = "add-ons made from a donor"
depends_on = ["WOR-002", "WOR-003", "BUY-001", "MES-005"]
affects = []
unknown = ["Other workshops than Euroform Automotive", "The cause of the crash PROJECT-OASIS warns of; not seen here", "How a page could be opened for the slots that have none (chassis, interior)"]

[[evidence]]
kind = "game"
experiment = "E076-workshop-menu.md"
runs = 10
seen = "402 questions for 64 slots with the same 1,515 parts as answer for a copy and its donor; Ducktail bought for 690 on the copy, a wing for 1,410 on the stock car"

[[evidence]]
kind = "game"
experiment = "E077-parts-with-a-new-shape.md"
runs = 2
seen = "pn1, pn2: \"Test Wing $1,234\" listed among the spoilers, bought, exactly 1,234 taken, on the car after leaving"

[[evidence]]
kind = "game"
experiment = "E083-i8-in-the-workshop.md"
runs = 2
seen = "ih5, ih6: three spoilers of the i8 listed by name and price, two of them bought at exactly 2,400 and 3,900, on the car after leaving"

[[evidence]]
kind = "record"
source = "function every workshop list ends in (+0x32ecb40): VISE, letilav0 (MIT); own rows in the lists shown to work on stock cars: VI-Reinforced-Vehicle-Parts 0.12.3, maltyjava (no licence, facts only); places of the workshops: gta6-mod-shops, Nemilosu-Kazzak (MIT)"
+++
- **At the door** the game refuses a car that counts as stolen and carries an advanced tracker. That is its rule for every spawned car. A bought one is let in.
- **A page** exists for bonnet, spoiler, splitter, side splitter, canards, bumpers, diffuser, roof, roof scoops, exhaust, intakes and side steps. None for `chassis` and `interior`: a roll cage can't be sold.
- **A page is sorted by price**, not by the car's list.

**For producers:** `[[part]]` in `car.toml`, `tools/addparts.py` (`IMPORT.md`, "Workshop parts"). Take the donor's shaped parts out (`[parts] drop = "shaped"`), or its spoilers hang in the air behind your car.
