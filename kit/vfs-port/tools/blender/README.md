# Editing the Furai in Blender

`vfs-port/furai/furai.blend` is the car as it goes into the game. Private: it holds the third-party mod and
stock game parts, so do not share it (git ignores the folder).

```sh
# 1. open vfs-port/furai/furai.blend, edit, Ctrl+S
vfs-port/tools/blender/furai.sh build   # 2. about 40 s; uses the saved file, close the game first
vfs-port/tools/blender/furai.sh play    # 3. start the game with it
```

`furai.sh new` makes a fresh `furai.blend` from the converted car. It refuses to overwrite one: move yours away first.

## What is what

Everything in the collection **Furai (goes into the game)** is exported, new objects too (they become fixed
body parts). **Guides (not exported)** shows the game's tyres: keep the arches clear of the wire cylinders.
1 unit is 0.976 m in game. The car's front points to +Y.

| Object | In game |
|---|---|
| `bodyshell`, `wing` | outer body |
| `chassis` | cockpit and tub (the whole interior is this one mesh) |
| `door_dside_f`, `door_pside_f` + `window_lf`, `window_rf` | left and right door, swing up |
| `misc_f` | engine cover (the hood) |
| `misc_a` to `misc_d`, `engineblock`, `suspension_*` | engine bay and suspension |
| `taillight_*`, `headlight_*` | lamps |
| `steeringwheel` | the game's steering wheel; **move the object** to move wheel and hands |
| `seat_dside_f`, `seat_pside_f` | where driver and passenger sit; move to move the person, not the seat mesh |
| `pedal_brake`, `pedal_gas` | where the feet go |

## Rules

- Keep object names, and the names of materials you did not make. The build finds doors, lamps and native paint by name.
- Move seats, pedals and the steering wheel in Object Mode. Edit shapes in Edit Mode.
- Hidden empties are leftovers of the GTA V skeleton; leave them. Do not move the `wheel_*` ones: they set the car's scale.
- Tail lamp pieces centred above -0.10 (Z) are brake lamps, those below are tail lamps.
- Modifiers are applied on export. Give new meshes a UV map if they use a texture.
- A plain material (no image) whose name starts with `vehicle_paint` takes the car's paint colour; one named
  `... black` takes the game's black trim. Adding an image to a material makes it use that image.

Rims, tyres and brakes are the game's own (Vitello) and are not in the file. Door hinges, the engine cover's
opening angle, handling and glow are numbers in `vfs-port/tools/gta5/furai_fit.py`.

`send.py FILE.py` runs a script in the open Blender through its MCP add-on (port 9876).
