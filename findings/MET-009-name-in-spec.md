+++
claim = "The spec record of a vehicle has a display name of its own (CVehicleSpecData.gameName). Where it is set, the game shows it instead of the name in the vehicle type."
system = "metadata"
level = "verified"
build = "1.0.2.1"
vehicles = ["asterope2", "granger3600lx"]
scope = "any vehicle"
depends_on = ["MET-004"]
affects = ["LOA-007"]
unknown = ["Whether a workshop or a garage shows the same name"]

[[evidence]]
kind = "command"
run = 'python displayname.py'
expect = '(?s)vitello: empty.*italirsx: italirsx.*asterope2: asterope2\ngranger3600lx: granger3600lx\nyosemite1500: yosemite1500\nrumpo: empty\nsanchez: sanchez\nmule: empty'

[[evidence]]
kind = "game"
experiment = "E030-other-donors.md"
runs = 6
seen = "bs11, bs12, bs13, bs20: box saloon with the field copied from the donor shows ASTEROPE GZ; bs14 and, on the Granger, bs15: field set to our text, BOX CAR (2026)"
+++
Five of thirteen vehicles have it: Itali RSX, Asterope, Granger, Yosemite, Sanchez. The make comes from the vehicle type either way.

**For producers:** a car on one of these donors needs the field set to its own text (`any-body.patch`); `checkcar.py` fails the donor's name.
