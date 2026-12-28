# Vehicle Forge on Linux

> In a hurry: `tools/lab/setup.sh` (from the folder `vfs-port`) makes both patched clones, the Python environment and the reference data. What follows is the first, smaller port by hand, which only the Phoenix GT needs.

This builds native add-on packages on Linux with Vehicle Forge (`zexrox/vehicle-forge`, GPL-3.0, base `d6f74ed`). Studio (the GUI) runs through `studio.py`; there are no runners. `install` only adds a car to the workspace library; PengVIn registration (`vfs-port/stage3`) replaces the Windows game install.

## Setup (once)

```sh
mkdir -p build && cd build                # from the folder vfs-port
git clone https://github.com/zexrox/vehicle-forge && cd vehicle-forge
git checkout -b linux-port d6f74ed
git apply ../../forge-linux/patches/0001-helper-linux.patch ../../forge-linux/patches/0002-library-lock-linux.patch ../../forge-linux/patches/0004-native-parts.patch ../../forge-linux/patches/0005-imported-cockpits.patch ../../forge-linux/patches/0006-performance-handling-fields.patch ../../forge-linux/patches/0007-turn-imported-right-wheels.patch ../../forge-linux/patches/0008-port-fitting.patch
(cd compiler/texture_dictionary && cargo build --release)
cd .. && python3 -m venv forge-venv && forge-venv/bin/pip install \
  numpy==2.5.5 pillow==13.0.0 mmh3==5.3.2 zstandard==0.26.0 zopfli==0.4.3 \
  PySide6-Essentials==6.12.1 PyOpenGL==4.0.0
```

| Patch | Change |
|---|---|
| `0001-helper-linux.patch` | Runs the texture/changeset helper on Linux x86-64. It uses mmap/malloc in place of VirtualAlloc/HeapAlloc and patches the mapped `__chkstk` TEB read. |
| `0002-library-lock-linux.patch` | Uses an `fcntl` lock where `msvcrt` is unavailable. |
| `0004-native-parts.patch` | `fit.native_parts` ({material name: donor part}) puts those materials on the donor's native vehicle shader with its own diffuse map, and writes the part index into their vertices, so the donor's part table and the vehicle's colours shade them. Takes precedence over the graphite paint profile. |
| `0005-imported-cockpits.patch` | Seat and steering anchors may move up to 1.0 m from the donor joints (upstream 0.35), for imported cockpits such as a right-hand-drive, mid-engine car. A lamp that only touches the midline keeps its side instead of becoming an unbound centre lamp. |
| `0006-performance-handling-fields.patch` | Five more private-profile handling fields, located by `vehicle-research/tools/handling_map.py`: engine torque multiplier, gearbox max speed, max downforce scale, and road traction peak and sliding. Grip edits copy the donor's two tyre records into new storage, so the stock profile keeps its own. Bounds stay inside the stock road-car range; in-game effects are not calibrated. |
| `0007-turn-imported-right-wheels.patch` | A project with imported wheels may set `config.orient_right_wheels` to get the half turn that stock right wheel joints carry (upstream: native wheels only). |
| `pr29-vitello-donor.patch` | Separate: applies to PR #29 (`6834b780`), not to the clone above. Vitello donor and the wheel table; see `notes/vitello-donor.md`. |
| `own-handling-name.patch` | For every clone, last. The handling file of an add-on gets its own 64-bit name; with the donor's name the game crashes once the add-on is unloaded. Packages built before it: `own_handling.py`. |
| `furai-on-vitello.patch`, then `exact-damage-records.patch` | Separate: together they turn PR #29 at `6834b780` into the Furai's clone `build/vehicle-forge-furai` (all of the above included). The second one alone is the damage fix: every vertex gets its own place in the damage cage; see `notes/damage-lattice.md`. |
| `0008-port-fitting.patch` | For cars whose cockpit differs from the Phoenix: `config.door_hinges` (pivot, axis and fixed islands per door; `trunk` and `hood` too, from either end, with an `angle` up to the native 72 and 60 degrees), `fit.hide_native_wheels` (shrinks the wheel joints, where the game always puts the donor's wheels; bind imported wheels to the hubs), `config.storage_target` (where trunk loot lies), `config.pedal_targets`, `config.interior_follows_driver` (the whole donor interior moves with the driver seat, which places the feet), `omit_visuals: interior_props` and `boot_options`, and the experimental `fit.native_lamps` modes and material `extras.nativeConstants`. Door hinges and the first lamp modes are by Codex. All opt-in. |
| `any-donor.patch` | Separate: applies on top of `build/vehicle-forge-furai` (all three Furai patches) and gives `build/vehicle-forge-any`. Donor facts come from the JSON file named in `VF_DONORS` (written by `vehicle-research/tools/donorfacts.py`), so any stock vehicle can be copied under a new name: other wheel counts, corona maps with four groups, handling files with several entries, driving profiles with parts of any kind (their size follows from the catalog, `part_sizes`) and any number of axles. Used by `tools/lab/types.sh`. |
| `own-glass.patch` | Both clones. `config.own_windows` names window joints whose pane is a new mesh; the compiler then writes the pane's crack record and skin number, so it can break (GLA-002). |
| `small-windows.patch` | Both clones. The last check knew four panes of the Vitello and refused its two quarter windows; a pane beside the listed ones is now accepted if it hangs on a window joint of its own (E072). |
| `compact-when-omitting.patch` | Both clones. Packs the startup table again when parts left out (`omit_visuals`) make it overflow. |
| `joint-width.patch` | Both clones. One byte per joint number unless one is above 255, and the flag that announces two; without it parts follow wrong joints: doors like a comb, torn lenses and panes (MES-003). |
| `any-body.patch` | `vehicle-forge-any` only, after `any-donor.patch`. Lets a new body be fitted on any four-wheeled donor, not only an unchanged copy (E030). |
| `lamp-points.patch` | Both clones. `VF_LAMP_POINTS=NAME:ROWS` lengthens the glow point list of the car NAME, for donors with one point per lamp (LAM-007). |
| `hinge-in-cage.patch` | Both clones, after `any-body.patch`. A lid whose hinge lies beside it (the Furai's engine cover, 25 cm ahead) pulls its damage cage out to that hinge; before, the lid jumped there in the first hard crash. |
| `livery-seams.patch` | Both clones. Thinning the farther levels keeps the corners of two views of the livery picture apart, at one place, so no triangle is smeared over the whole picture. The views come from `vehicle-research/tools/liverymap.py` (E087); models without them compile as before. |
| `livery-panels.patch` | Both clones, after `livery-seams.patch`. Vehicle Forge writes the panel number 63 ("none") on every painted corner, and the game lays no livery on those. Corners with a place on the livery's picture get the number of a stock panel: 25 left side, 53 top, 33 right side, 75 rear, 13 nose (E087). Models without such places compile as before. |
| `window-mover.patch` | Both clones. A moved door keeps the donor's local numbers for its `window_*_mover` joint, because the game places that joint itself; the window joint takes the rest. Without it the door glass stands beside the door by the distance of the two hinges (E058). |
| `far-model.patch` | Both clones, after the others. Lighter far file: door hardware and steering wheel are simplified too, seams keep 6 cm instead of 2, and `config.far_coarse` (`{node name: metres per vertex}`) thins parts one hardly sees. Furai: 37,035 to 14,967 vertices. |
| `far-lenses.patch` | Both clones, after `far-model.patch`. Lamp lenses are thinned in the far file too, to one vertex per 2 cm; before, a finely made car's lenses alone could be 28,000 vertices there. |
| `small-pieces.patch` | Both clones. The compiler stopped with "missing paint geometry" when a small piece with one of the donor's own surfaces (a black dial screen of 82 triangles) had no triangle left in the far file. Now only the paint must be in every level. |

Patch 0003 was dropped with the move from `2d09ff3`: upstream now keeps the source lamp strength itself. If a build stops with "Original game files changed" although they did not, the disk got another device number after a reboot: run `prepare` again. `FORGE_CLONE=<dir>` points `compile.py` at another clone.

## Studio

```sh
vfs-port/build/forge-venv/bin/python vfs-port/forge-linux/studio.py
```

It uses the same workspace as `compile.py` (`~/.local/share/vehicle-forge-linux`), so references, builds and the library are shared. Use Studio to import (GLB or GTA V), edit, preview and compile. Then install and test from the command line (below, then `tools/run.py`). Studio's runner setup, launch and startup staging are Windows-only; leave them alone. On Wayland, if the 3D view stays blank, start it with `QT_QPA_PLATFORM=xcb`. The GTA V importer needs the reader built first (`vfs-port/tools/gta5/README.md`); Studio runs it without the sandbox, so import only mods you trust or use `tools/gta5/convert.py`.

## Use

```sh
export QT_QPA_PLATFORM=offscreen
PY=build/forge-venv/bin/python
$PY forge-linux/compile.py prepare --game /path/to/the/game/folder   # once per game build
$PY forge-linux/compile.py build DIR/NAME.vehicle          # the Phoenix GT's: art/factory.vehicle in its own folder
$PY forge-linux/compile.py install <native dir printed by build>
$PY forge-linux/compile.py startup build/startup-phoenix77gt
```

- `prepare` reads the game folder without writing to it. It decrypts the stock changeset in memory through the helper, then stores the verified references in `~/.local/share/vehicle-forge-linux`. Vehicle Forge refuses reference data inside a git tree.
- `build` prints the output folder `.../VehicleForge/Builds/<model>-*/native/`. It holds `<model>{,_hi,_mid}.zft`, `<model>_vehicleinfostr.zmt`, `<model>_handlinginfo.zmt`, `startup.body` and `package.json`.
- `install` publishes a built native folder into the workspace library.
- `startup` compiles all installed cars into a new folder (it refuses an existing one): fragments under `sdk_addons/`, `vehiclehandling.zmt`, the changeset, `startup.deflate`, `resources.tsv`, `vehicles.lang` and `index.json`. `vfs-port/tools/run.py stage3` reads it from `build/startup-phoenix77gt`.

Upstream tests run with `PYTHONPATH=compiler:research:studio:.:tests`, after `tests/generate.py`. 61 of 66 files pass. The rest are Windows-only runner and launcher tests.

## Side-by-side variants

`tools/lab.py` builds up to four variants of one car in a throwaway copy of the workspace; `PHOENIX_STARTUP=<out> tools/run.py stage6-look-extra --no-stock --views eye,seat --run` photographs them in one game session.
