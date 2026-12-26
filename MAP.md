# How the systems depend on each other

Written by `tools/depmap.py` from the links in the findings; do not edit. An arrow A → B means: B rests on A, so a change of A can break B.

```mermaid
flowchart LR
  anatomy -->|1| collision
  anatomy -->|1| damage
  anatomy -->|1| materials
  anatomy -->|2| models
  anatomy -->|3| skeleton
  anatomy -->|3| types
  collision -->|2| damage
  collision -->|1| glass
  collision -->|1| handling
  collision -->|1| types
  damage -->|2| doors
  damage -->|1| seats
  damage -->|1| types
  doors -->|1| damage
  doors -->|1| seats
  glass -->|1| damage
  handling -->|1| types
  loading -->|3| handling
  loading -->|2| materials
  loading -->|2| metadata
  loading -->|1| wheels
  materials -->|1| glass
  materials -->|1| instruments
  materials -->|2| lamps
  materials -->|1| models
  materials -->|1| types
  metadata -->|1| buying
  metadata -->|3| handling
  metadata -->|1| instruments
  metadata -->|4| loading
  metadata -->|1| materials
  metadata -->|1| seats
  metadata -->|1| sound
  metadata -->|5| traffic
  metadata -->|1| types
  metadata -->|3| workshop
  models -->|1| doors
  models -->|1| glass
  models -->|3| lamps
  models -->|2| skeleton
  seats -->|3| doors
  skeleton -->|1| collision
  skeleton -->|2| damage
  skeleton -->|3| doors
  skeleton -->|1| glass
  skeleton -->|2| lamps
  skeleton -->|1| models
  skeleton -->|3| seats
  skeleton -->|2| types
  skeleton -->|2| wheels
  skeleton -->|1| workshop
  types -->|1| loading
  wheels -->|1| types
  workshop -->|1| buying
  workshop -->|1| skeleton
  workshop -->|2| wheels
```

| From | To | Links |
|---|---|---|
| anatomy | collision | ANA-003 → COL-002 |
| anatomy | damage | ANA-003 → DAM-006 |
| anatomy | materials | ANA-001 → MAT-003 |
| anatomy | models | ANA-001 → MES-001, ANA-001 → MES-002 |
| anatomy | skeleton | ANA-001 → SKE-004, ANA-001 → SKE-008, ANA-004 → SKE-007 |
| anatomy | types | ANA-001 → TYP-001, ANA-002 → TYP-001, ANA-004 → TYP-001 |
| collision | damage | COL-001 → DAM-002, COL-004 → DAM-007 |
| collision | glass | COL-001 → GLA-001 |
| collision | handling | COL-005 → HAN-004 |
| collision | types | COL-003 → TYP-001 |
| damage | doors | DAM-002 → DOO-001, DAM-008 → DOO-004 |
| damage | seats | DAM-002 → SEA-001 |
| damage | types | DAM-006 → TYP-002 |
| doors | damage | DOO-004 → DAM-004 |
| doors | seats | DOO-001 → SEA-005 |
| glass | damage | GLA-001 → DAM-004 |
| handling | types | HAN-005 → TYP-004 |
| loading | handling | LOA-001 → HAN-001, LOA-005 → HAN-003, LOA-009 → HAN-003 |
| loading | materials | LOA-001 → MAT-005, LOA-004 → MAT-005 |
| loading | metadata | LOA-002 → MET-002, LOA-004 → MET-006 |
| loading | wheels | LOA-001 → WHE-001 |
| materials | glass | MAT-002 → GLA-001 |
| materials | instruments | MAT-005 → INS-001 |
| materials | lamps | MAT-002 → LAM-006, MAT-004 → LAM-006 |
| materials | models | MAT-003 → MES-001 |
| materials | types | MAT-005 → TYP-004 |
| metadata | buying | MET-004 → BUY-001 |
| metadata | handling | MET-001 → HAN-002, MET-003 → HAN-001, MET-007 → HAN-002 |
| metadata | instruments | MET-003 → INS-001 |
| metadata | loading | MET-005 → LOA-004, MET-006 → LOA-001, MET-008 → LOA-001, MET-009 → LOA-007 |
| metadata | materials | MET-006 → MAT-002 |
| metadata | seats | MET-003 → SEA-004 |
| metadata | sound | MET-003 → SOU-001 |
| metadata | traffic | MET-001 → TRA-003, MET-003 → TRA-001, MET-003 → TRA-003, MET-004 → TRA-001, MET-008 → TRA-001 |
| metadata | types | MET-006 → TYP-004 |
| metadata | workshop | MET-004 → WOR-001, MET-004 → WOR-002, MET-004 → WOR-004 |
| models | doors | MES-003 → DOO-001 |
| models | glass | MES-003 → GLA-002 |
| models | lamps | MES-002 → LAM-003, MES-002 → LAM-005, MES-003 → LAM-006 |
| models | skeleton | MES-001 → SKE-002, MES-002 → SKE-007 |
| seats | doors | SEA-004 → DOO-001, SEA-005 → DOO-003, SEA-005 → DOO-005 |
| skeleton | collision | SKE-001 → COL-001 |
| skeleton | damage | SKE-001 → DAM-001, SKE-001 → DAM-004 |
| skeleton | doors | SKE-005 → DOO-002, SKE-009 → DOO-001, SKE-009 → DOO-005 |
| skeleton | glass | SKE-004 → GLA-001 |
| skeleton | lamps | SKE-002 → LAM-002, SKE-009 → LAM-002 |
| skeleton | models | SKE-001 → MES-003 |
| skeleton | seats | SKE-001 → SEA-004, SKE-003 → SEA-001, SKE-009 → SEA-001 |
| skeleton | types | SKE-001 → TYP-003, SKE-006 → TYP-003 |
| skeleton | wheels | SKE-002 → WHE-003, SKE-009 → WHE-004 |
| skeleton | workshop | SKE-001 → WOR-003 |
| types | loading | TYP-004 → LOA-010 |
| wheels | types | WHE-001 → TYP-002 |
| workshop | buying | WOR-002 → BUY-001 |
| workshop | skeleton | WOR-003 → SKE-006 |
| workshop | wheels | WOR-004 → WHE-002, WOR-004 → WHE-003 |

## What carries the most

| Finding | Level | Others resting on it | Claim |
|---|---|---|---|
| MET-001 | consistent | 62 | The game program contains a description of every metadata structure: size, and each field's offset, type, default value, value list, linked structure and the base structure it extends. |
| LOA-002 | inferred | 62 | The vehicle metadata body is one stored entry of packs.rpf (26,083,328 bytes unpacked), read exactly once at boot by DirectStorage, not through the game's file devices. |
| MET-002 | consistent | 61 | The vehicle table in packs.rpf is 131 blocks; every block of records matches one described structure exactly. |
| SKE-001 | consistent | 46 | The seven cars have 290 to 355 joints. 176 names occur in all of them, 572 in at least one. |
| MET-004 | consistent | 46 | A car is built from four kinds of record: type (the model), spec (the car with its allowed parts), recipes (random builds with a chance per part) and presets (fixed builds). |
| ANA-001 | consistent | 44 | Every byte of the model files belongs to a known record: 21 of 21 files are walked from the root without overlaps and without unexplained bytes. |
| MET-008 | consistent | 35 | Besides its model files and its own metadata files, the Vitello is named in 14 other files: the item list, street and scenario groups, towing, seating choices, interactions, scenarios, the display preset and one script. |
| MET-006 | consistent | 35 | Each car has up to five metadata files: vehicleinfo, vehicleinfostr, handlinginfo, lights and hullinfo. The large vehicle table is the merged content of all vehicleinfo files. |
| MET-005 | consistent | 35 | In the vehicle table the name of the Vitello occurs in seven kinds of field, 46 places in all. |
| LOA-004 | consistent | 35 | A car's files are three fragments (base, _hi, _mid), vehicle info, vehicle info strings, lights and hull files, and an optional handling file; ray-tracing data comes as changes to three more. Names are hashed: 64 bits for fragments, 32 bits for metadata. |
| LOA-003 | inferred | 35 | Loose vehicle files must be registered at the first streaming registration of the boot. The first script tick is too late for the changeset. |
| LOA-001 | verified | 35 | Before an add-on can spawn, the game needs its base model file, its type, body, family and look record, and a driving profile under its own name. Everything else it lacks shows only in how the car looks. |
