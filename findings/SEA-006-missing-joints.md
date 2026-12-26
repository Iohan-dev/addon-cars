+++
claim = "Stock cars leave out joints that their layout names. Emerus has neither boot nor bonnet joint, although its layout has both entry points. No examined car has the boot handle joint (ik_trunk_handle)."
system = "seats"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "cars"
depends_on = ["SEA-004"]
affects = []
unknown = ["Whether a layout's passenger seat, or a place outside the car, may be missing without a fault"]

[[evidence]]
kind = "command"
run = '''python layout.py --joints vitello phoenix deviant schafter3 italirsx thrax emerus'''
expect = '''vitello: 10 joints named, 1 missing \{'ik_trunk_handle'[\s\S]*emerus: 15 joints named, 6 missing'''
+++

So the game must cope with a missing joint, at least for lids and for places outside the car (`trans_ext_boot`, a place to hold on at the rear). All seven cars do have every inner seat, door and door handle joint that their layout names. Tried on the Vitello by hiding the names (E008): without both door handles everything works; without a door's joint that door stays shut and the player goes through it; without the driver's seat the player takes the other one; without `boot` and `bonnet` no lid opens and no prompt appears. None of these stops the game.

The name `ik_trunk_handle` was found by trying words as well (chance match: 4 in 100). The names `trans_ext_boot` and `door_extra_1` (the second door joint of the boot) were found by trying words; the first fits its neighbours `trans_ext_bonnet`, `trans_ext_left` and `trans_ext_right`, the second may be a chance match (about 3 in 100).
