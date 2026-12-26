+++
claim = "Three things make a lamp: the light on the ground, the lit lens, and the glare. The glare needs its points (coronaPositions) at the lamp; the light on the ground and the lens do not."
system = "lamps"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix"]
scope = "cars"
depends_on = []
affects = ["LAM-002"]
unknown = ["Why high beam still shines without the headlamp's joint"]

[[evidence]]
kind = "game"
experiment = "E018-lamps-and-reflections.md"
runs = 2
seen = "la11, la12: points one metre higher: the glare of the headlamp is gone, lens, tail lamps and light on the ground stay"

[[evidence]]
kind = "game"
experiment = "E008-hidden-joints.md"
runs = 2
seen = "sj33, sj34, at night: without `taillight_l` that lamp stays dark, also when braking, and throws no red on the ground; without `headlight_l` no glare and a dim lens in low beam, high beam still shines"

[[evidence]]
kind = "game"
experiment = "E052-six-small-questions.md"
runs = 2
seen = "lm11, lm12: joints of head and tail lamps 1 m higher: the light on the ground lies farther ahead, the red behind the car is gone, the lens surfaces stay in place"

[[evidence]]
kind = "record"
source = "project log, stage 6c"
+++
