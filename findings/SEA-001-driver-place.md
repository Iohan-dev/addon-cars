+++
claim = "The driver's hips sit where the driver's seat joint is. The hands follow the steering wheel's joint, not its mesh. A foot follows a pedal only while it rests on one; otherwise it hangs from the leg."
system = "seats"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix"]
scope = "cars"
depends_on = ["SKE-003", "SKE-009", "DAM-002"]
affects = ["SEA-002", "SEA-005"]
unknown = ["Why the head rises a quarter less than the hips"]

[[evidence]]
kind = "game"
experiment = "E028-five-predictions.md"
runs = 2
seen = "pm11, pm12: seat joints up 10 cm: hips +9.6, head +7.5 to 8.3, hands within 2 cm of the wheel, right foot +8 cm; wheel joint up 8 and back 5 cm: hands +7.5 and -3.9 cm, hips 0"

[[evidence]]
kind = "record"
source = "project log, 22 Dec; fault notes 1"
+++
**For producers:** place `seat_dside_f` and `seat_base_lf` for the body, `steeringwheel` for hands and view, then the pedals. Move the wheel's mesh together with its joint, or the hands grip the air.
