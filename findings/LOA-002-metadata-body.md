+++
claim = "The vehicle metadata body is one stored entry of packs.rpf (26,083,328 bytes unpacked), read exactly once at boot by DirectStorage, not through the game's file devices."
system = "loading"
level = "inferred"
build = "1.0.2.1"
vehicles = ["phoenix", "vitello"]
scope = "any vehicle"
depends_on = []
affects = []
unknown = []

[[evidence]]
kind = "record"
source = "project log, stage 2b"

[[evidence]]
kind = "command"
run = '''grep -c 'unpacked 17840 ' "$(python3 -c 'from locations import DONORS; print(DONORS)')/packlist.txt"'''
expect = '\d'
+++
