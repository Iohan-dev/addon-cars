+++
claim = "Vehicle types differ in contents, not in format: a motorcycle has no damage cage and no glass data, four collision discs and two rows in the wheel table; a truck with twin rear wheels has ten discs and six rows. Truck and motorcycle carry a stored pose with one matrix per joint, all of them unit matrices."
system = "types"
level = "consistent"
build = "1.0.2.1"
vehicles = ["asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["TYP-001", "WHE-001", "DAM-006"]
affects = []
unknown = ["Handling parts 20fccd1c (SUV, pickup, van, truck), 0d1b158a (pickup) have no names; no word of up to six letters with the usual endings (handlingdata, handling, data) gives them"]

[[evidence]]
kind = "command"
run = 'python typetable.py'
expect = '(?s)bodies in the damage cage\t38\t51\t45\t56\t38\t49\t0\t41\nstored pose\tno\tno\tno\tno\tno\tno\tunit matrices\tunit matrices\nglass data\tyes\tyes\tyes\tyes\tyes\tyes\tno\tyes\nwheel discs in the collision\t8\t8\t8\t8\t8\t8\t4\t10.*wheels in the wheel table\t4\t4\t4\t4\t4\t4\t2\t6'
+++
`tables/types.tsv` has the full comparison. For a producer:

| Type | Differs from the seven cars in |
|---|---|
| Sedan | four doors, four seats; file and metadata otherwise like the Schafter3, down to the shared component catalog and layout |
| SUV | four doors, own layout, an unnamed handling part 20fccd1c, starts dirty (0.7 to 1) |
| Pickup | two doors, no trunk lid of the usual kind, two unnamed handling parts |
| Van | six seats, doors with collision while closed |
| Motorcycle | 89 joints, no cage, no glass, no doors, `BikeHandlingData` instead of the wheel-camber part, own rider layout, type `VEHICLE_TYPE_BIKE` |
| Truck | 103 collision parts, six wheels in the table, all switching distances larger (25, 50, 100, 200 m), a second vehicle in its handling file |

Triangle budgets hardly depend on the type: 130,000 to 175,000 close, 75,000 to 102,000 and 21,000 to 30,000 medium, about 3,000 far. The motorcycle needs 84,000, 36,000, 10,000 and 1,600.

**Stored pose:** each matrix is the joint's place times its inverse bind matrix, so the vehicle at rest. In both files every one is the unit matrix, to one part in a million (255 and 89 joints). It holds nothing that a producer has to make: a car has none, and for a truck or motorcycle it is unit matrices, one per joint.
