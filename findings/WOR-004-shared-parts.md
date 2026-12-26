+++
claim = "Paint, trim, tyres, rims, tints, stickers, brakes and wear are shared parts from common files (83 of them for the Vitello), one or more slots each. A look lists one part per slot: the Vitello's looks fill 232 slots, only 17 of them from its own table."
system = "workshop"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "any vehicle"
depends_on = ["WOR-002", "MET-004"]
affects = ["WHE-003"]
unknown = ["What the game does with a slot that a look leaves empty", "Whether changed wheel size and camber parts work on an add-on"]

[[evidence]]
kind = "command"
run = 'python slots.py --only "wheel|rims|tyre" vitello'
expect = '''vitello: 20 looks, 232 slots[\s\S]*wheel_camber_front +wheel_camber_fronts[\s\S]*rims +wheels +in +19 looks, 11 parts[\s\S]*tyres +wheels +in +19 looks, 4 parts'''
+++
The files are `_common/NAME` in the metadata archive of `packs.rpf`; `tools/slots.py CAR` lists slot, file and parts. The slot's name is mostly the file's name without a plural s.

Slots of the wheels: `rims`, `tyres`, `tyres_rear`, `tyres_wall`, `tyres_tread`, `wheel_size`, `wheel_width`, `wheel_spacing`, `wheel_camber`, `wheel_rim_size`, `wheel_rim_offset` (with `_front` or `_rear` for one axle), `brakediscs`, `calipers_sticker`. So the game has parts of its own for camber, track and wheel size; a mod that writes to memory is not needed for that.

**For producers:** an add-on may use any shared part, since these do not belong to a car. Its own body parts must be in its own family record (WOR-002).
