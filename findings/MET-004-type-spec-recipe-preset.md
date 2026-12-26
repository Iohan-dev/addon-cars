+++
claim = "A car is built from four kinds of record: type (the model), spec (the car with its allowed parts), recipes (random builds with a chance per part) and presets (fixed builds)."
system = "metadata"
level = "consistent"
build = "1.0.2.1"
vehicles = ["all 327 stock vehicles"]
scope = "any vehicle"
depends_on = ["MET-002"]
affects = ["WOR-001", "WOR-002", "BUY-001", "TRA-001"]
unknown = ["What 198 of the 18,375 options refer to: they are neither a part of a car, nor a shared part, nor null"]

[[evidence]]
kind = "command"
run = '''python model.py vitello'''
expect = '''types 327 specs 367 recipes 4772 presets 3879[\s\S]*recipes without a spec 0 presets without a spec 0[\s\S]*types used by specs 327[\s\S]*'100': 23562[\s\S]*vitello +specs 1 recipes 11 presets 20 usable mods 138'''
[[evidence]]
kind = "command"
run = '''python model.py --shared'''
expect = '''shared parts 32801; options that are no part of the vehicle table: 2378, null True, shared parts 2179, neither 198'''
+++

- **Type** (`CVehicleTypeData`): one per model.
- **Spec** (`CVehicleSpecData`): the ownable car: `vehicleType`, `usableMods`, `modSets`, `disabledSlots`, `itemId`, tags. All 327 types have one; some have up to three.
- **Recipe** (`CVehicleRecipeData`): `Slots`, each a list of parts with chances that add up to 100; `null` means no part. Recipes can include `childRecipes`.
- **Preset** (`CVehiclePresetData`): one exact build with `defaultMods` and `colour`.
- **Part** (`CVehicleModData`): `slot`, `category`, `Features`, `itemId`.

Vehicle Forge's "family", "children" and "appearances" are spec, recipes and presets.

**Shared parts:** 32,801 parts that any car may name (paints, liveries, stickers, wheels) stand in one file of `data.rpf` (row 476), in the same kind of record as the parts of a car. So an option of ours may name one without bringing it along.

**Chances:** 326 of 23,888 slots don't add up to 100, mostly by one or by a rounding (99, 100.7, 96). So the game probably takes them as weights; inferred, the code was not read.
