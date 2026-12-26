+++
claim = "A foreign body's lamps look dead or misplaced for two reasons: its lenses don't use the stock lamp shader, and the glow points in the catalogue stay at the donor's lamps. Move the points and the glow sits on the new lens."
system = "lamps"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["LAM-001", "LAM-006", "LAM-007", "SKE-002"]
affects = []
unknown = []

[[evidence]]
kind = "game"
experiment = "E027-lens-shader.md"
runs = 2
seen = "points: fl11 to fl14 seven dots float before the bonnet, fl15 to fl18 they sit on the Furai's lens; shader: fl11, fl13, fl15 to fl18 lens white, fl12, fl14 dark"

[[evidence]]
kind = "game"
experiment = "E025-lamp-stations.md"
runs = 1

[[evidence]]
kind = "record"
source = "project log, 22 Dec; checklist 7; also unsolved upstream"
+++
Measured on the built Furai: the points of 19 of the donor's 22 lamps lie 5 to 30 cm off the new body (`tools/checkcar.py`). Seven of them, the Vitello's high beam, shine in front of the bonnet.

| Lens on the Furai | Lamp shader `03b27476` | Part 11 | Result |
|---|---|---|---|
| as built | no | no | dark |
| `fl14` | no | yes | dark |
| `fl11`, `fl13`, `fl15` | yes | yes | white over the whole face |

On the Vitello the shader makes no visible difference (E027, `la31`), because its points outshine the lens.

**For producers:** give each lens the lamp shader, part 11 and an address, hang it on its lamp joint, and move that lamp's points onto it (`tools/lamppoints.py`). Lamps that are strips on the donor: LAM-007.
