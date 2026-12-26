# Credits

## Code used or ported

| Project | Licence | For |
|---|---|---|
| [Vehicle Forge](https://github.com/zexrox/vehicle-forge) | GPL-3.0 | the compiler; `kit/vfs-port/forge-linux` holds patches for it, the archive reader uses its code |
| Vehicle Forge PR #29 | GPL-3.0 | start of the Vitello donor patch |
| [VISE](https://github.com/letilav0/VISE) | MIT | the way of registering a vehicle, ported in `kit/vfs-port/stage1` to `stage3` |
| [OpenRage](https://github.com/ragetools/openrage) | MIT | many record layouts, commit 5f5c0d5 |
| PengVIn | GPL-3.0 | the Linux host and its mod interface; `drive/person.rs` follows its mod villain-wear |
| [CodeWalker](https://github.com/dexyfex/CodeWalker) | MIT | reads GTA V models during an import (not included) |

## Read for facts, no code taken

| Project | What we learned |
|---|---|
| [PROJECT-OASIS](https://github.com/zzXTion/PROJECT-OASIS) | lamp stations, brake numbers, names of handling fields |
| [VIStancer](https://github.com/Bepsiii/VIStancer) | the wheel object; rim and tyre size are separate |
| [bumper-stickers](https://github.com/DarthPotato/bumper-stickers) and gta6-mod-research | parts, slots, owned cars |
| [realistic-trunks](https://github.com/Tokochev23/realistic-trunks) | the trunk size field |
| [Back-Seat-Bags](https://github.com/ZBGC/Back-Seat-Bags) | where bags can go |
| [vicerpf](https://github.com/0x000NULL/vicerpf) | converting GTA V cars; size of far models |
| [Vice City Studio](https://github.com/DVS-code/Vice-City-Studio) | lamps and seats that jump back after a crash; seats lowered under a low roof |
| [PandaMart](https://github.com/Leering/PandaMart), [Palmshift](https://github.com/Piixell/Palmshift) | how cars are sold, priced and delivered |
| [Uno-VI](https://github.com/PedroRBC/Uno-VI), [s21carloader](https://github.com/Parricidium/s21carloader) | first examples of new cars; the second one's switched-off signature check is not used here |
| [redline-suite](https://github.com/ywsav/redline-suite) | engine sound records |
| GTA-VI-Car-Tool (no longer public) | glow points in front of the lens |

Each finding names its own sources. If something of yours is credited wrongly or not at all, please open an issue.

## Test model

The import was tried with [Car Concept](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/CarConcept), a Khronos glTF sample by Eric Chadwick, © 2024 Darmstadt Graphics Group GmbH, CC-BY 4.0. It is not included.

## Not included

The Mazda Furai's body comes from a GTA V mod by another author ("Mazda Furai 2.0 [DY]"). It isn't ours to share, so only our scripts and notes are here.
