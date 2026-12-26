+++
claim = "The game loads the stock textures a model names only for models from its own archives. An add-on gets none (black dials and screens, no badge, no carbon weave) until the mod asks for them with the game's own request function. The request names a level of detail: 0 is the coarsest, 3 the finest. The game uses 1, and 3 for the car the player sits in."
system = "materials"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "asterope2", "thrax", "rumpo", "granger3600lx"]
scope = "any vehicle"
depends_on = ["LOA-001", "LOA-004"]
affects = ["INS-001", "MAT-003", "MAT-004"]
unknown = ["Name 5d7a3a87cc19967d, which models use and no list holds", "Names 9b9e4c13b447d171 and e2a94fec5fcbceb5, which a list holds and the model doesn't"]

[[evidence]]
kind = "game"
experiment = "E031-dials.md"
runs = 2
seen = "in13 to in15: stock cars lit, copies black; in16, in17: a copy is lit only after the stock car of the same model; in18, in19: with the request two Vitello copies and an Asterope copy are lit on their own; in20, in21: carbon weave of the Furai only with the request; sq11 to sq13: black squares and dark spots on sedan, van and SUV copies gone"

[[evidence]]
kind = "game"
experiment = "E048-texture-levels.md"
runs = 6
seen = "tx1, tx2, level 0: dial of the copy blurred, stock car sharp; tx3, tx4, level 3: as sharp as the stock car; tx5, tx6: level 3 only while the player sits in the add-on, sharp as well"

[[evidence]]
kind = "command"
run = '''python texturelist.py --check vitello asterope2 thrax'''
expect = '''vitello_hi 60 names, 60 in the list, 59 the same[\s\S]*thrax_hi 53 names, 52 in the list, 52 the same'''

[[evidence]]
kind = "code"
rva = ["0x518c3e0", "0x518c4c0", "0x4657a0", "0x528f2e0", "0x2eaeb0", "0x528f760", "0x4de7e10", "0x3e42fc0", "0x5e6010", "0x51ac2b0"]
says = "0x518c3e0 marks a file whose source is an archive; 0x518c4c0 and 0x4657a0 give the number and the names of its textures; 0x528f2e0 hands them to the request function 0x2eaeb0 and keeps the request until the model unloads; 0x528f760 raises its weight; 0x4de7e10 takes the highest level anyone holds, 0x3e42fc0 its size; 0x5e6010 and 0x51ac2b0 change the level of a request"
+++

A material names its texture by a 64-bit hash; the pixels lie in `data/ttdb/**.ttpf`. The archive's table of contents lists for each file which textures to load. Files from anywhere else have no such list and are never asked.

**For a producer:** `tools/texturelist.py STARTUP` makes the list from the finished model files, `run.py` puts it into the add-on as `textures.tsv`, and the registration mod asks for it once per add-on. Nothing in the game's data is changed. A stock material or a stock rim used on a new body needs this as much as a copy does.

**Level of detail:** our first requests named level 0, so dials and screens were blurred. Now the mod asks for 1 and raises the add-on the player sits in to 3, with the game's own function (E048). Stock dials and screens can be read like on the stock car.

**Check in game:** put the add-on alone on the apron, with no stock car of the donor's model. Beside a donor everything looks right by accident.
