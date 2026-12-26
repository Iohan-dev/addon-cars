+++
claim = "The first-person camera follows the joint of the steering wheel, to the millimetre: 50 cm behind and 24 cm above it on the Vitello, 27 cm without its offset, not the driver's head. The offset in the type record (81257757) is added to that, metre for metre."
system = "seats"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "any vehicle"
depends_on = ["SEA-001"]
affects = []
unknown = []

[[evidence]]
kind = "game"
experiment = "E012-seat-camera-damage-fields.md"
runs = 2
seen = "sd11, sd12: offset raised by 0.43 m, the first-person view looks over the car"

[[evidence]]
kind = "record"
source = "fault notes 5: within 2 mm on two cars"

[[evidence]]
kind = "game"
experiment = "E028-five-predictions.md"
runs = 2
seen = "pm11, pm12: wheel joint up 8 and back 5 cm moves the camera 7.9 up and 5.2 back; seat up 10 cm moves it 0.0"

[[evidence]]
kind = "game"
experiment = "E053-joints-lids-camera.md"
runs = 2
seen = "cm11, cm12: offsets of -0.03, 0 and 0.10 m put the camera at 0.651, 0.681 and 0.781 m"

[[evidence]]
kind = "game"
experiment = "E057-shared-skeleton.md"
runs = 2
seen = "jv1, jv2: steering wheel joint hidden: camera 69 cm lower, black picture"
+++

186 of 327 types use the offset. **For producers:** to open the view over a high steering wheel, change this value (`lab/fields.sh SET NAME:type.b7679d5b.81257757=X,Y,Z`) before moving the wheel.
