+++
claim = "A car's files are three fragments (base, _hi, _mid), vehicle info, vehicle info strings, lights and hull files, and an optional handling file; ray-tracing data comes as changes to three more. Names are hashed: 64 bits for fragments, 32 bits for metadata."
system = "loading"
level = "consistent"
build = "1.0.2.1"
vehicles = ["phoenix", "vitello"]
scope = "any vehicle"
depends_on = ["LOA-001"]
affects = []
unknown = []

[[evidence]]
kind = "command"
run = 'python where.py --names vitello'
expect = '(?s)vitello/handlinginfo.*vitello/hullinfo.*vitello/lights.*vitello/vehicleinfo .*vitello/vehicleinfostr'

[[evidence]]
kind = "game"
experiment = "E007-leave-one-out.md"
runs = 2
seen = "each file left out once: base file needed, vehicleinfostr and _hi missed in the picture, _mid and handlinginfo not missed when spawned by script"

[[evidence]]
kind = "record"
source = "project log, port design"

[[evidence]]
kind = "record"
source = "the public Opel Corsa B add-on v1.0 brings exactly these: three models, vehicleinfo, vehicleinfostr, lights, hullinfo, handlinginfo and three ray-tracing changes"
+++
