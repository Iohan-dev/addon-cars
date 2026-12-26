+++
claim = "The game picks a car's sounds by the car's own model name, and takes the general default_car if there is no sound record of that name. An add-on has none. The fields audioNameHash and gameName change nothing here."
system = "sound"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "raiden", "mule"]
scope = "cars; two-wheelers fall back to default_bike by the same code"
depends_on = []
affects = ["SOU-002"]
unknown = ["Whether a new record under an add-on's own name would be found (it needs a change to the sound table, not tried)"]

[[evidence]]
kind = "game"
experiment = "E034-sound-record.md"
runs = 4
seen = "sn11, sn12, sn21, sn22: four Vitello copies with different fields and one without got default_car, each in two runs; stock Raiden and Mule got their own record, twice each"

[[evidence]]
kind = "code"
rva = ["0xdef480", "0xdef2c3"]
says = "one-time override (audio object +0x62c, 32-bit name) -> record under the model's 64-bit name -> default_car fb7576cb, or default_bike 5deaa6b8"

[[evidence]]
kind = "command"
run = 'python soundrec.py'
expect = '''car records 262, in the list of cars 260[\s\S]*audioNameHash set 0'''

[[evidence]]
kind = "command"
run = 'python soundrec.py phoenix77gt'
expect = '''no record'''
+++
So a copied car is not silent (E016), but it doesn't sound like its donor either.

This differs from two public projects. PROJECT-OASIS sets `audioNameHash` and also adds an alias under the add-on's name to the sound table; by the code above only the alias can work. Vice City Studio's notes say `gameName` decides; our copy with `gameName = raiden` got `default_car`.

71 stock types have no record of their own either.
