+++
claim = "A car's sounds lead from its record in one table through a list of about 53 slots (engine, horn, doors and so on) to groups in a second table and to numbered recordings in named entries of audio.rpf. An engine has groups for load, coasting and idling, each for engine and exhaust."
system = "sound"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "raiden", "phoenix", "mule"]
scope = "cars"
depends_on = ["SOU-001"]
affects = []
unknown = ["Names of the banks (found by the recordings they hold)", "One bank that every petrol engine names once (3d2bda4f) is in none of the three archives searched"]

[[evidence]]
kind = "command"
run = 'python soundrec.py --way vitello raiden'
expect = '''vitello: record 78529595[\s\S]*core.vehicles.engines entry b56530174bc5c54d[\s\S]*raiden: record a4d99b7d[\s\S]*engine: object 04d1d670 \(silent\)[\s\S]*core.vehicles.engines entry e91ca775e52caeea'''

[[evidence]]
kind = "record"
source = "Vice City Studio (DVS-code), sounds.rs and bank.rs, and Puyodead1/gta6-reverse-engineering docs/audio_rel_format.md: layout of the tables and banks; repeated here with an own reader"
+++
The Vitello's engine comes from two banks of its own, with 29 recordings; the rest of its 101 are shared by most cars. The Raiden's engine slot is silent; an extra slot for electric engines leads to 14 recordings, two of them in a bank of its own.
