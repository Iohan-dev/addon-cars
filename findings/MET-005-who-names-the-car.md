+++
claim = "In the vehicle table the name of the Vitello occurs in seven kinds of field, 46 places in all."
system = "metadata"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["MET-004"]
affects = ["LOA-004"]
unknown = ["The same list for the other archives (levels.rpf, data.rpf) is only known for the catalog and the handling profile"]

[[evidence]]
kind = "command"
run = '''python meta.py --refs vitello'''
expect = '''1 CVehicleModElementData.Asset[\s\S]*20 CVehiclePresetData.Handling[\s\S]*11 CVehicleRecipeData.Handling[\s\S]*11 CVehicleRecipeData.vehicleType[\s\S]*1 CVehicleSpecData.vehicleType[\s\S]*1 CVehicleTypeData.gameName[\s\S]*1 CVehicleTypeData.handlingId'''
+++
