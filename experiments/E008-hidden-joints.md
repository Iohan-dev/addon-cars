# E008: what happens if the game can't find a joint by its name?

- **Question (study 2):** which joints does the game look up, and what does it use each for?
- **Method:** Vitello copies in which the name hash of one joint (or one small group) is replaced in all three model files. The joint, its mesh, its collision and its children stay; only the search by name fails. `tools/edits.py vitello hide JOINT`, `lab/edits.sh`.
- **Control:** `vitctrl` in E007 (same day, same views) and the other cars of the same run, which lack another joint.
- **Runs:** `sk11 sk12`, `sk21 sk22`, `sk31 sk32`. Each car is looked at, its doors opened, driven, left and entered by the player, and both lids are opened by prompt.
- **Predictions, written before the runs:**

| Hidden | Prediction |
|---|---|
| both door handles | the player can't enter, or reaches for the car's middle |
| driver's seat | spawn test can't seat the player, or the player sits at the car's origin |
| steering wheel | hands hang at the origin; first-person camera in the wrong place (SEA-002) |
| driver's door | does not open; the player gets in through a closed door |
| front left wheel | wheel missing or fixed; car lame at that corner |
| front left `wheel_turn` | wheel turns when rolling but does not steer |
| `boot` and `bonnet` | no prompt on either lid (SEA-005) |
| `chassis_dummy`, `chassis_lowlod` | no difference close by; perhaps at a distance |
| engine | no smoke or sound place, otherwise no difference |
| exhausts | no exhaust smoke, otherwise no difference |
| lamps front and rear left | that lamp throws no light; the lens stays (LAM-001) |
| `body_storage`, `cargo_volume` | trunk opens but offers nothing to store (DOO-005) |

## Failed attempt: runs `sk11 sk21 sk31`

Every car hung the game while loading (the game's own watchdog stops it after 30 s, +0x2215c35), even with only `chassis_dummy` hidden. Cause: the edit, not the missing joint.
The skeleton finds joints through a hash table: slot = name hash modulo table size, else the next free slot, filled in the order of the joints. Filling an empty table this way
gives the stock tables of Vitello, Mule and Sanchez back without a difference (`tools/edits.py`, `refill`). The edit had put the new hash into the old slot, where it is never found.
**Rule for producers:** after renaming, adding or removing a joint, fill the table again.

Repeated with a correct table as sets `sj1 sj2 sj3`, runs `sj11 sj21 sj31` and `sj12 sj22 sj32`.

## Results

| Hidden | Runs | Result | Prediction |
|---|---|---|---|
| driver's door | sj11 sj12 | never opens; the player gets out and in through the closed door | right |
| both door handles | sj11 sj12 | no difference seen: the door opens, the player gets out and in as usual | wrong |
| driver's seat | sj11 sj12 | the player is put into the passenger seat and later gets out and in on the right | partly: the game takes the next seat it finds |
| steering wheel | sj11 sj12 | hands in the same place to 1 mm, body too | wrong for the hands: they do not follow this joint's name |
| `body_storage` and `cargo_volume` | sj31 sj32 | the trunk opens and offers "close" and "clear trunk", but nothing lies in it; the other three cars of the run hold cash and a handgun with a prompt to take it | right (DOO-005) |
| engine | sj31 sj32 | no difference seen: drives, opens, holds loot | right |
| exhausts | sj31 sj32 sj33 sj34 | no difference seen by day or night | open: smoke not looked at |
| front and rear left lamp | sj31 sj32, at night sj33 sj34 | no difference by day. At night the left tail lamp stays dark, in the tail light as well as when braking, and leaves no red on the ground; the left headlamp has no glare and its lens stays dim in low beam. In high beam both headlamps shine | right |
| `boot` and `bonnet` | sj22 sj23 sj24 | neither lid moves when told to open; no prompt at either end; cash and weapon from the trunk lie on the ground in front of the car | right |
| front left wheel | sj22 sj23 sj24 | tyre and rim of the left front wheel are not drawn, its brake is. The right front wheel has its tyre, but its rim faces inwards. The car still rolls and sinks no deeper (the shape is still there) | partly: nobody expected the other side to change |
| front left `wheel_turn` | sj22 sj25 sj26 | no difference: circles of 11.3 m to both sides, like the control (E010). Whether the left wheel is also drawn turned was not looked at | wrong: the joint is not needed for steering |
| `chassis_dummy`, `chassis_lowlod` | sj22 | no difference | right |

The rim facing inwards on the right is the fault seen without a wheel table (E001). So the game works out which wheel is on which side from the left front wheel joint: it needs both that joint and the table.

## Hang in `sj21`

The first car (`vitjdum`: `chassis_dummy` and `chassis_lowlod` hidden) spawned, drove, and let the player out and in. When the player stood at the nose the game stopped at the same place as in the failed attempt (+0x2215c35, watchdog).
The other three cars of the set were never tried. The repeat `sj22` ran through, with the same car first, so the hang is not a certain effect of the missing joints. To see if it comes back: `sj23 sj24` leave out `vitjdum`, and `sj51 sj52` hide only one of the two joints per car. `sj41 sj42` do the same for the two storage joints.

`sj23` and `sj24` ran through. The hang has been seen once in seven runs of these cars; it is counted as an unexplained single event, not as an effect of a joint.

`sj51` and `sj52`, one joint hidden per car: both cars run through and look, drive and open like the others. So neither joint is needed for that.

## Which storage joint holds the items? (`sj41 sj42`)

| Hidden | `sj41` | `sj42` |
|---|---|---|
| `body_storage` | trunk empty | trunk empty |
| `cargo_volume` | cash and a handgun, prompt to take it | cash and a revolver, prompt to take it |

The four cars of `sj51 sj52` hold items too. So the items hang on `body_storage`; `cargo_volume` is not needed for them. What is in the trunk changes from car to car and run to run.

## Steering without wheel joints (`sj25 sj26`, views `circle circleright wheelfr`, 23 December)

| Hidden | Circle left, m | Circle right, m | Seen |
|---|---|---|---|
| left front `wheel_turn` | 11.3 / 11.4 | 11.3 / 11.3 | like the control (11.3) |
| left front wheel | 17.6 / 16.7 | 6.7 / 8.7 | the car leans on its nose (driver's hips 8 cm lower), leaves wide to the left and turns in sharply to the right; the right rim faces inwards again |
| `chassis_dummy`, `chassis_lowlod` | 12.4 / 12.6 | 12.3 / 12.5 | a tenth wider than the control, both times; it was the third car both times, so place in the run and joint can't be told apart |

So the entry above that the car without the wheel joint "sinks no deeper" holds only for standing on the first metres; once driven, it hangs at that corner.

## Corrected by E057, 24 December

Cars with the donor's skeleton numbers borrow the joint search of the first car of the run. Three entries above are therefore wrong: without the steering wheel joint the first-person camera drops into the seat, without `chassis_lowlod` the trunk is empty, and the second car of `sj51` and `sj52` only seemed to hold items without it. Handles, exhausts and `cargo_volume` were repeated and stand.
