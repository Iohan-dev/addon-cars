+++
claim = "A person who is not the player can drive an add-on as well as the stock car; the donor's layout and driving profile are enough."
system = "traffic"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["MET-001", "MET-003"]
affects = ["TRA-002"]
unknown = ["Drives of more than 80 s", "Other body types"]

[[evidence]]
kind = "game"
experiment = "E024-npc-driver.md"
runs = 3
seen = "np13, np14, np15: the created person takes the seat and drives off; in np15 the stock car reaches 9.67 m/s and the add-on 9.35 m/s after 3.5 s, on the same curve"

[[evidence]]
kind = "game"
experiment = "E044-long-drive.md"
runs = 3
seen = "ld1, ld3, ld4: downtown with 22 or more cars near, 80 s each: copy 403, 297, 583 m and no crash, stock car 307, 334, 408 m and one crash"

[[evidence]]
kind = "record"
source = "driving style 786603 and the rules for stuck and waiting are those of Kerosene's Auto Drive (ACDevkit, MIT); its code is not used"
+++
The view `trynpc` creates the person, seats it and gives the task to drive about at 12 m/s.
