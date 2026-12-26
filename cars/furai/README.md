# Mazda Furai: a port, and what it taught

A GTA V mod of the Mazda Furai, rebuilt on the Pegassi Vitello. **The model is not here,** because it is another author's work. This page says how the port was made, so you can do the same with a model you may use.

## How it is built

| Step | Script in `kit/vfs-port/tools` | Does |
|---|---|---|
| convert | [gta5/convert.py](../../kit/vfs-port/tools/gta5/convert.py), in a cage without network | GTA V model to glTF, see [gta5/README.md](../../kit/vfs-port/tools/gta5/README.md) |
| prepare | [gta5/furai_fit.py](../../kit/vfs-port/tools/gta5/furai_fit.py) `prepare` | left-hand drive, the game's steering wheel, seats; then a Blender file for a person to edit |
| fit | `furai_fit.py fit` | native paint and trim, doors, lids, glass, storage, handling |
| nose trunk | [gta5/nose_lid.py](../../kit/vfs-port/tools/gta5/nose_lid.py) | cuts a lid out of the closed nose, with a tub below |
| wing | [gta5/struts.py](../../kit/vfs-port/tools/gta5/struts.py) | hangs the struts on the engine cover |
| lamps | [gta5/furai_lamps.py](../../kit/vfs-port/tools/gta5/furai_lamps.py) | glow points and lenses |
| crossing lines | [gta5/light_lines.py](../../kit/vfs-port/tools/gta5/light_lines.py), check: [lab/crossings.py](../../kit/vfs-port/tools/lab/crossings.py) | dark holders behind their own line, so that no line of light has a break where two cross (E073) |
| finish | [blender/finish.sh](../../kit/vfs-port/tools/blender/finish.sh) | lamp sizes, trunk floor, far shape, ray-tracing files, sounds |
| all of it | [blender/furai.sh](../../kit/vfs-port/tools/blender/furai.sh) `build` | from the saved Blender file to game files, about 3 minutes |

The numbers in these scripts fit this one car. For another car use [WORKFLOW.md](../../WORKFLOW.md).

## Ten lessons

1. **Choose the donor by function first:** where the engine and luggage are, how the doors open, how low the driver sits. Size can be scaled a little, roles can't.
2. **Use the game's own rims and steering wheel.** Rims of our own stood still now and then, with the same file.
3. **Fit the driver before the paint.** The first-person camera hangs on the steering wheel.
4. **The passenger's feet can't be moved.** The footwell must be where the donor's passenger has the feet; a finished one can be widened if its panels are divided first (E069).
5. **Everything is stored more than once.** Moving a joint without its place in the damage cage makes parts jump in a crash.
6. **What moves needs all of its pieces.** The wing's struts were part of the body and stayed behind.
7. **Lamps need three things at the right place:** a glowing surface on the lamp's joint, points in the catalogue every 10 mm on strips, and vertices that name their place along the row.
8. **Compare with the stock car in the same run.** Several "faults" were the game's own behaviour, such as a lid that pops open after a crash.
9. **Look from close by.** Twice a fault was ticked off from pictures that couldn't show it: rims judged by their joints, lamps from too far away.
10. **A person has to drive it.** Most of the faults below were found that way.

[The full list of faults, causes and cures](CHECKLIST.md)
