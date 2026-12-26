+++
claim = "One field of the type record sets how many things a trunk holds, the same on an add-on as on a stock car: 5a35c197 = 2, effb6d24 or empty = 4, a53b57a1 = 6, 141d3563 = 8, f8c87d86 = 10. It doesn't depend on the body or on the box of the load space."
system = "doors"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "furai"]
scope = "cars"
depends_on = ["DOO-005"]
affects = []
unknown = ["Whether the game takes as many bags as it reports; none was stowed in a test", "When a trunk offers a loadout or a place for a bag: a stock Vitello and a stock Thrax didn't, so it isn't the car"]

[[evidence]]
kind = "game"
experiment = "E059-rim-size-and-trunk.md"
runs = 2
seen = "tka1, tka2: four copies of one car, one value each, report 8, 4, 6 and 10 free places; Furai and Vitello 2 in every run"

[[evidence]]
kind = "game"
experiment = "E070-trunk-choices.md"
runs = 2
seen = "thx1, thx2: the open trunk of a stock Thrax offers a weapon, cash and Clear trunk, no loadout and no bag, like the Vitello and the Furai"

[[evidence]]
kind = "command"
run = '''python trunksizes.py'''
expect = '''5a35c197 .*free in an empty trunk \[2\][\s\S]*effb6d24 .*\[4\][\s\S]*a53b57a1 .*\[6\][\s\S]*141d3563 .*\[8\][\s\S]*f8c87d86 .*\[10\]'''

[[evidence]]
kind = "code"
rva = ["0x3706f50"]
says = "turns field +0x138 of the car's type record (90fd77d1) into one of five items and returns that item's places less one, changed by what lies in the trunk; empty counts as effb6d24"
+++

**For producers:** a car made from a donor has the donor's trunk size. Another one is a single value: `90fd77d1` in the type record. The size is the number the title reports, not what fits into the picture. Credit for the field: realistic-trunks (Tokochev23, MIT), whose numbers for two of the values differ from the measured ones.
