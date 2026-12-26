+++
claim = "Joint flag 0x1000 says the joint has children, 0x8 says it has an angle limit. Flags 0x70 are set on joints that get shifted: wheels, seats, windows, doors, wipers, engine. Without them the game can't shift a window; turning a lid and the springs of a wheel need none."
system = "skeleton"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "cars"
depends_on = ["SKE-001"]
affects = ["DOO-002"]
unknown = ["Meaning of 0x40000 (PROJECT-OASIS sets it, with 0x70, on the wheel, spacer and turn joints it generates)"]

[[evidence]]
kind = "command"
run = 'python jointtable.py flags'
expect = 'right 2209, wrong 0; 0x8 says it has a limit: right 2209, wrong 0'

[[evidence]]
kind = "game"
experiment = "E051-tyre-disc-and-joints.md"
runs = 2
seen = "tyb1, tyb2: 0x70 off both window movers: the glass stays up, on the control it goes down; 0x70 off boot: the lid opens as before"

[[evidence]]
kind = "game"
experiment = "E051-tyre-disc-and-joints.md"
runs = 2
seen = "tyd1, tyd2: 0x70 off the joints of the left front wheel, own skeleton numbers: the hub moves 19 and 22 mm on its spring, on the control 21 and 20"
+++
The first two are exact for all 2,209 joints of the seven cars. The third is read from the names in `tables/joints.tsv` and is weaker. 

E051 shows the use of 0x70 on windows: the game reports the window as open, but the glass stays. A joint that only turns works without it: the Vitello's right door has none.

**For producers:** a window the game is to shift needs 0x70, a wheel doesn't. The donor's joints have it where it belongs.

0x40000 is set on many joints of the suspension and is not understood.
