# E055: where does the rough shell of the first second come from?

24 December 2026, build 1.0.2.1. Row 28 (LOA-006). E007: a copy without its `_vehicleinfostr` file keeps the rough shell for good. Its picture (`lo11`) shows a car of a few dozen triangles in the Vitello's shape, with flat wheels.

- **Idea:** the shell is the far-distance model named in the type record at 576 (`5749bd29`), a 64-bit name each stock car has for itself. Changing it alone had shown nothing up to 22 m (E009), because there the full model is drawn.
- **Car:** `vitnoin`, a Vitello copy without that file, now with the Mule's name in this field (set `sl1`). Beside it `vitnohi`, a copy with everything but its `_hi` file. Runs `sl11`, `sl12`, views right and far22. Control: the same car with the Vitello's name, `lo11`, `lo12`.
- **Prediction, written before the runs:** the shell has the shape of the Mule, a box van with a cab.
- **Limits, written before the runs:** confirmed if the shell has another shape than in `lo11` and `lo12` in both runs, and it is the Mule's. Refuted if it stays a Vitello in both. Doesn't count if the car doesn't spawn.

**Result of `sl11`:** the shell is the Mule's: cab, frame and wheels of the truck without its box, in the car's paint, with the driver on the frame. `sl12` shows the same: **confirmed**.

## A far shape of the car's own

`tools/ownfar.py` adds a file `<car>_batchlod.zdr` (resource type 2) to a set and names it in the type record; stage 3 declares and registers it like the car's other files.

- **Car:** `vitnoin` with the motorcycle Sanchez's coarse shape under the name `vitnoin_batchlod` (set `of1`), which no stock archive holds. Runs `of11`, `of12`, same views, `vitnohi` beside it.
- **Prediction, written before the runs:** a motorcycle of a few triangles stands there.
- **Limits, written before the runs:** passed if the shell is the Sanchez's in both runs and `stage3.log` shows the file registered. Failed if the car keeps no shell, the Vitello's, or doesn't spawn, in both. At most three attempts.

**Seen, attempt 1 (`of11`, `of12`):** nothing is drawn at all in both runs: the driver sits in the air, with the plate and a shadow of small parts. The log shows the file registered (type 2, assigned and looked up as the same number), its name in the type record is the registered one, and its bytes are the stock ones but for the name. **Failed.**

**Open question:** does the game never ask for the file, or does it read it and draw nothing? Stage 3 now counts the reads of `*_batchlod.zdr` (`far=` in `addon_reads`).

- **Attempt 2, `of13`:** same set. **Written before the run:** as with the other files, one read of 16 bytes at registration means never asked for: the name is then most likely looked up before our files are registered. More reads mean loaded, and the fault is in the file or its handling. I expect the first.


**Seen, `of13`:** one read of 16 bytes: never asked for, as expected. `of14` and `of15` then asked the game itself (`IS_MODEL_VALID`): yes for the far shapes of Vitello and Mule, **no for ours**, though our file has its place in the store of files. So the file is known, but not as a *model*.

**Cause:** a far shape is a model, and a model needs an entry in a definition file (`.ztyp`, resource type 74). The stock ones stand in one such file in `levels.rpf`, 652 entries of 184 bytes: name, box, sphere, and how far it is seen (2000 m). Cars don't need one for themselves, their vehicle record does that. The game loads such files only on request; [VISE](https://github.com/letilav0/VISE) `9e52e7e687` (MIT) shows how to ask, and stage 3 now does the same.

- **`tools/ownfar.py` writes this file too**, from the smallest stock one (one model, 1488 bytes). Written for the stock Vitello, it equals the game's entry but for my own numbers and the rounding of the box.
- **Attempt 3, `of21`, `of22`** (set `of2`, the Sanchez's shape as before, now with its definition). **Limits, written before the runs:** passed if `IS_MODEL_VALID` says yes for our name and the Sanchez's shape stands there in both runs. Failed if nothing or the Vitello stands there in both. This is the last attempt.
**Seen, `of21`, `of22`:** nothing drawn again, `IS_MODEL_VALID` still no. But the log says why: stage 3 never sent the request, because the store had no slot for our definition at that moment ("no slot"). So the idea itself wasn't tested, and I don't count these two as an attempt. Stage 3 now tries again every half second and writes down what it finds. Run `of23`, same set, same limits.

**Seen, `of23`, `of24`:** still no request sent, so these don't count either. I first thought the game had emptied its store in between, which was wrong. **My mistake:** the store of definitions finds its files by the 32-bit hash of the name, and stage 3 looked with 0 there. Corrected; attempt 3 is now `of25` and `of26`, same set, same limits.

**Seen, `of25`, `of26`:** the definition is loaded, and `IS_MODEL_VALID` now says **yes** for our far shape, as for the stock ones. But nothing is drawn, and the file is still read for its first 16 bytes only: the game never asks for it. **Failed by the limits, and the third attempt is used up.** No exception, archives unchanged in all runs.

**Where it stands:** an own far shape can be made, registered and turned into a known model; the car doesn't pick it up. The Mule's name in the same field works, and its definition is there from the start, while ours comes at frame 1500, after the vehicle records are read. So most likely the car looks its far shape up when its record is loaded. Untested. The next thing to try would be to ask for the definition before that.

## Attempt 4: declared as the game declares its own

Allowed by the user after the third failure. The stock definitions of the cars' far shapes aren't requested by code at all: a changeset names them, `platform:/levels/americas/props/batchslod/am_veh_batchlod.ityp` with the file type `PERMANENT_ITYP_FILE` (`data/levels/americas/props.meta` in `common.rpf`, 248 files declared like that). Changesets of packs use `DLC_ITYP_REQUEST` with the flag `Persistent` instead (`ccs_core_metaped.meta`). Our set has a changeset of its own that is read right after our files are registered, so one more line there may do it, without any call.

- **Sets:** `of4` with `DLC_ITYP_REQUEST`, `of5` with `PERMANENT_ITYP_FILE`, else as `of2` (the Sanchez's shape on `vitnoin`). Runs `of41`, `of42`, `of51`, `of52`, views right and far22. Stage 3 now also counts the reads of the definition (`definition=` in `addon_reads`).
- **Prediction, written before the runs:** `of4` works, because our changeset is one of a pack; `of5` may come too late or be skipped, because that type belongs to the level's own list.
- **Limits, written before the runs:** passed for a set if the Sanchez's shape stands there in both runs and `far=` goes beyond the first 16 bytes. Failed if nothing or the Vitello stands there in both. If the definition is read earlier than in `of25` (frame 1500) and still nothing is drawn, the idea "too late" is refuted.

- **`of31`, `of32`** (set `of3`, the Furai's shape from `farshape.py`), run only after `of71` and `of72` had passed. **Limits, written before the runs:** passed if a low, closed car in the Furai's outline stands there in both runs, no holes seen from the side and from 22 m.

## A far shape from the add-on's own mesh

`tools/farshape.py` makes one: the car as a solid of 5 cm blocks, gaps closed, thinned in Blender, drawn onto the real surface; paint, dark parts and glass by what lies next to each triangle; wheels as eight-sided discs. For the Furai: 688, 388 and 238 triangles (stock: 360 to 700 in the finest), 81 KB, recognisable from every side in my own drawing of the file. Not shown by the game yet, for the reason above.

### Where the car keeps the number of its far shape (`ox1` to `ox3`)

**`of41`, `of51`:** nothing drawn, the shape's file is never asked for, with both file types. But the declaration works by itself: the definition is read in full before stage 3 sends its request. So its own request isn't needed any more, and "too late for a request in frame 1500" isn't the whole reason.

`of43` and `of52` gave the same: attempt 4 **failed** for both sets, by its limits. (`of42` crashed inside PengVIn, at the same place as `jo4` with another set; it doesn't count and was repeated as `of43`.)

The code behind `IS_MODEL_VALID` finds a model by its name and gives its number and record (0xbf810 and 0xe2a370). Stage 3 now reads, 600 frames after the start, the records of the Vitello, the Mule and all cars of the set, and looks for the number of the far shape in them. It only reads.

- **Prediction, written before the run:** the stock cars and `vitnohi` hold the number at one same place; `vitnoin` holds "no model" (0x3fffff) there.
- If so, the name was looked up before our definition was there. If `vitnoin` holds the right number, the fault lies after the lookup, in the shape's file or its definition.

**Seen, `ox1`:** my prediction was wrong. No car's record holds the number of its far shape, neither the stock cars' nor ours. `ox2`: the record holds the shape's **name** at +0x2a0, and `vitnoin`'s is right.

**Seen, `ox3`** (watching who reads that field): the game looks the name up in a table of "batches" (names at 0x7f566b8/0x7f566c0, batches at 0x8d7a9f8). For `vitnohi`, which names the Vitello's shape, it finds one and goes on. For `vitnoin` it finds none and stops, so the file is never asked for.

**Cause, from the code:** a function at 0x1aadfb0 walks once through all car records, when the game starts its parts (step 0x20), and makes one batch per name (0x1aae040, one car). It takes the shape's model by the same lookup as `IS_MODEL_VALID`. Nothing else makes batches. A shape that arrives after that step gets none, however well it is known later.

### Batch made afterwards (`of61`, `of62`)

Stage 3 calls the game's own 0x1aae040 for the car once its shape is a known model, holding the lock that the other users of the table take (0x7f56698). Set `of2`, so with stage 3's own request and without the changeset line. Only cars of the set with a far shape of their own; stock cars aren't touched.

- **Prediction, written before the runs:** the lookup says "none" before the call and gives a number after it; the shape's file is read beyond its first 16 bytes; the Sanchez's shape stands there.
- **Limits, written before the runs:** passed if that shape stands there in both runs and `far=` goes beyond 16 bytes. Failed if nothing or the Vitello stands there in both. Doesn't count if the car doesn't spawn or the game crashes outside our call; a crash in or right after our call counts as failed.

**Seen, `of61`:** nothing drawn, `far=1/16`: **failed**. And my reading above was wrong in one point: `vitnoin` **has** a batch, number 637 of 638, so the lookup finds it and the call returns without doing anything. (`of62` was already queued and is the same.)

**Corrected cause, from the code:** the walk makes a batch for every car. The batch's model pointer (+0x38) is filled in the same step by 0x66df40, which gives up when the shape isn't a known model yet, and nothing tries again. All later functions stop at an empty pointer.

### Batch filled afterwards (`of71`, `of72`)

Stage 3 now takes the car's batch and, if the pointer is empty, does what the walk does after making it: 0x66df40 (fill), the shape's draw distance copied from the car's record (+0x3c), 0x20aaf10. Same set, same lock, own cars only.

- **Prediction, written before the runs:** the pointer is empty before and filled after; the shape's file is read; the Sanchez's shape stands there.
- **Limits, written before the runs:** as for `of61`. If the pointer isn't empty before the call, the cause is refuted.

**Seen, `of71`, `of72`:** the pointer was empty before (0) and filled after; the shape's file is read in full (34,800 bytes); the Sanchez's shape stands there in both, and `vitnohi` beside it still looks as before. **Passed.** No exception, archives unchanged. `of62` was as `of61`: failed.

**Seen, `of31`, `of32`:** the Furai's own coarse shape stands there in both: low, closed, with wing and wheels, no holes from the side, from 22 m, from the front and from behind. **Passed.** The triangles are large and uneven, which shows up close but not from 80 m.

### On the real Furai (`fs1`, `fs2`)

Set `fs1`: a copy of the Furai's own set with the shape from `farshape.py`. Until now it showed the Vitello in its first second.

- **Limits, written before the runs:** passed if in both runs the first pictures after the spawn show the Furai's own coarse shape, and the car then looks as without it (front, 80 m). Failed if the Vitello, nothing, or the coarse shape beside the finished car is seen in both. Doesn't count if no picture falls into the first second.

**Seen, `fs1`** (and `fs2`, queued with it): don't count for the first second. The view `first` is the driver's eyes, not the first second. What they do show: the pointer is filled for `dyfurai` too, and the finished car looks as before from the front and from 80 m. Repeated as `fs3`, `fs4` with all raw pictures kept (one a second) and three spawns each, same limits.

**Seen, `fs3`, `fs4`:** two pictures in each run fall into the first second, 0.3 to 0.9 s after the car appears. All four show the Furai's own outline with its wing, still half transparent, and no Vitello. After that the finished car looks as before. **Passed.** In all runs from `of71` on: no exception, archives unchanged.

**Not seen:** the shape at a distance. At 80 m the game still draws the fine model; from where on it takes the coarse one wasn't measured.
