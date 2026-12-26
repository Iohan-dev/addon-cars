+++
claim = "The shop item of a car is the field itemId of its family record. 364 of 367 families have one, nearly all their own. An add-on made from a donor keeps the donor's key. A key of its own is accepted only while a mod answers the game's item lookup for it. A row added to the running game's price list gives it any price; a purchase also needs a row in the list of what an item consists of and one in the table of what is unlocked for purchase. With all three the game sells the add-on and it is still there after loading; loaded without the mod, the game drops it."
system = "buying"
level = "verified"
build = "1.0.2.1"
vehicles = ["all 367 stock families"]
scope = "any vehicle"
depends_on = ["LOA-008", "WOR-002"]
affects = []
unknown = ["Whether a bought add-on can be taken out of the storage and driven; the test save has no garage", "Whether a purchase in one of the game's own shops works the same"]

[[evidence]]
kind = "game"
experiment = "E022-shop-item.md"
runs = 2
seen = "it11, it12: own key not valid, donor key and two part keys valid"

[[evidence]]
kind = "game"
experiment = "E035-own-item.md"
runs = 3
seen = "it21, it23: own key valid while the mod answers the lookup; it22, control without it: not valid; a made-up number never valid"

[[evidence]]
kind = "code"
rva = ["0xb1ed80"]
says = "looks a 32-bit key up in the item manager's sorted table and answers with the row or nothing"

[[evidence]]
kind = "code"
rva = ["0x20a0680", "0x3e8d040", "0x3e9b950"]
says = "the script call for the number of costs of an item searches the sorted list at +0x30 (number at +0x38) of the loaded price file; the same search over the list at +0x60 gives the number of its selling prices. In the file these are the maps 11f28028 and 6778ed8b"

[[evidence]]
kind = "code"
rva = ["0x2ed2440", "0x2ec3ca0", "0x6132a0"]
says = "the purchase asks for mark 8 of the item in the table of unlocks (pointer at +0xa922f90); a key without a row there is refused with code b1362542, the one seen in E071 (bq1)"

[[evidence]]
kind = "record"
source = "place of the item database: VI-Katana report (5TXdYWK) and Reinforced Vehicle Parts (maltyjava); answering the lookup: VISE (letilav0), there for clothes; repeated here with own tools"

[[evidence]]
kind = "game"
experiment = "E071-price-and-buying.md"
runs = 3
seen = "by3, by4: with one more row in the loaded list the Furai's own item costs 750,000, 21 other items unchanged, original list put back; bu5: purchase refused with code 1ae73071, no money taken"

[[evidence]]
kind = "game"
experiment = "E071-price-and-buying.md"
runs = 4
seen = "ub1, ub2: with rows in all three lists the purchase costs exactly the price and puts one car into the storage; uo1, uo2: it is there after a new start; un2, un3: without the mod the game drops it, for good once saved"

[[evidence]]
kind = "code"
rva = ["0x2b24f80", "0x93e950", "0x2b261e0", "0x2b25f60"]
says = "the table of unlocks: add a row, find one, write the rows without mark 0x80 into a save, read them back and skip keys without a row"

[[evidence]]
kind = "code"
rva = ["0x2eb5cd0", "0x33397f0"]
says = "a purchase first searches the sorted list at +0x18 (number at +0x20, rows of 0x40 bytes) of the loaded price file for the item; without a row it writes code 1ae73071. In the file this is the map 77378909"

[[evidence]]
kind = "command"
run = 'python items.py vitello phoenix'
expect = '''vitello: family \w+ item fc4e8c1a .*this item: 1\nphoenix: family \w+ item 6f433a91 .*this item: 1'''

[[evidence]]
kind = "command"
run = 'python items.py'
expect = '''367 families, 364 with an item, 362 different'''

[[evidence]]
kind = "command"
run = 'python where.py --hash 6f433a91 fc4e8c1a'
expect = '''vitello/vehicleinfo \d+ fc4e8c1a CVehicleSpecData.itemId x1[\s\S]*phoenix/vehicleinfo \d+ 6f433a91 CVehicleSpecData.itemId x1'''

[[evidence]]
kind = "record"
source = "a public shop mod keeps a list of 147 cars with item keys; 145 keys are those of the car's family record (items.py --compare)"

[[evidence]]
kind = "record"
source = "PandaMart 7 (Leering, MIT), source read on 25 Dec 2026: cars the game never sells get a copy of a sold car's row of costs under their own key, in memory; the car is then added by the game's own script calls (E060)"

[[evidence]]
kind = "command"
run = 'python catalog.py --prices vitello'
expect = '''=82f1e033[\s\S]*=c96fec6b[^\n]*=750000[\s\S]*=f84593a4[^\n]*=43750'''
+++
The key also names a row in each of the 13 language tables of `data.rpf` (row 602), that is the item's shown name.

**The item database** is four files in `pack/story000/story000.rpf` (`tools/catalog.py`): items, prices, awards and shop lists. The Vitello's item stands in the first three (750,000 to buy) and in no shop list, and so does the Phoenix's. So these two aren't sold by such a list at all.

A new key in the family record alone is not enough (E022). The test mod's `item.rs` answers the lookup with a copy of the donor's row under our key; then the game calls it valid (E035).

**A price of its own** (E071): the loaded price file holds the sorted list of costs at +0x30 with its number at +0x38. A mod can put a longer copy there with one more row, the donor's under the new key; it is gone when the game closes. The number can be any. 

**Buying** (E071) takes two more rows in the running game, both copies of the donor's: one in the list of items (+0x18, number at +0x20 of the same file) and one in the table of unlocks (pointer at +0xa922f90). The second is added with the game's own function and taken out again (`unlock.rs`). Then the game's own purchase works.

**What players must know:** if they load and save once without the mod, the car is gone and the money isn't given back.

**For producers:** keep the donor's key for now, unless your mod answers the lookup. With the donor's key the add-on counts as the donor in a shop; do not sell it. Saves hold the key, so changing it later touches cars already bought.
