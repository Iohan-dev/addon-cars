+++
claim = "A lamp of any shape can be lit on a new body by listing it as bulbs (flag 0) with its points spread over the lens. It needs no surface on its joint and no strip material."
system = "lamps"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "asterope2"]
scope = "cars"
depends_on = ["LAM-006"]
affects = ["LAM-002"]
unknown = ["How many points a lamp may have: stock lamps have up to 264"]

[[evidence]]
kind = "game"
experiment = "E027-lens-shader.md"
runs = 2
seen = "fl17: eight red dots on the left tail lens; fl18: both tail lenses drawn as red lines of 60 points; fl15 and fl16, the same lamp as a strip: dark"

[[evidence]]
kind = "game"
experiment = "E030-other-donors.md"
runs = 2
seen = "bs12: saloon with the donor's one point per lamp, one dot on each lens; bs24: the same with a list of 480 points, head, tail and brake lenses covered with dots"

[[evidence]]
kind = "game"
experiment = "E030-other-donors.md"
runs = 2
seen = "bs27, bs28: left front and rear indicator lens of the same saloon flash amber beside the stock car, whose left side flashes too; the right side was not switched on by the call (it is a call for one side, E073)"

[[evidence]]
kind = "game"
experiment = "E033-cures-in-one-car.md"
runs = 2
seen = "ft6a, fr5: 19 lamps of one new body on its own lenses; tail bars with 100 points and the day line with 98 per side look closed from 6 m; the left rear indicator flashes amber with 12 points in rows the tail lamps left free"

[[evidence]]
kind = "game"
experiment = "E068-even-strips.md"
runs = 4
seen = "hlbn, hlbd, hlcn, hlcd: headlamp with one point per beam in its middle, addressed by all lens corners, is filled without dots; seven bare points on the same lens showed as seven dots (hl0d, hl0n)"

[[evidence]]
kind = "code"
rva = ["0x4a9d340", "0x4a93780", "0x591b980"]
says = "SET_VEHICLE_INDICATOR_LIGHTS sets one side: left for 1 (mark e91d4563), right for 0 (f9c8d7fc), each puts the other out. The hazard lights are a call of their own, 0x88638e3b8c6873ba (car, on), mark 45497c0d"

[[evidence]]
kind = "game"
experiment = "E073-crossing-lines.md"
runs = 2
seen = "nl1n, nl2n: lines of light that broke at every crossing (hz0n, old1n) run through once the dark holders lie behind their own line; nl2d: hazard lights on both sides"
+++
**Better for long lamps:** a strip with addresses along the row (LAM-006, E058), which `newcar.sh` makes by itself (E064). Bulbs of this kind look like rows of dots at night (the user's words: Christmas lights). **For a short lens,** a headlamp for example: one point in its middle and the address of that point on all its corners fills the whole lens (E068); several bare points show as dots, also on the stock Vitello's high beam.

**For producers:** `lamppoints.py CAR MODEL_hi.zft DONOR taillight_l:60 taillight_r=-taillight_l:60` spreads the points over the lens (with `-` over its mirror image) and changes the lamp to bulbs; `setfield.py SET NEWSET @FILE` writes them. More points hide the gaps from afar only: 60 on lines of 2.5 m show gaps of 4 cm, 100 look closed from 6 m and like a string of bulbs from 2 m (E068).

Lamps that switch, the brake lamp and the indicators, are bulbs on the Vitello already, so for them only the points move.

The list isn't limited to the donor's length: with `lamp-points.patch` and `VF_LAMP_POINTS=NAME:480` the new car's own list gets spare rows, and `newcar.py` shares them out. Needed where the donor has one point per lamp (Asterope 26 in all, Mule 25, Phoenix 22, Rumpo 21, Deviant 18, Yosemite 16). A lamp the donor's table lacks can't be added this way.

A lamp with one point can also take rows that a shortened lamp of the same car leaves free (E033): `setfield.py CAR:lamp.NAME=FIRST,COUNT,0`.
