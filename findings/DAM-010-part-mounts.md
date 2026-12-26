+++
claim = "Bumpers, mirrors, wings and soft bonnets are held by 1 to 3 mounts in the damage cage. Hits nearby wear a mount down, and when too few are whole the part comes off. A mount that starts nearly worn out lets go far more often; a higher start does not hold the part."
system = "damage"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "cars"
depends_on = ["DAM-007", "DAM-008"]
affects = ["DAM-004"]
unknown = ["Whether a part can be kept on for certain: the limit of whole mounts makes it rarer, not impossible", "What the numbers +0x130 and +0x134 of a mount do"]

[[evidence]]
kind = "command"
run = '''python mounts.py vitello emerus'''
expect = '''vitello: bumper_f 2 mounts, limit 0, start 0.39/0.39;[\s\S]*mirror_l 1 mounts, limit 0, start 1;[\s\S]*emerus:[\s\S]*wing_lf 3 mounts, limit 0, start 0.20/0.20/1'''

[[evidence]]
kind = "code"
rva = ["0x48f440", "0xfb2d90", "0x3d50e20"]
says = "a soft body in state 2 goes to state 4 when joints minus broken ones are no longer above the limit byte (+0x160), when it has no joints, or when of three only 40c96fb3 is left; hits reduce a joint's condition by distance; a pass per car then breaks the parts in state 4 off"

[[evidence]]
kind = "game"
experiment = "E038-part-mounts.md"
runs = 2
seen = "soft parts lost in 12 crashes each: stock 4, mounts starting at 0.04 25, the same with limit -1 5, mounts starting at 10 7"
+++
Headlights and hard parts (doors, lids) take other ways: headlights come off through the physics' collision queue in nearly every crash at 20 m/s, a door or bonnet by a script call.
+0x134 looks like a strength, but a hundred times the value didn't hold the parts, and 5 % of it changed little (E038, attempt 1).

**For producers:** keep the donor's mounts and move them with the part. To make a part come off more easily, lower byte +0x14c of its mounts. Don't promise that a part stays on.
