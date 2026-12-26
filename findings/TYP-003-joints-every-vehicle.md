+++
claim = "19 joint names occur in all thirteen vehicles, 95 in all twelve with four or more wheels. 176 are in all seven sports and muscle cars."
system = "types"
level = "consistent"
build = "1.0.2.1"
vehicles = ["asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["SKE-001", "SKE-006"]
affects = []
unknown = ["Which of them other vehicle types need; on the Vitello see SKE-009"]

[[evidence]]
kind = "command"
run = 'cut -f2 ../tables/joints.tsv | grep -c ^vpdsiteagyrbm'
expect = '19'

[[evidence]]
kind = "command"
run = 'cut -f2 ../tables/joints.tsv | grep -c ^vpdsiteagyr.*m'
expect = '95'
+++
In every vehicle: `chassis`, `chassis_dummy`, `chassis_lowlod`, `bodyshell`, `engine`, `exhaust`, `fuel_tank`, `overheat`, `overheat_2`, `headlight_l`, `hub_*`, `wheel_lf`, `wheel_lr` with their `_drive` joints and `wheel_turn_lf`. `tables/joints.tsv` lists all names with a letter per vehicle.
