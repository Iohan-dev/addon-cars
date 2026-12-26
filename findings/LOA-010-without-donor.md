+++
claim = "A car can be built without a donor: skeleton, collision, damage cage, glass and metadata can all be generated from the model."
system = "loading"
level = "inferred"
build = "1.0.2.1"
vehicles = ["public tool only"]
scope = "cars"
depends_on = ["LOA-004", "TYP-004"]
affects = []
unknown = ["Which generated parts hold up in game: the tool's own reports say not verified for many", "Why workshops crash with such cars, as its author warns"]

[[evidence]]
kind = "record"
source = "PROJECT-OASIS 58745e3 (zzXTion, read as a reference, its code is not used)"
+++
What our own box cars (E029, E030, E033) already make anew, on the donor's skeleton, damage cage and metadata:

| Part | Made anew | In game |
|---|---|---|
| visible mesh, all detail levels | yes | works |
| records of the panes, skin numbers | yes (`own-glass.patch`) | panes break (`bx23`) |
| lamp points and lenses | yes (`lamppoints.py`) | work by day and night |
| handling profile under a new name | copied, then changed | works (HAN-001, HAN-004) |
| joints moved, lookup table filled again | yes (`edits.py`) | works |
| skeleton, damage cage, collision shell, layout, looks | no, always the donor's | not tried without one |

So the open part is the last row. It stays open on purpose: it needs a build without a donor for each part and brings nothing while a stock donor exists for every kind of vehicle.

Not our route for now: a donor gives tested values for everything we do not understand. It matters for bodies with no close donor. Values it starts from, for 1,500 kg: bumper 34 kg, bonnet 31, boot lid 21, wing 10, lamp 2.8, spoiler 4.1, mirror 0.67. The seat layout it takes, `8b20ea40`, is shared by most two-seat cars (SEA-007).
