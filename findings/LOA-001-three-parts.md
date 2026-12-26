+++
claim = "Before an add-on can spawn, the game needs its base model file, its type, body, family and look record, and a driving profile under its own name. Everything else it lacks shows only in how the car looks."
system = "loading"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["LOA-002", "LOA-003"]
affects = []
unknown = []

[[evidence]]
kind = "game"
experiment = "E007-leave-one-out.md"
runs = 2
seen = "lo11 to lo42, each beside a complete copy: no base file or type record: model unknown; no body, family or profile: crash at the request; no look: never made, no crash; the others spawn"

[[evidence]]
kind = "record"
source = "project log, stage 3 of 21 Dec 2026: the route by which these reach the game"
+++
| Missing | What happens |
|---|---|
| base file, type record | the game does not know the model |
| body record, family record, driving profile | crash at the spawn request |
| look record | no crash, but the car is never made: the request runs out of time |
| object record, part record | only wheels and driver are drawn |
| wheel table | giant brakes, right rims inside out (WHE-001) |
| vehicleinfostr file | stays the rough shell for good |
| `_hi` file | plain rims and panels close up |
| `_mid` file, handlinginfo file, recipes, changeset rows of the model files | no difference seen when spawned by script |

`checkcar.py` tests for all of these.
