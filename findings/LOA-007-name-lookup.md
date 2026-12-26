+++
claim = "The game asks for a car's name at two places: the text getter, and the panel text object, which also needs a reference to the text table it came from."
system = "loading"
level = "inferred"
build = "1.0.2.1"
vehicles = ["phoenix", "vitello"]
scope = "any vehicle"
depends_on = []
affects = []
unknown = []

[[evidence]]
kind = "record"
source = "project log, stage 5c; fault notes, name bar"

[[evidence]]
kind = "code"
rva = ["0x37580d0", "0xc3f5d0", "0xc3f3e0"]
says = "0x37580d0 looks a text label up; 0xc3f5d0 locks the text store and calls it with a table reference; 0xc3f3e0, the only caller of 0xc3f5d0, fills the panel text object"
+++
