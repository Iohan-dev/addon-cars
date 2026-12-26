+++
claim = "The catalog holds 1,097 profiles built from shared component records; 327 models use them. Ten fields are located by name, type and stock value."
system = "handling"
level = "consistent"
build = "1.0.2.1"
vehicles = ["phoenix"]
scope = "any vehicle"
depends_on = ["HAN-001"]
affects = ["HAN-004", "HAN-005"]
unknown = ["The fields without names"]

[[evidence]]
kind = "command"
run = 'python handling_map.py'
expect = 'profiles=1097 keys=1096 components=3481 models=327 anchors=10'

[[evidence]]
kind = "record"
source = "ViceHook 4ebd068 (0x000NULL, MIT), notes in src/handling.cpp: the wheels record in memory has the places of the one in the file, and +392 is the mass of a wheel; tried by us in E046"

[[evidence]]
kind = "record"
source = "PROJECT-OASIS 58745e3 (zzXTion, read as a reference, its code is not used): names more fields; its engine power formula is kW = torque x rpm x 2 pi / 60000"
+++
Fields named by that project, as pool + offset, not yet checked by us: 93+32 fEngineTorqueMultiplier, 93+24 fEngineInertia (tried since, E063), 65+8 mass, 86+180 fBrakeForce, 86+8 fSteeringLock, 86+96 fDriveBias (front share), 111+184 list of gears (first entry is reverse), 111+216 final drive, 13+32 torque curve in pool 118 (rpm, share).
