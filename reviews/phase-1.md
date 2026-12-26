# Review after phase 1: anatomy of the Vitello

Numbers come from `findings/INDEX.md`; each line names its finding.

## What we know now

- **Model files.** Every byte of the 21 stock files (seven cars, three detail levels) belongs to a record we can name (ANA-001). For the Vitello's base file the meaning is known for 77% of the bytes, and only the structure for 18%, mostly soft bodies and collision pieces. In `_mid` and `_hi` the meaning is known for 99%.
- **Files can be rearranged.** Two copies with every record in another place look, drive, crash and unload like the original (ANA-002, E006). Three rules came out of that:
  - no record may cross the last 64 KiB boundary, because the game loads the file in two blocks (ANA-004); Vehicle Forge avoids this by padding;
  - the number of joints stands right before the joint list and must move with it (ANA-003);
  - the skeleton of the base file moves the mesh of all detail levels (SKE-007).
- **Joints.** 176 joints exist in all seven cars. 32 of them are parts of their own; 62 are used by no record in the model files, so the game probably looks them up by name (SKE-001, SKE-006).
- **Metadata.** The game program describes its own data: 16,944 structures with 93,109 fields (MET-001). The vehicle table is read completely: type, spec, recipe and preset (MET-002 to MET-004). Of 157 fields per car 59 differ between the seven cars, 98 are alike (MET-007).
- **Who names a car.** The Vitello is named in 14 files besides its own (MET-008): the item list, street and scenario groups, towing, seating choices, interactions, the display preset and one script.
- **Seats.** 327 vehicle types share 135 layouts, so a new car can borrow one (SEA-007). Lids are entry points of that layout (SEA-005).
- **Normal variation.** Lids repeat within 0.6 degrees. Damage does not: equal crashes leave 15 to 66% of the engine's health (DAM-008, E004). The place in the run seems to matter too, because traffic arrives with time. A damage experiment needs many runs or a measurement of the first contact.

## Largest gaps

1. **Handling values.** About four fifths have no name (MET-007). They can still be tested by place, one at a time, in study 5.
2. **Damage records.** We can rebuild them, but we do not know the meaning of the soft bodies and the distance grids. A new body shape depends on them (DAM-001 to DAM-007).
3. **What may be left out.** Which joints, records and files the game really needs is not tested (LOA-001, SEA-006, SKE-006). Studies 1 and 2.
4. **Detail distances.** 15, 30 and 60 m are read from the data; that the game switches files there is not tested (MES-002).
5. **Links outside the approved override.** Traffic groups lie in `data.rpf` (TRA-001). Study 16 can read them, but needs a decision before anything is changed.
6. **Not started, as planned:** sound, workshop, buying, gadgets, lamp glow.

## Targets missed

- Free disk space is about 51 GB instead of 60 GB.

## Test site

Aeroplanes taxi over the apron and rammed 8 of the first 16 parked test cars. The measuring tool now drops such samples. Before phase 2 the test place should move off their route.

## Faults found on the way, not fixed

- Checklist 24: an add-on made by Forge keeps the donor's name in its handling file. The stock car can crash the game after the add-on is unloaded (LOA-005, LOA-009).
- Checklist 25: add-ons keep the donor's hull data (MET-006).
