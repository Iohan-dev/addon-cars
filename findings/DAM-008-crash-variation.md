+++
claim = "Equal crashes give very different damage. Over nine head-on crashes at 25 m/s the engine of the same car kept between 0.15 and 0.66 of its health, and the front bumper moved between 2 and 21 cm. The stock car varies as much."
system = "damage"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["DAM-005"]
affects = ["DAM-004", "DOO-004"]
unknown = ["What decides the rest of the spread: straight hits still cost between 0.45 and 0.78 of the engine's health"]

[[evidence]]
kind = "game"
experiment = "E004-normal-variation.md"
runs = 3

[[evidence]]
kind = "game"
experiment = "E045-crash-place.md"
runs = 3
seen = "cs1 to cs3: place, angle and speed explain 3 % of the spread over 26 crashes; nine crashes alike to 1 degree and 25 cm cost 0.37 to 1.00 of the engine's health"

[[evidence]]
kind = "game"
experiment = "E045-crash-place.md"
runs = 1
seen = "cs4, twelve crashes, limits written before: turned by more than 3 degrees, median loss 1.00 (six crashes, four total losses); straight 0.65 (six, none)"
+++

Lid angles opened by prompt repeat within 0.6 degrees, so doors can be measured in single runs. Damage can't.

The place of impact is not the reason (E045): crashes that agree to 1 degree and 25 cm differ as much as all others. **A car that is turned by more than 3 degrees when it hits loses more** (E045, `cs4`): the median is all of the engine's health, against 0.65 for straight hits. Of the seventeen turned crashes in all four runs, twelve were total losses; of the 22 straight ones, three.

**Order counts too.** In the first rounds of E045 the first car of a run lost 0.67 in the median, the second 1.00: the first crash pushes the obstacle seven metres away, against the wall. Seen afterwards, not predicted; `gd12`, `gd13`, `nc1` and `nc2` show the same with other cars.

**For producers:** change the order of the cars from run to run, leave out crashes where the car came in turned, and compare a new car with its donor over at least eight crashes each, and compare medians.
