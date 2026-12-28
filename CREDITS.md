# Credits

## Code used or ported

| Project | Licence | For |
|---|---|---|
| [Vehicle Forge](https://github.com/zexrox/vehicle-forge) | GPL-3.0 | the compiler; `kit/vfs-port/forge-linux` holds patches for it, the archive reader uses its code |
| Vehicle Forge PR #29 | GPL-3.0 | start of the Vitello donor patch |
| [VISE](https://github.com/letilav0/VISE) | MIT | the way of registering a vehicle, ported in `kit/vfs-port/stage1` to `stage3`; pull requests #536 and #537 show the function every workshop list ends in |
| [OpenRage](https://github.com/ragetools/openrage) | MIT | many record layouts, commit 5f5c0d5 |
| PengVIn | GPL-3.0 | the Linux host and its mod interface; `drive/person.rs` follows its mod villain-wear |
| [CodeWalker](https://github.com/dexyfex/CodeWalker) | MIT | reads GTA V models during an import (not included) |

## Read for facts, no code taken

| Project | What we learned |
|---|---|
| [PROJECT-OASIS](https://github.com/zzXTion/PROJECT-OASIS) | lamp stations, brake numbers, names of handling fields |
| [VIStancer](https://github.com/Bepsiii/VIStancer) | the wheel object; rim and tyre size are separate |
| [bumper-stickers](https://github.com/DarthPotato/bumper-stickers) | parts, slots, owned cars |
| [realistic-trunks](https://github.com/Tokochev23/realistic-trunks) | the trunk size field |
| [Back-Seat-Bags](https://github.com/ZBGC/Back-Seat-Bags) | where bags can go |
| [vicerpf](https://github.com/0x000NULL/vicerpf) | converting GTA V cars; size of far models |
| [Vice City Studio](https://github.com/DVS-code/Vice-City-Studio) | lamps and seats that jump back after a crash; seats lowered under a low roof; what to look for by day (shade around a car, dark patches) |
| [PandaMart](https://github.com/Leering/PandaMart), [Palmshift](https://github.com/Piixell/Palmshift) | how cars are sold, priced and delivered; the item of a stash bag |
| Kerosene (part of PengVIn's mod browser) and ViceHook's `natives.h` | which script calls make an object, hand over an item and let a person carry something |
| [VI Native Reference](https://github.com/EMUMUI/VI-Native-Reference) | names of script calls, with how sure each is |
| [Too Much Baggage](https://github.com/sjackp/Too-Much-Baggage) | check of the stash bag's item |
| [Uno-VI](https://github.com/PedroRBC/Uno-VI), [s21carloader](https://github.com/Parricidium/s21carloader) | first examples of new cars; the second one's switched-off signature check is not used here |
| [VI-Reinforced-Vehicle-Parts](https://github.com/maltyjava/VI-Reinforced-Vehicle-Parts) | that rows in the running game's lists are enough to sell own parts in the workshops, and which lists |
| [gta6-mod-shops](https://github.com/Nemilosu-Kazzak/gta6-mod-shops) (MIT) | places of the workshops |
| [redline-suite](https://github.com/ywsav/redline-suite) | engine sound records |
| [MazeSpeedworks](https://github.com/rfg533/MazeSpeedworks) (MIT) | that the lists of a car's parts begin with number and room, then the place; which slots wheel upgrades use |
| CarsVIMod by Lqpv (all rights reserved) | the idea to look at how the game's liveries lie on a body; where the game keeps its table of all parts (checked in the program ourselves) |
| [gta6-mod-research](https://github.com/DarthPotato/gta6-mod-research) (CC BY 4.0) | parts, slots, owned cars; that each part has a list of the pictures loaded with it |
| [real-garages-vi](https://github.com/korpsicle/real-garages-vi) | that changing many parts in one moment can lock paint slots or crash |
| [Astra XO Modkit](https://github.com/jazzbuzz/astraxo-modkit) (GPL-3.0) | how much light real rubber throws back; that bodywork draws no half-transparent pictures |
| GTA-VI-Car-Tool (no longer public) | glow points in front of the lens |

Each finding names its own sources. If something of yours is credited wrongly or not at all, please open an issue.

## Test model

The import was tried with [Car Concept](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/CarConcept), a Khronos glTF sample by Eric Chadwick, © 2024 Darmstadt Graphics Group GmbH, CC-BY 4.0. It is not included.

## Not included

The Mazda Furai's body comes from a GTA V mod by another author ("Mazda Furai 2.0 [DY]"). It isn't ours to share, so only our scripts and notes are here.
