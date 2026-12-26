# GTA V mod import (Vehicle Forge's experimental importer, headless)

The mods are third-party: keep the GLB, the project and the packages private (`vfs-port/build/`, which git ignores).

**For a new car use `mod.sh` (steps 1 to 3 in one) and then `IMPORT.md` in the research folder.** The steps below are how the Furai was made, by hand.

1. Reader: clone CodeWalker into its own temp folder at the pinned commit 485d56bec00262ed7fa472261cce7bbc6202b96e, then
   `dotnet build tools/gta5/Read.csproj -c Release -p:CodeWalkerRoot=<clone>` in the Forge clone (SDK 10 builds net8.0).
2. Unpack the mod ZIP into a new empty temp folder. Never run anything from it.
3. Convert from the Forge clone, with `dotnet-sandbox` first in PATH (no network, home hidden, the .NET 10 runtime via roll-forward), renamed to `dotnet` inside a folder of its own:
   `PATH=<shim dir>:$PATH LOCALAPPDATA=$(mktemp -d) ../forge-venv/bin/python -I -B ../../tools/gta5/convert.py <dlc.rpf> dlc.rpf/x64/vehicles.rpf/<model>.yft <out dir>`
4. `textures.py in.glb out.glb` resamples portrait and non-power-of-two images (the native encoder refuses them; UVs unchanged).
5. Per-car fit, for the Furai `furai_fit.py prepare <out dir>`, then, after the work in Blender, `furai_fit.py fit <out dir>`, both from the Forge clone (reads `dyfurai.import.vehicle`, writes `dyfurai.vehicle`): native paint and black trim, seat anchors and steering, wheels on the hubs, doors and engine cover, lamps, the lid cut into the nose (`nose_lid.py`), trunk storage and handling (needs Forge patches 0004–0008). Other mods need their own fit.
6. `forge-linux/compile.py build <out>/<model>.vehicle`, `install`, `startup`, then `phoenix77gt/tools/raytrace.py`.
7. `run.py stage6-look-extra` / `stage6-night-extra` (automated; one picture per review camera in `<run>/views/`) or `run.py play --run`: one extra add-on in the startup set gets a "Check and spawn imported car" button (`PHOENIX_DRIVE_EXTRA`).
