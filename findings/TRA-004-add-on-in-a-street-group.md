+++
claim = "An add-on that stands in a street group is put on the streets and driven by the game itself. It takes one changed entry of data.rpf, in memory, and the game reads that entry with a plain file read, once, while it starts. The chance written beside a model in the group does nothing that we could see: every model of the group comes about equally often."
system = "traffic"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "emerus"]
scope = "cars"
depends_on = ["TRA-001", "SOU-001"]
affects = []
unknown = ["How it drives over a longer way", "What happens to a save or a running game when the entry changes"]

[[evidence]]
kind = "command"
run = '''python streets.py c3fc1123 sndnone 16 /dev/null'''
expect = '''sndnone 64%\s+sha256 f15f1198689f8119'''

[[evidence]]
kind = "game"
experiment = "E036-street-group.md"
runs = 6
seen = "copy with 64 % of the group: seen in six runs of six, 1 to 5 cars each, 0 in two controls; in ws11 and ws12 four of them rolled at least 4 m on all four wheels; stock Emerus, in no street group by itself: 6 cars, 0 in all other runs"

[[evidence]]
kind = "game"
experiment = "E061-driver-rule.md"
runs = 3
seen = "dr1, dr2, dr3: two copies with 39 % of the group each came 9 and 16 times, nine stock models 146 times together, 4 to 25 each"

[[evidence]]
kind = "code"
rva = ["0x63fe80", "0x52b02c0"]
says = "the first chooses which model of a group is loaded next, by how many of it are in use, a bonus and a random part; the second picks the next car from the loaded models. Neither reads the chance that stands beside the model"
+++
The cars were counted by the hook that picks a car's sounds (SOU-001): every car the game sets up passes it with its model name.
Take a group that a schedule names, for the place you test (`tools/schedule.py --area`); the donor's own groups may never be used (TRA-001). `tools/streets.py` makes the bytes: the entry has to keep its size, so the longer list takes the place of a list no schedule uses.
A loader that only replaces DirectStorage reads doesn't reach this entry; the first two runs failed for that reason. Our test registrar puts the bytes into the plain read, and only over exactly the stock bytes.
The change to `data.rpf` was allowed by the user for this test only. No profile we install carries it.

**For producers:** an add-on in a street group is as common there as each of the group's other models: with ten models about one car in ten. More of it takes a group with fewer models, not a higher number.
