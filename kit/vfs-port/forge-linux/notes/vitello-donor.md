# Notes: Pegassi Vitello as a Vehicle Forge donor

Working notes for a possible pull request. Nothing has been posted.

- Base: PR #29 head `6834b780acd10677196a4df0dec83aa091f051ac` of 22 Dec (mixed donors; before: `6d59aa6`). A PR would stack on it.
- Clone: `build/vehicle-forge-pr29`, branch `vitello-donor`, uncommitted.
- Workspace: `~/.local/share/vehicle-forge-linux-vitello`, separate from the Furai's.
- Tools: `vehicle-research/tools/`. Game build 1.0.2.1.

## Why this car

Rear engine under a cover that is hinged at the cabin and opens at the tail, boot in the nose, doors that swing up, lowest body of the seven
cars compared. Comparison table: `FURAI-CHECKLIST.md`.

## Donor facts

| Item | Value | Found with |
|---|---|---|
| Fragments | `vitello.zft`, `_hi`, `_mid` in `levels.rpf` | `fetch.py`, hashes pinned in `donor_profiles.py` |
| Vehicle info | `packs.rpf` 200335376 and 200337904, sha256 `a9d525bb…` | `find.py`, `info.py` |
| Handling info | `packs.rpf` 200212496, 2417 stored bytes, sha256 `a61e845d…` | `find.py`, `info.py` |
| Component catalog | position 74161754112, 2 streams, digest `5c380657…` | `catalog.py` |
| Catalog size | 13 pools, link counts 49/672/22 | `links.py` |
| Skeleton | 329 joints, 48 collision parts, no `door_droop_*` | `layout.py` |
| Family | 11 children, 20 appearances, layout `d9d664fe`, class 7, plate type 0 | `facts.py` |
| Handling defaults | mass 1575, steering lock .67, brake force .495, engine inertia .12 | `links.py` |

The reader was checked first: it reproduces the PR's pinned Phoenix and Italia RSX hashes.

## Code changes

- `donor_profiles.py`: pins, and `FIXED_BODY` in place of a repeated `("schafter3","italirsx")`.
- `component_catalog.py`: "short catalog" (13 pools: RSX, Vitello) is now separate from "short vehicle
  info" (two pools fewer: RSX only). The PR treated them as one property.
- `startup_component.py`: the final schema row is dropped when its type is `0xccc5bbe5`, not when the
  catalog has 27 pools. The Vitello failed on the pool count ("unexpected component type").
- `startup_family.py`: year and make, 40-byte dependency allocation, compaction.
- `handling_info.py`, `handling_catalog.py`, `reference_data.py`, `streams.json`: Vitello rows.
- `studio/`: Vitello in the donor lists.

## Test copy

`copycar.py vitello vitcopy OUT` packages the stock car under another name. `stagecopy.py` builds a
startup set from it. It skips `check_package` for this copy only, after proving that the fragments equal
the stock ones apart from the name: that check describes cars Forge compiled, and a stock fragment
fails it. Forge's code is unchanged.

`PHOENIX_COMPARE=vitello run.py stage6-look-extra …` puts the untouched stock car next to the copy.

## Wheel table: a fault that affects every add-on

**Symptom.** On the first copy, brake discs and calipers were far too large and stuck through the body, and
the right rims faced inwards. The stock car next to it was fine, with the same model files.

**Cause.** The component catalog holds two records per car: the body (`0x35113883`) and a header
(`0x06b510a2`). `component_catalog` links both, but `startup_component.prepare` carried only the body into
the startup data. The header is the wheel table. Per corner it has a joint key and six numbers, for the
Vitello `.255 .331 .255 .231 .027 .160` in front and `.335 .360 .335 .252 .027 .162` at the rear. The second
is the tyre radius (it matches the measured model). The others look like widths, rim radius and brake sizes;
that naming is a guess. Without the record the game draws brakes at full size and never turns the right rims.

**Fix.** `fit.wheel_table` (manifest `wheelTable`) carries the header, its two arrays and three schema types.
Field lists that no longer fit in the old schema's space go next to the relocated schema.

**Compatibility.** Opt-in. Packages without the flag build byte for byte as before. It replaces the
workarounds `brake_scale` and `orient_right_wheels`; combining them is refused, since both would apply.
It also builds for the Phoenix donor, but only the Vitello was tried in game.

This could be its own pull request, before the Vitello: it helps all donors.

**Own rims on this donor:** meshes bound to `wheel_*` are drawn, but the user saw the right ones stand still and
the left ones stutter while the joints turned evenly in the log. Cause unknown. The donor's own rim component
turns correctly, so use `wheel_source: native` without `orient_right_wheels` (the wheel table replaces it).

## Appearance and name

Forge installs the donor look with the fewest parts. On the Vitello that is a named special, so the popup
said "Lipgloss Vitello". Exactly one of its 20 looks has the flag at byte 128 unset (`539d2986`); the
builder now takes that one, and the popup shows the add-on's name.

## Results, 2026-12-22

All runs: airport, scratch saves, `packs.rpf` hash unchanged.

| Run | Shows |
|---|---|
| `stage6-look-extra-2jcoa5po` | first copy next to the stock car: wheel fault only on the copy |
| `stage6-look-extra-u9a8p8_n` | without table, with table, stock: the table fixes brakes and right rims |
| `stage6-look-extra-t7r0j1ry` | final copy: right name, wheels, engine cover at the rear, boot at the nose, doors up |

- The driver sits where the stock car's driver does, to the millimetre. The car drives off (4.9 m/s).
- Forge tests: 46 files pass, 8 fail. The PR head plus our Linux patches fails the same 8 files (Windows
  APIs, `cmd.exe`, missing fixtures, `test_progress`). New: `tests/test_vitello_donor.py`, 6 tests; one needs
  a prepared local title and skips without it.
- Patch: `patches/pr29-vitello-donor.patch`, rebuilt for `6834b780` (two small conflicts, both sides had added an argument). On a clean copy
  of that head with Linux patches 0001 and 0002: 50 files pass, the same 8 fail.

## Open

1. Done since: a new body (the Furai) compiles and drives on this donor, see `damage-lattice.md`. Those changes are not in this patch.
2. Wheel spin at driving speed, steering, crashes, the game's own first person, entry from outside and the
   hood and boot prompts were not tested on the copy.
3. Presets still list the stock car's presets in two places (record field 32 and pool 71). No effect seen.
4. The Studio has no switch for `wheel_table`, and its checks do not know it yet.

## Not for a pull request

Linux patches 0001 and 0002, anything under `~/.cache/donors`, the packaged copies, game pictures.
