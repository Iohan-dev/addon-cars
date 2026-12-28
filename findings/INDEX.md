# Findings

Written by `checks/check_findings.py`; do not edit.

## anatomy

| ID | Level | Claim | Still open |
|---|---|---|---|
| [ANA-001](ANA-001-byte-map.md) | consistent | Every byte of the model files belongs to a known record: 21 of 21 files are walked from the root without overlaps and without unexplained bytes. | Meaning of the records marked layout, mostly soft bodies, collision pieces and distance grids; the last two have no visible effect when missing or wrong (E054) |
| [ANA-002](ANA-002-files-can-be-rebuilt.md) | verified | A model file can be taken apart and its records put in another order with new pointers, as long as none crosses the seam. The game accepts such a file, and it can be put back to the identical bytes. |  |
| [ANA-003](ANA-003-root.md) | consistent | The root of a model file is 0x100 bytes with ten pointers in the base file and eight in _mid and _hi, which lack the damage cage and the damage record. | Root slots 0x40 to 0x58, 0x70, 0x78, 0x90 and 0x98 are empty in all 21 files |
| [ANA-004](ANA-004-seam.md) | verified | The game loads each section of a model file in two blocks at unrelated addresses: all full 64 KiB units, and the rest. No record may lie across the seam between them. |  |

## buying

| ID | Level | Claim | Still open |
|---|---|---|---|
| [BUY-001](BUY-001-store-identity.md) | verified | The shop item of a car is the field itemId of its family record. 364 of 367 families have one, nearly all their own. An add-on made from a donor keeps the donor's key. A key of its own is accepted only while a mod answers the game's item lookup for it. A row added to the running game's price list gives it any price; a purchase also needs a row in the list of what an item consists of and one in the table of what is unlocked for purchase. With all three the game sells the add-on and it is still there after loading; loaded without the mod, the game drops it. | Whether a bought add-on can be taken out of the storage and driven; the test save has no garage; Whether a purchase in one of the game's own shops works the same |
| [BUY-002](BUY-002-owned-cars.md) | consistent | A save keeps one record per owned car, with an ID of its own, the car's family and its list of parts. The program's own calls refuse a family that isn't installed without a crash, but authors of public add-ons report a black screen when an owned add-on is gone. | Whether the scripts that load a garage wait for the missing car for ever, the likely reason for the black screen; it needs an add-on registered by hand on a scratch save; How to take an owned car out of a save |
| [BUY-003](BUY-003-parts-of-an-owned-car.md) | verified | An owned car keeps each fitted part as an inventory item of its own below the car's item. The place depends on the car and the kind of part. A car and a part of our own both survive saving and loading while a mod answers for their items. If the part alone is unknown when the save is loaded, the car stays with its other parts and only that part is missing. | Driving such a car out of its garage; Whether the part comes back if the game was saved in between without it (likely not) |
| [LOA-008](LOA-008-saves.md) | inferred | A story save made in an add-on car loads with the add-on removed and with it back. | An add-on kept in a garage as owned vehicle |

## collision

| ID | Level | Claim | Still open |
|---|---|---|---|
| [COL-001](COL-001-shapes-follow-joints.md) | consistent | Each collision part belongs to a joint. A moved joint must take its shape and its box in the search tree along. |  |
| [COL-002](COL-002-shape-kinds.md) | consistent | The whole car collides with meshes, eight wheel discs and a few boxes. A second list gives single joints their own simple shapes, mostly hulls of eight corners. | What the second list is used for (PROJECT-OASIS gives it wheels, doors and seat backs) |
| [COL-003](COL-003-parts-found-by-shape-hash.md) | consistent | Each collision part is found by a hash stored in its shape, not by its place in the list. The hash is the joaat of a name, for nearly all parts the joint's name with `_coll` behind it, so the same part has the same hash in different cars. | The name of one hash of the cars, fb2ce61e, listed between cargo_volume and chassis_lowlod (no word of up to six letters after chassis_, cargo_, car_, or before _coll, _col, _volume, _lod gives it); names of 45 of the 170 hashes of the other vehicle types |
| [COL-004](COL-004-pieces.md) | consistent | Many collision meshes also carry a tree of cuts: each cut stores both halves with their triangles and the vertices the cut added. | Purpose of the pieces |
| [COL-005](COL-005-inertia-not-used.md) | verified | The inertia numbers, the shape hashes and the numbers for what a part hits, all stored in the collision of the model file, do not change how a car drives or crashes on flat ground. | What the numbers are for; shots, people and other cars were not tried |

## damage

| ID | Level | Claim | Still open |
|---|---|---|---|
| [DAM-001](DAM-001-joint-cells.md) | consistent | Damage bends a cage of cells. Each joint that has a cell stores its place as cell and three fractions, and this repeats its place in the skeleton within 0.03 mm. |  |
| [DAM-002](DAM-002-moved-joint-jumps.md) | verified | A moved joint keeps the donor's cell unless it gets a new one, and then jumps back to the donor's place at the first touch, before the health falls. |  |
| [DAM-003](DAM-003-vertex-cells.md) | consistent | Each mesh vertex stores the same kind of record. If it does not match the vertex, the visible body does not follow the bent cage. |  |
| [DAM-004](DAM-004-loose-parts.md) | inferred | Bumpers and wings can come loose only if their mesh hangs on their own joints. The Vitello spreads its mesh over 86 joints. | When doors and lids come off by a crash alone; bumpers, mirrors, wings and soft bonnets are explained in DAM-010 |
| [DAM-005](DAM-005-engine-health.md) | inferred | Engine health runs from 0 to 1 and falls in steps of any size. The game warns in yellow at about 0.3 to 0.5, in red below, and shows nothing above. |  |
| [DAM-006](DAM-006-only-base-has-cage.md) | consistent | Only the base file holds the cage; the _mid and _hi files rely on it. |  |
| [DAM-007](DAM-007-two-versions.md) | consistent | Every part that can come loose has two bodies in the damage cage, one for the mounted and one for the second state. Bumpers and wings have one body and tear at their seam instead. | When the game switches to the second body |
| [DAM-008](DAM-008-crash-variation.md) | verified | Equal crashes give very different damage. Over nine head-on crashes at 25 m/s the engine of the same car kept between 0.15 and 0.66 of its health, and the front bumper moved between 2 and 21 cm. The stock car varies as much. | What decides the rest of the spread: straight hits still cost between 0.45 and 0.78 of the engine's health |
| [DAM-009](DAM-009-records.md) | verified | Of the damage records in the base file only the soft bodies are needed to spawn: with their count at zero the game crashes. Windows break only with the table of breakable windows. The tearing records and 'damage of a car' are not needed for dents, loose parts or broken glass. | What the record 'damage of a car' does; What the tearing records add to the look of a crash; Whether soft parts come off more easily without the tearing records: 27 against 12 in 18 crashes each, not predicted (E037); The crash without soft bodies was seen once only |
| [DAM-010](DAM-010-part-mounts.md) | verified | Bumpers, mirrors, wings and soft bonnets are held by 1 to 3 mounts in the damage cage. Hits nearby wear a mount down, and when too few are whole the part comes off. A mount that starts nearly worn out lets go far more often; a higher start does not hold the part. | Whether a part can be kept on for certain: the limit of whole mounts makes it rarer, not impossible; What the numbers +0x130 and +0x134 of a mount do |
| [DAM-011](DAM-011-parts-name-car-cells.md) | consistent | The corners of a workshop part name cells of the car's damage cage, not of the small cage in the part's own file. |  |
| [DAM-012](DAM-012-tear-map.md) | verified | Channel 31 of a bumper part's corners is a place on a tear map: a straight projection of the bumper that tells the game where the mesh parts when it breaks in two. It parts at the borders of the cage's three cells. Triangles that reach across a border and aren't hidden by the map are drawn out into long strips. | Whether an add-on's own bumper needs the map too: ours have their front on the chassis; Why a splitter of our own on the bumper still tears into thin strips although map, cells and borders are right |

## doors

| ID | Level | Claim | Still open |
|---|---|---|---|
| [DOO-001](DOO-001-lid-roles.md) | consistent | The joint name bonnet means the lid over the engine and boot the lid over the storage, wherever they sit. On the Vitello the engine cover is at the rear and the storage in the nose. |  |
| [DOO-002](DOO-002-hinge-and-latch.md) | consistent | A lid turns about its joint, and its latch joint lies at the opposite end. The player stands at the latch end. |  |
| [DOO-003](DOO-003-prompt-angle.md) | verified | The prompt opens a lid to a fixed part of its limit: the Vitello's engine cover to 60 %, its nose trunk to all of it. With other limits the angle follows. Copy and stock car agree and repeat within 0.6 degrees. | Where the 60 % come from |
| [DOO-004](DOO-004-latch-breaks.md) | inferred | A crash breaks a lid's latch. After that a light knock throws the stock Vitello's rear cover open. |  |
| [DOO-005](DOO-005-storage-joints.md) | verified | Items in the trunk need the joints body_storage and chassis_lowlod. Without either the trunk opens and offers its prompts, but nothing lies in it. The joint cargo_volume is not needed for them: its collision part is the box of the load space, which the game marks as such. | What a driver or passer-by notices of a missing or wrong cargo_volume box; Which record decides what a car carries |
| [DOO-006](DOO-006-limits-set-the-angle.md) | verified | The limit stored in the joint of a door or lid is the angle to which it opens, less about half a degree. Doors and lids are independent of each other. |  |
| [DOO-007](DOO-007-trunk-size.md) | verified | One field of the type record sets how many things a trunk holds, the same on an add-on as on a stock car: 5a35c197 = 2, effb6d24 or empty = 4, a53b57a1 = 6, 141d3563 = 8, f8c87d86 = 10. It doesn't depend on the body or on the box of the load space. | Whether the game takes as many bags as it reports; one was stowed in a test; Which script gives a car mark 49, which the loadout needs; being the player's own isn't enough |

## glass

| ID | Level | Claim | Still open |
|---|---|---|---|
| [GLA-001](GLA-001-window-records.md) | consistent | The model file has a record for each pane that can break (table HWGV at 0xf0): collision part, mesh section, a frame on the pane, and a map of the distance to the edge in cells of 2.5 cm. | The exact function behind the map: the distance to the outline explains 59 % of the cells (median), up to 86 % on windscreens; What kind 1 (most side windows of supercars) changes; What tiling 0 (small quarter panes) changes; Why two maps of the Thrax pack differently; Which tool or rule decides which panes get a record: two of the Emerus have an unusual one |
| [GLA-002](GLA-002-skin-number.md) | verified | A window breaks in a crash only if two things are there: its record, and a skin number (0 to 3) in the last byte of channel 25 of its vertices. With another number, or without the record, it stays whole in any crash, and shots leave no mark on it. | Which code reads the number; Whether a pane with one skin breaks as finely as one with two; Stones and blows with a weapon |

## handling

| ID | Level | Claim | Still open |
|---|---|---|---|
| [HAN-001](HAN-001-own-profile.md) | verified | A car's driving comes from a named handling profile in a separate catalog, found through the changeset. |  |
| [HAN-002](HAN-002-profile-layout.md) | consistent | The catalog holds 1,097 profiles built from shared component records; 327 models use them. Ten fields are located by name, type and stock value. | The fields without names |
| [HAN-003](HAN-003-own-lookup.md) | verified | An add-on whose handling file carries the donor's name drives like one with its own name. In the program there is a default table for a name that isn't found, but no effect of it was seen. |  |
| [HAN-004](HAN-004-effects.md) | verified | Engine torque is an absolute value: twice the mass halves the acceleration. Brakes and tyre grip scale with the mass. Steering lock sets the slow circle, grip the fast one, drag the end speed; the height of the centre of mass decides whether the car rolls over. | Why a third of the brake force brakes nearly as hard; Why half the gearbox speed and gear ratios x 0.6 change so little; Whether the brake bias weakens braking (a hint in E046); Front-wheel drive turned tighter, not wider; Real top speed, bumps, wet ground, downforce at high speed; Why a start is either quick or slow on the same car |
| [HAN-005](HAN-005-part-sizes.md) | consistent | Every part of a driving profile belongs to one vehicle and the parts of a kind lie back to back. The size of a part is therefore the length of its pool divided by the number of its owners, for all 60 kinds. With that, the profile of each of the 309 stock vehicles that has one can be copied under a new name. |  |

## instruments

| ID | Level | Claim | Still open |
|---|---|---|---|
| [INS-001](INS-001-gadgets.md) | verified | Dials, screens and button marks are surfaces of the car's own model with stock textures. They stay black on an add-on until its textures are requested (MAT-005). The moving part (needles, revs, gear, speed) is a film that the dial set of the type record names; it is drawn only for a model that stands in a render-target preset file, so an add-on must bring one. | Whether the surfaces may be bent; tried only flat, smaller and tilted |

## lamps

| ID | Level | Claim | Still open |
|---|---|---|---|
| [LAM-001](LAM-001-lamp-joints.md) | verified | Three things make a lamp: the light on the ground, the lit lens, and the glare. The glare needs its points (coronaPositions) at the lamp; the light on the ground and the lens do not. | Why high beam still shines without the headlamp's joint |
| [LAM-002](LAM-002-night-strips.md) | verified | A foreign body's lamps look dead or misplaced for two reasons: its lenses don't use the stock lamp shader, and the glow points in the catalogue stay at the donor's lamps. Move the points and the glow sits on the new lens. |  |
| [LAM-003](LAM-003-raytracing-file.md) | inferred | Each car has three ray-tracing files. Their headers are read once at registration; they were never loaded while driving, not even for stock cars. | Whether other graphics settings load them |
| [LAM-004](LAM-004-lamp-sizes.md) | consistent | _mid and _hi list the lamp joints, each with the area of its glowing surface in square metres. The game divides the light of the lens by it: a number too large makes the lens dark, one too small makes it glare. | How exactly the brightness follows the size; x20 and corrections by a factor of about 3 were tried; Why 32 of 320 sizes are not the area, mostly small lamps and coarse levels |
| [LAM-005](LAM-005-raytracing-content.md) | consistent | A ray-tracing file holds one structure for each model of the matching model file, in the same order, and nothing else. | How PengVIn uses the structures; Rest of the tag |
| [LAM-006](LAM-006-stations.md) | verified | A stock lamp glows through a surface of its own under the cover. The component catalogue lists the points of each lamp where the glow is made (coronaPositions, coronaLUT); a bulb's vertices name their point by an address in stream 15 and carry part number 11. | Why eight lamps differ, among them the Vitello's middle brake lamp |
| [LAM-007](LAM-007-any-lamp-as-bulbs.md) | verified | A lamp of any shape can be lit on a new body by listing it as bulbs (flag 0) with its points spread over the lens. It needs no surface on its joint and no strip material. | How many points a lamp may have: stock lamps have up to 264 |

## loading

| ID | Level | Claim | Still open |
|---|---|---|---|
| [LOA-001](LOA-001-three-parts.md) | verified | Before an add-on can spawn, the game needs its base model file, its type, body, family and look record, and a driving profile under its own name. Everything else it lacks shows only in how the car looks. |  |
| [LOA-002](LOA-002-metadata-body.md) | inferred | The vehicle metadata body is one stored entry of packs.rpf (26,083,328 bytes unpacked), read exactly once at boot by DirectStorage, not through the game's file devices. |  |
| [LOA-003](LOA-003-first-registration.md) | inferred | Loose vehicle files must be registered at the first streaming registration of the boot. The first script tick is too late for the changeset. |  |
| [LOA-004](LOA-004-file-set.md) | consistent | A car's files are three fragments (base, _hi, _mid), vehicle info, vehicle info strings, lights and hull files, and an optional handling file; ray-tracing data comes as changes to three more. Names are hashed: 64 bits for fragments, 32 bits for metadata. |  |
| [LOA-005](LOA-005-stage4-crash.md) | verified | A stock car can crash the game after an add-on made from it has been unloaded, because both use the same name for their handling file. | Why one of the crashes stopped at another place (+0x2215c35, a thread that hung) instead of +0x1c3a4de |
| [LOA-006](LOA-006-fade-in.md) | verified | For about 1.0 s after its spawn, and for good if its vehicleinfostr file is missing, a car is shown as its far-distance model: a coarse file of its own in levels.rpf, named in the type record at 576 (5749bd29) as <car>_batchlod. | Whether the batch stays filled after another save is loaded in the same session: the game then makes all batches anew, and our shape is known by then (read in the code, not tried); From which distance a car is drawn with this shape: at 80 m it still has the fine model |
| [LOA-007](LOA-007-name-lookup.md) | inferred | The game asks for a car's name at two places: the text getter, and the panel text object, which also needs a reference to the text table it came from. |  |
| [LOA-009](LOA-009-handling-file-name.md) | consistent | Vehicle Forge renames the key inside a copied handling file but leaves the donor's 64-bit name in it. |  |
| [LOA-010](LOA-010-without-donor.md) | inferred | A car can be built without a donor: skeleton, collision, damage cage, glass and metadata can all be generated from the model. | Which generated parts hold up in game: the tool's own reports say not verified for many; Why workshops crash with such cars, as its author warns |
| [LOA-011](LOA-011-two-records-of-one-name.md) | verified | When two loaded files carry a record under the same name, unloading one can take the other's entry out of the game's list, because the entry is looked for by name only. The game's own cars never share such names; two add-ons of one donor, or an add-on and its donor, share all of the donor's records of designs, and then lose the masks of stripes. | Whether the pointer into the unloaded file, which stays behind, has ever crashed a game; not seen here |

## materials

| ID | Level | Claim | Still open |
|---|---|---|---|
| [MAT-001](MAT-001-ten-shaders.md) | consistent | All seven cars use the same ten shader programs, 22 to 26 materials each. One of them, 4aa38282, serves most of the body and cabin. |  |
| [MAT-002](MAT-002-part-table.md) | verified | Every vertex of the main shader carries a part number (0 to 255) as the fourth byte of its colour. A table of 256 rows in the car's vehicleinfostr file names the material of each number. | What the second and third column (default black, default) are for; Names of 19 of the 70 materials without one |
| [MAT-003](MAT-003-texture-tiers.md) | consistent | Stock model files hold no pictures, only the 64-bit names of textures that lie elsewhere in the archives. Pictures of our own travel inside the model files, once per detail file, so their size must fall with distance. |  |
| [MAT-004](MAT-004-part-numbers.md) | consistent | Part numbers mean the same on every vehicle: 0 is the body, 1 and 5 the lids, 59 to 62 doors and wings, 11 and 12 chrome trim, 23 aluminium, 30 rubber trim, 31 steel, 40 and above the cabin. 54 of 256 rows are equal in all eleven vehicles; painted parts and cabin differ. | Whether the game treats a number specially apart from its row (E020: doors and bonnet) |
| [MAT-005](MAT-005-textures-on-request.md) | verified | The game loads the stock textures a model names only for models from its own archives. An add-on gets none (black dials and screens, no badge, no carbon weave) until the mod asks for them with the game's own request function. The request names a level of detail: 0 is the coarsest, 3 the finest. The game uses 1, and 3 for the car the player sits in. | Name 5d7a3a87cc19967d, which models use and no list holds; Names 9b9e4c13b447d171 and e2a94fec5fcbceb5, which a list holds and the model doesn't |

## metadata

| ID | Level | Claim | Still open |
|---|---|---|---|
| [MET-001](MET-001-program-describes-data.md) | consistent | The game program contains a description of every metadata structure: size, and each field's offset, type, default value, value list, linked structure and the base structure it extends. | Names of about four fifths of all fields (most vehicle fields are named); Links of about one structure field in a hundred; The base of about one structure in forty |
| [MET-002](MET-002-vehicle-table.md) | consistent | The vehicle table in packs.rpf is 131 blocks; every block of records matches one described structure exactly. |  |
| [MET-003](MET-003-type-record.md) | consistent | Each car has one type record of 1,152 bytes with 141 fields, which names its layout, handling, sounds, effects, cameras, tags, distances and limits. | Effect in game of fields that no study has changed yet |
| [MET-004](MET-004-type-spec-recipe-preset.md) | consistent | A car is built from four kinds of record: type (the model), spec (the car with its allowed parts), recipes (random builds with a chance per part) and presets (fixed builds). | What 198 of the 18,375 options refer to: they are neither a part of a car, nor a shared part, nor null |
| [MET-005](MET-005-who-names-the-car.md) | consistent | In the vehicle table the name of the Vitello occurs in seven kinds of field, 46 places in all. | The same list for the other archives (levels.rpf, data.rpf) is only known for the catalog and the handling profile |
| [MET-006](MET-006-per-car-files.md) | consistent | Each car has up to five metadata files: vehicleinfo, vehicleinfostr, handlinginfo, lights and hullinfo. The large vehicle table is the merged content of all vehicleinfo files. | How much a body of another shape floats and splashes wrongly with the donor's hull file; read in the program, not tried in water |
| [MET-007](MET-007-field-table.md) | consistent | Of the 157 values in a type record, 32 are never set on any of the 327 vehicles, and 98 are alike in all seven examined cars. 59 tell the cars apart. | Names of about four fifths of the handling values; Which of the values the game still reads (23 handling values tried one by one in E010, E046 and E063; 9 of them without a clear effect) |
| [MET-008](MET-008-inventory.md) | consistent | Besides its model files and its own metadata files, the Vitello is named in 14 other files: the item list, street and scenario groups, towing, seating choices, interactions, scenarios, the display preset and one script. | Files over 32 MB were only searched by file name; What the 24 files of resource type 11 in levels.rpf that name it are for |
| [MET-009](MET-009-name-in-spec.md) | verified | The spec record of a vehicle has a display name of its own (CVehicleSpecData.gameName). Where it is set, the game shows it instead of the name in the vehicle type. | Whether a workshop or a garage shows the same name |
| [MET-010](MET-010-table-between-the-pools.md) | verified | The header of the vehicle table names one more table (+0x28) that is in no pool. It can lie between two pools, and the compiler's entries in it point to 128 bytes just before it. Whoever makes a pool longer must leave both alone, or the game stops while loading. | What the table is for |

## models

| ID | Level | Claim | Still open |
|---|---|---|---|
| [MES-001](MES-001-turned-boxes.md) | consistent | The model lists, for every detail level, its models, their geometries and one or more turned boxes that enclose each geometry's vertices. | Use of the boxes: with all of them 100 m away the car still looks whole, so not for hiding geometry in the main picture; Meaning of the four numbers |
| [MES-002](MES-002-three-files.md) | consistent | Each car has four detail levels in three files: _hi up to 15 m, _mid with two levels that change at 30 m, and the base file, a rough car of about 3,000 triangles, from about 60 m on. The type record holds the same distances. | That the game switches files at these distances is not tested; Meaning of the last three numbers (120, 500 and 350 m) |
| [MES-003](MES-003-joint-number-width.md) | verified | A section that hangs each vertex on one joint stores the joint's number in one or two bytes, and bit 17 of the first word of its meshlet buffer tells the game which. Without the bit two-byte numbers are read as single bytes: half of the vertices follow the low byte, half the high byte. Stock files take two bytes only when a number is above 255. | Bits 29 to 31 of the same word: bit 30 is set in every stock section with one joint per vertex and never in ours, without a visible effect |
| [MES-004](MES-004-group-spheres.md) | consistent | The index buffer cuts a mesh into groups of up to 128 triangles, each with a sphere of its own. The game leaves out a group whose sphere is not in the picture. | Whether the picture's edge alone decides or the distance too |
| [MES-005](MES-005-one-joint.md) | verified | The head of a triangle list says whether all corners of the mesh hang on one joint: bit 29, with the joint's number in bits 16 to 28. Every mesh of a workshop part has it. Without the bit the game reads a joint number at each corner, and a part has none, so its corners fly about. | What bit 30 says; it is set on nearly all meshes, and a part without it was distorted too |

## seats

| ID | Level | Claim | Still open |
|---|---|---|---|
| [SEA-001](SEA-001-driver-place.md) | verified | The driver's hips sit where the driver's seat joint is. The hands follow the steering wheel's joint, not its mesh. A foot follows a pedal only while it rests on one; otherwise it hangs from the leg. | Why the head rises a quarter less than the hips |
| [SEA-002](SEA-002-camera-follows-wheel.md) | verified | The first-person camera follows the joint of the steering wheel, to the millimetre: 50 cm behind and 24 cm above it on the Vitello, 27 cm without its offset, not the driver's head. The offset in the type record (81257757) is added to that, metre for metre. |  |
| [SEA-003](SEA-003-passenger-feet.md) | verified | The seating layout decides where the passenger's feet are. The seat joint, the drawn floor, the collision floor and the other type fields don't move them. On an add-on made from a donor they stay where the donor's passenger has them. | What in the model file shifts the pose by up to 12 cm between stock cars of one layout; no joint they share explains it |
| [SEA-004](SEA-004-layout.md) | consistent | A car's layout record lists its seats and its entry points. Each seat names its seat joint, each entry point the joints of its door and handle, and the seats it leads to. | Where the player stands is named (EntryTranslation), but its zero point has not been tested in game |
| [SEA-005](SEA-005-lids-are-entry-points.md) | consistent | The lids are entry points too: TRUNK names the joint boot, HOOD the joint bonnet. They lead to no seat. The Vitello's trunk is entered as at the front, every other examined car's at the rear. | Does the prompt disappear if the entry point is missing? (study 6); Why the Vitello's bonnet, which is at the rear, has SIDE_FRONT like all others |
| [SEA-006](SEA-006-missing-joints.md) | consistent | Stock cars leave out joints that their layout names. Emerus has neither boot nor bonnet joint, although its layout has both entry points. No examined car has the boot handle joint (ik_trunk_handle). | Whether a layout's passenger seat, or a place outside the car, may be missing without a fault |
| [SEA-007](SEA-007-shared-layouts.md) | consistent | 327 vehicle types share 135 layouts. A layout stands for a kind of body: 26 two-seat cars share one, 27 four-door saloons another. The Vitello's is shared with one other type. |  |

## skeleton

| ID | Level | Claim | Still open |
|---|---|---|---|
| [SKE-001](SKE-001-common-joints.md) | consistent | The seven cars have 290 to 355 joints. 176 names occur in all of them, 572 in at least one. | Whether a car dents without the 253 that can be hidden |
| [SKE-002](SKE-002-section-mask.md) | consistent | Every mesh section lists the joints its vertices may use: exactly those they name, and joint 0. A vertex on a joint that is missing from the list is not drawn. |  |
| [SKE-003](SKE-003-seat-movers.md) | inferred | The game sets the local place of the seat_base_*_mover and window_*_mover joints itself, with the donor's numbers. On a new body these joints must keep those numbers, and the offset must sit on the joints below them. |  |
| [SKE-004](SKE-004-name-tree.md) | consistent | The skeleton holds a compressed search tree of the joint names, followed by the joints in the order of that tree. | Who searches by name instead of by hash; Exact fields of a tree node |
| [SKE-005](SKE-005-joint-flags.md) | consistent | Joint flag 0x1000 says the joint has children, 0x8 says it has an angle limit. Flags 0x70 are set on joints that get shifted: wheels, seats, windows, doors, wipers, engine. Without them the game can't shift a window; turning a lid and the springs of a wheel need none. | Meaning of 0x40000 (PROJECT-OASIS sets it, with 0x70, on the wheel, spacer and turn joints it generates) |
| [SKE-006](SKE-006-joint-table.md) | consistent | Of the 176 joints all seven cars share, 32 are parts of their own, 15 have a body in the damage cage and 62 are used by none of the model file records examined. | Whether any of the 62 matters in a crash |
| [SKE-007](SKE-007-base-bind-matrices.md) | verified | The car is drawn with the inverse bind matrices of the base file, also close up where the mesh comes from _hi. The local matrices of the base file have no visible effect on a parked car or its lids. | What reads the local matrices; Whether the skeletons of _mid and _hi are used at all |
| [SKE-008](SKE-008-joint-lookup.md) | consistent | The game finds joints through a hash table in the skeleton: slot = name hash modulo table size, else the next free slot. A joint that this search does not reach hangs the game while the car loads. | What the second, small number of each joint in the table is for; Whether the search tree of the names (SKE-004) must match too |
| [SKE-009](SKE-009-joints-by-name.md) | verified | The game finds the working parts of a car by joint name. Hide the joint of a door, a lid, a lamp, the driver's seat or the left front wheel and that function is lost, although mesh and collision are still there. Handles, engine and exhaust joints are not needed to enter, sit and drive. | Rear and right-hand joints were not hidden one by one; What the joints without a visible effect are for |
| [SKE-010](SKE-010-shared-skeleton.md) | verified | The game works out once per skeleton which joint is which and gives the result to every later car with the same three numbers in the skeleton's head (+0x60, +0x64, +0x68). An add-on that keeps its donor's numbers but renames or hides joints breaks the stock donor if it spawns first: its wheels are gone or lie flat. | Which of the three numbers is the key; How the game computes them; Whether added joints break other cars the same way |

## sound

| ID | Level | Claim | Still open |
|---|---|---|---|
| [SOU-001](SOU-001-sound-link.md) | verified | The game picks a car's sounds by the car's own model name, and takes the general default_car if there is no sound record of that name. An add-on has none. The fields audioNameHash and gameName change nothing here. | Whether a new record under an add-on's own name would be found (it needs a change to the sound table, not tried) |
| [SOU-002](SOU-002-borrowed-sounds.md) | verified | A mod can give an add-on the complete sounds of any stock car while the game runs: it fills in the one-time override just before the game picks the record. No file or table is changed, and nothing is left when the mod is gone. | Whether the engine speed fits a car with another gearbox |
| [SOU-003](SOU-003-way-to-recordings.md) | consistent | A car's sounds lead from its record in one table through a list of about 53 slots (engine, horn, doors and so on) to groups in a second table and to numbered recordings in named entries of audio.rpf. An engine has groups for load, coasting and idling, each for engine and exhaust. | Names of the banks (found by the recordings they hold); One bank that every petrol engine names once (3d2bda4f) is in none of the three archives searched |

## traffic

| ID | Level | Claim | Still open |
|---|---|---|---|
| [TRA-001](TRA-001-traffic-choice.md) | consistent | Cars for the streets are picked by place and time: an area of the map has one of 137 schedules, a schedule weighs classes of vehicles for 12 times of day, a class names groups, and a group lists models with a chance each. Only 69 of the 553 street groups are in a schedule, and none of the Vitello's 8 is. | Which driver goes with it (DriverGroup is empty for the Vitello); What uses the 484 street groups that no schedule names |
| [TRA-002](TRA-002-spawned-traffic.md) | verified | A script mod can put an add-on car into traffic without changing any table: it creates the car near the player, seats a civilian and gives a driving task. Three at once work, and once released they drive on as ordinary traffic until the game removes them out of sight. | More than three at once |
| [TRA-003](TRA-003-npc-drives-add-on.md) | verified | A person who is not the player can drive an add-on as well as the stock car; the donor's layout and driving profile are enough. | Drives of more than 80 s; Other body types |
| [TRA-004](TRA-004-add-on-in-a-street-group.md) | consistent | An add-on that stands in a street group is put on the streets and driven by the game itself. It takes one changed entry of data.rpf, in memory, and the game reads that entry with a plain file read, once, while it starts. The chance written beside a model in the group does nothing that we could see: every model of the group comes about equally often. | How it drives over a longer way; What happens to a save or a running game when the entry changes |

## types

| ID | Level | Claim | Still open |
|---|---|---|---|
| [TYP-001](TYP-001-same-format.md) | consistent | A sedan, SUV, pickup, van, motorcycle and truck use the same model file format as the seven cars. All 18 files are walked without unexplained bytes, and every anatomy rule holds. |  |
| [TYP-002](TYP-002-what-differs.md) | consistent | Vehicle types differ in contents, not in format: a motorcycle has no damage cage and no glass data, four collision discs and two rows in the wheel table; a truck with twin rear wheels has ten discs and six rows. Truck and motorcycle carry a stored pose with one matrix per joint, all of them unit matrices. | Handling parts 20fccd1c (SUV, pickup, van, truck), 0d1b158a (pickup) have no names; no word of up to six letters with the usual endings (handlingdata, handling, data) gives them |
| [TYP-003](TYP-003-joints-every-vehicle.md) | consistent | 19 joint names occur in all thirteen vehicles, 95 in all twelve with four or more wheels. 176 are in all seven sports and muscle cars. | Which of them other vehicle types need; on the Vitello see SKE-009 |
| [TYP-004](TYP-004-any-donor.md) | consistent | Everything Vehicle Forge must know about a donor can be found in the game's archives by the model name alone, so any stock vehicle can serve as donor. |  |

## wheels

| ID | Level | Claim | Still open |
|---|---|---|---|
| [WHE-001](WHE-001-wheel-table.md) | verified | Each car has a wheel table in its component catalog. Without it the game draws brakes far too large and faces the right rims inwards. The size of tyre and rim and the ride height come from the tyre disc in the collision data, not from this table. | What tyre width, tyre radius and rim radius are used for (no effect seen, E011); Whether the width of the tyre comes from the disc too; Why the smallest disc at the Mule's twin rear wheels is not the brake |
| [WHE-002](WHE-002-native-wheels.md) | verified | The rims and tyres one sees are parts named by the look, drawn on the wheel joints; they are not in the car's model. A look that names no rims shows tyres with a small hole, one that names neither shows bare brakes. Wheels a car brings in its mesh are drawn as well as those. |  |
| [WHE-003](WHE-003-own-rims.md) | inferred | Mesh hung on a wheel joint turns with the wheel on nearly all spawns and stood still on 3 of 162, with the same file; on 7 more it began to turn some seconds late. So rims of our own can't be relied on. | Why the drawn turning sometimes never starts; a late start of about 100 updates is normal, on stock cars too; Whether the left and right wheels of a car always fail together |
| [WHE-004](WHE-004-left-front-wheel.md) | verified | The left wheel joint of an axle is the reference for that axle: without wheel_lf or wheel_lr the game draws no tyre and rim there, and turns the rim of the right wheel on the same axle inside out. |  |
| [WHE-005](WHE-005-live-wheels.md) | inferred | The running game keeps camber, track, tyre radius, rim radius and width of each wheel as plain numbers in its wheel object, so they can be tried live. | Offsets not checked by us |
| [WHE-006](WHE-006-track-and-width.md) | verified | Track and tyre width of a car can be changed by the game's own shared parts in its look: spacing from -4 to +10 cm per wheel in one slot for both axles and one for each, width likewise from -18 cm. The steps of the slots add up, so 8 cm inwards are possible. | Whether driving changes with the drawn track; What the workshop does with these slots when the player changes the wheels |

## workshop

| ID | Level | Claim | Still open |
|---|---|---|---|
| [WOR-001](WOR-001-appearances.md) | consistent | A vehicle has one family with presets (3 to 77) and looks (3 to 58). The Vitello has 11 and 20; one look is the plain car, the others are named specials with extra parts. An add-on can have more than one look too: any look that names its family is its own. | Whether a look can be chosen at the spawn or is used in traffic |
| [WOR-002](WOR-002-kits.md) | consistent | A car's family record lists every part it may wear. Most parts exist only for that car. A part has a slot, a shop item, shop kinds, features and up to several part models of its own. | How a part of another shape dents and collides; What the features of a part switch on; What the workshop's menu itself shows; only its list call was tried |
| [WOR-003](WOR-003-part-models.md) | consistent | A part model is a small model of its own. It is fixed to a named joint of the car and hides named joints of the car, so that the original piece disappears. Most bring collision shapes and a damage cage of their own, and that cage is a copy of the cage of the car's body that carries the part. In a crash the part follows that body, also when it comes off. | How far a part is dented itself; Parts on lids, wings and joints of their own in a crash |
| [WOR-004](WOR-004-shared-parts.md) | consistent | Paint, trim, tyres, rims, tints, stickers, brakes and wear are shared parts from common files (83 of them for the Vitello), one or more slots each. A look lists one part per slot: the Vitello's looks fill 232 slots, only 17 of them from its own table. | What the game does with a slot that a look leaves empty; Whether changed wheel size and camber parts work on an add-on |
| [WOR-005](WOR-005-workshop-takes-add-ons.md) | verified | The game's own workshop takes an add-on car, asks for the same slots as for its donor, lists and sells the parts of the car's own list, and also parts of our own with a new shape, name and price. The name and price need rows in the running game's item lists. | Other workshops than Euroform Automotive; The cause of the crash PROJECT-OASIS warns of; not seen here; How a page could be opened for the slots that have none (chassis, interior) |
| [WOR-006](WOR-006-liveries-and-wraps.md) | verified | The game lays a livery only on corners that have a place on its picture (channel 30) and a panel number other than 63 (last byte of channel 25). The numbers mean the same panels on all stock cars looked at. A body without them wears nothing, though the workshop still sells the parts, because the list comes from the donor. | Wraps (slot body_kit, channel 31): the test could not put one on, not even on the stock car; What else the panel number does (for windscreen stickers see WOR-007); A livery with a picture of our own in this system: it needs a new record in the game's list of looks |
| [WOR-007](WOR-007-windscreen-stickers.md) | verified | The game's windscreen stickers and sunstrips show only if the corners of the windscreen carry the window's number (first byte of channel 24: 93 left, 94 right half; rear 97, 98), 255 in the last two bytes of that channel, and a place on the pictures of channels 30 and 31. Glass made by Vehicle Forge has none of them: the workshop sells the stickers, takes the money, and nothing shows. | Which of the values a sticker needs one by one: number and places alone weren't enough, all together were; Whether anything of the shop uses the numbers of the side windows (101 to 107); ours still have 0 there |
