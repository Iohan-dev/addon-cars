+++
claim = "An add-on whose handling file carries the donor's name drives like one with its own name. In the program there is a default table for a name that isn't found, but no effect of it was seen."
system = "handling"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "any vehicle"
depends_on = ["LOA-009"]
affects = []
unknown = []

[[evidence]]
kind = "code"
rva = ["0x2e1bfd0"]
says = "returns a default table when no file with the asked name is listed"

[[evidence]]
kind = "game"
experiment = "E054-leftover-records.md"
runs = 2
seen = "hd1, hd2: with the donor's name and with its own name the slow circle agrees within 1 %, the hubs within 0.7 mm; one of four fast circles differed by 10 %, not repeated"
+++
