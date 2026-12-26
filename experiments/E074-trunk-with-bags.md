# E074: when does a trunk offer a loadout and a place for stash bags?

26 December 2026, build 1.0.2.1, PengVIn d99fc845. The user saw these choices on a Pfister Comet S2 or a Declasse Mamba GT "while carrying stash bags". In E059 and E070 no car offered them, stock or not. The trunk size is the same on `comet7`, `mambagt`, Vitello and Furai (DOO-007).

## Read before the runs

The Gemini worker read the title's conditions for the prompts (`trunk2`); checked by us in the decompiled code where noted.

- **Stow a bag** asks whether the player carries something in the world (their own list of carried things), not whether a bag lies in the inventory.
- **Loadout** asks for mark 49 on the car (`SET_TRANSPORT_CONFIG_FLAG`, a public name). Nothing in the car's record sets it; a script does, probably for the player's own cars.
- A model could spoil both: joint `Boot_Lock` missing, door 9 missing, an unknown trunk size. The Furai has all three.

## Guesses

1. With a stash bag (item `8c703474`, given with the title's own script call) the stock cars and the Furai offer a place for it.
2. With mark 49 set by our test, all of them offer the loadout.

## Limits, written before the first run

Furai (`startup-furai-lines`), stock `comet7` and `mambagt` in the same run, player standing at the open trunk. Runs `tb0`, `tb0b` with nothing, `tb3`, `tb3b` with the duffel bag as an object the player carries (`PHOENIX_BAG=prop`: model `prop_am_con_bag_player_duffle_01a`, given with the title's own carry task; written before `tb1` ran, because the title asks for a carried thing), `tb1`, `tb1b` with the bag, `tb2`, `tb2b` with the mark.

| Result, both runs | Then |
|---|---|
| Furai and stock cars show the same prompts, and one more than without bag or mark | **passed** |
| stock cars show more, the Furai doesn't | failed: compare the records, one field at a time, at most three attempts |
| nobody shows more | the guess is wrong, not the car |
| the player doesn't carry the bag by the title's own answer | doesn't count |

## Results

All runs without exception, `packs.rpf` unchanged. Each trunk was opened by the player with the title's own prompt; pictures over 60 s.

| Run | Player | Furai | Comet S2 |
|---|---|---|---|
| `tb0` | nothing | loot of the trunk, **Clear trunk** | **Clear trunk** |
| `tb1` | the item `8c703474` in the inventory, nothing carried | the same | the same |
| `tb3` | the duffel bag on the shoulder | the same, and **Clear & stow bag** | the same, and **Clear & stow bag** |
| `tb4` | as `tb3`, mark 32 set by the test (it was set already, so this is a repeat) | as `tb3` | as `tb3` |

**Passed: with a bag on the shoulder the Furai offers the same as the stock car, in both runs.** Nothing on the car has to change. The bag must be carried; the item alone does nothing.

| Run | Set | Furai | Mamba GT, Comet S2 |
|---|---|---|---|
| `tb2` | mark 49, no bag | loot, Clear trunk | the Mamba's empty trunk offers **Loadout**; the Comet's, with loot, only Clear trunk |
| `st1` | bag; three keys tried | prompts as in `tb3` | the same |
| `st2` | bag and mark 49; key `0x28ca46bf` tapped | the player clears the trunk and puts the bag in; then **Loadout** and **Storage (1/2)** | the Comet: the same |
| `st3` | as `st2`, then the key again | stowed again; **Storage (1/2)** opens the title's stash bag menu ("Capacity", "Take stash bag") | the Comet: the same |
| `st4` | bag, the car marked as the player's own (`SET_VEHICLE_HAS_BEEN_OWNED_BY_PLAYER`), no mark 49 | stowed, Storage (1/2), **no** Loadout | the Comet: the same |

**Loadout and stowing passed in two runs (`st2`, `st3`), the same on the Furai and the Comet S2.** Taking the bag out was offered on both, not tried. A second bag in the trunk wasn't tried either: the title says 2 places.

So a trunk offers the loadout when the car has mark 49 **and** no loot lies in it. The key for all of it (X on the pad) is the input `0x28ca46bf`; tapped it stows (tested); by the ring around the prompt, held it clears (not tested).

**Correction.** The first version of this page said that nobody offers it. That was wrong: these prompts stand at the bottom right of the screen, and only the trunk itself had been looked at. E059 and E070 may have missed them for the same reason. Rule for later runs: look at the bottom right corner of the picture as well.

**Mamba GT:** with the bag on the shoulder (`tb3`, `tb4`) its rear trunk shows only "Close"; with mark 49 (`tb2`) "Loadout" too. Why it offers no place for the bag there was not looked into.

**An aircraft hit the player** at the end of `tb4` beside the Furai. The prompts were seen before that.

**What the trunk asks of a carried thing** (`+0x3706cb0`, called by `+0xd23760`): bit 0 of its byte `+0xed`; mark 32 of its carry marks (`_GET_ENTITY_CARRYING_FLAG`); and an item it stands for, or mark 29 of its other word. The duffel bag `prop_am_con_bag_player_duffle_01a` has mark 32 and stands for item `8c703474`, both from its model's record (read in the game in `tb4`).
