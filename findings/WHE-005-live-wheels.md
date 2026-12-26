+++
claim = "The running game keeps camber, track, tyre radius, rim radius and width of each wheel as plain numbers in its wheel object, so they can be tried live."
system = "wheels"
level = "inferred"
build = "1.0.2.1"
vehicles = ["any"]
scope = "any vehicle"
depends_on = ["WHE-001"]
affects = []
unknown = ["Offsets not checked by us"]

[[evidence]]
kind = "record"
source = "VIStancer 3a1bfe7 (Bepsiii, MIT), build 1.0.2.1: radius +1290, rim +1294, width +1298, drawn width +129c, camber +12a8, track +12b4, hub +12b8 of the wheel; height +48 and damping +74 of the suspension (hex)"
+++
Useful to find good numbers in one session. The result then belongs in the wheel table (WHE-001) or in shared wheel parts (WOR-004), where it needs no memory writing.
