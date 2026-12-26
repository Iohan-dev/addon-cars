# Crash lattice: why moved joints jump back in a crash

Found 2026-12-22 (game 1.0.2.1) while porting the Furai. Generic: it concerns every Forge add-on that moves
seats, steering, pedals, doors or lids. Code: `compiler/damage_lattice.py`, tests `tests/test_damage_lattice.py`.
Patch: `patches/furai-on-vitello.patch` (whole Furai clone, not split yet).

## Fault

After the first hard hit each moved joint went to the **donor's** place: door, column, pedals, seats. The seat
was already forced to stock, so it went one offset further, and the driver ended up beside or above the car.

## Cause

The structure at fragment `ptr(160)` is a cage of hexahedral cells that damage bends. Tables (pointer, u16 count):

| Field | Entry | Content |
|---|---|---|
| +0x20 | 48 bytes per joint | u16: flags, parent, **body, group, cell, 3 fractions**; then place and quaternion |
| +0x30 | 22 bytes per body | nodes at u16[2] from u16[3], cells at [4] from [5], owner joint [6], parent body [7] |
| +0x40 | 3 floats | node places |
| +0x60 | 32 bytes | cell: 8 node numbers (corner i = x bit 2, y bit 1, z bit 0), 6 neighbours |
| +0x70 | 4 x u16 | each node of a sub-body, as cell and fractions in its parent body |
| +0x90, +0xa0, +0xb0, +0xc0 | | collision vertices as cell and fractions, their ranges, child to range |
| +0xd0 | 32 bytes | box of each cell |

Place = trilinear blend of the cell's corners with fractions / 65535. Forge moved the joint's place but not its
cell and fractions, which still gave the stock place. Checked: 184 of 184 Vitello and 183 of 183 Phoenix joints
with a cell come out within 0.02 mm of the stock bind. Only the base file (`<model>.zft`) has the structure.

Mesh vertices use the same record (the "opaque" 8 bytes of slot 17; `0x8000 | joint` = rigid). Forge copies the
nearest donor vertex's record. Since 22 Dec the
Furai's clone writes exact ones (`donor_deformation.ExactRecords`, patch `exact-damage-records.patch`): body miss 0.0 cm, was 26-51.
Panels moved out of their cage get the cage grown around them, or thickened if they are thin sheets (`Lattice.cover`). Shrinking the cage to the
panel instead displaced the stock collision by up to 50 cm. `native_preflight.check_damage_records` stops a build that misses.

## Fix

- `damage_lattice.settle`: new cell and fractions for moved joints; a seat's own cage goes with the seat.
- `joint_pose.settle_collision`: moved joints take their collision shape and its box in the search tree along.
- `seat_group`: the game sets the local place of `seat_base_*_mover` itself, so the offset sits on the joints
  below the movers. The dashboard's shapes stay in the shell (`hold_shapes`).

Ruled out on the way: collision child poses, skeleton signatures (sk+0x60..0x68).

## Measured in game

Largest cockpit joint shift from parked to after the hit: 0.6-0.9 m before, about 3 cm after
(`stage6-look-extra-_wl9vpdx`, `-xso4nvqx`). Later runs with all changes: `-ctpcgct_`, `-heynatog`.
Hits differ from run to run, so this is not a controlled comparison of damage.

## Other findings of the same port

- Joints above 255 (right wheels) need a section mask that names the whole skeleton, or they are not drawn.
- Vitello options are removed by `omit_visuals: group:<hash>` / `part:<hash>`; the tyre is part `8f161808`.
- Known gap: the Studio's save drops `group:`/`part:` entries.
