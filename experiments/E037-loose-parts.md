# E037: what makes a part come off, and what do the damage records do?

24 December 2026, build 1.0.2.1. Follows E021 (pictures and health only), DAM-004, DAM-007, DAM-009.

- **Q1** What decides that a part comes off: something in the car's file, or the game's code?
- **Q2** When is the second body of a part used?
- **Q3** Does the record "damage of a car" or the tearing data change how much a car bends?

## Read before the runs

- The base file has a table of parts (0x70 bytes each: name, joint, parent, first child, number of collision children). On all seven cars its flags are 0 and every other field is the same for all parts of a car. **There is no strength of a part in it.** So the file's part table can't say when something comes off.
- Code: the script call that counts lost parts subtracts the parts still held (+0x5376d30) from all parts of the type (type +0x34). The call that breaks a door off ends in +0xf458b0 (object, part ...) or +0x149a140 (object, part, all below it). 16 places call the first, 12 the second.
- Lasting dents: +0x10720b0 adds to 28 numbers for each block of the body after a physics step (rows of 0x80 bytes: flags at 0, 1 / strength at +4, bends from +0x10; one more number at +0x0c is limited the same way). Rows with flag 1 are skipped, rows with flag 4 fade back. The place and most of the layout are from Reinforced Vehicle Parts (maltyjava), checked in our own listing.

## Test

The test mod only looks (`PHOENIX_DENTS=1`): `dents.rs` logs the largest bend, softness and flags of each block, `breaks.rs` logs each call of the two break functions with the part and the places in the code it came from. Three equal crashes at 25 m/s into the same wall, repaired in between (views `wear1` to `wear3`, as in E004), three rounds in a run, so nine crashes of each car in a run. Cars: stock `vitello`, `vitrdmg` (without "damage of a car"), `vitrtea` (without tearing data), sets of E021. In the second run the order is turned round, since the place in the run matters (E004).

**Predictions, written before the runs**

1. Every part that comes off passes one of the two functions, and most come from one or two places in the code, the same for all three cars.
2. A body has one row for each of the 38 bodies of the file. The 15 second versions carry flag 1 while the part is mounted, and this turns round when it comes loose.
3. Neither `vitrdmg` nor `vitrtea` bends more or less than the stock car.

**Limits, fixed before the runs** (runs `pb11`, `pb12`)

- Q1 answered: in both runs at least 90 % of the lost parts are seen in the log, with the place in the code. Failed: parts are missing from the car while the log has no call for them.
- Q2 answered: flags change on the rows of the parts that come loose, in both runs. Not answered: no flag ever changes; then only the count of rows is recorded.
- Q3: the measure is the sum of the largest bends of all blocks after a crash. A copy differs if its median lies outside the middle half of the stock car's crashes, on the same side in both runs. Otherwise no difference is seen, which doesn't prove there is none.
- Doesn't count: fewer than six crashes of a car at 20 m/s or more, an exception, or `packs.rpf` changed.
- At most three attempts.

## Results

**First run `pb11`** (27 crashes, no exception, `packs.rpf` unchanged). The evaluation had to be redone: the first version put breaks and bends into the wrong crash, since the log has them before the lines with the car's name.

- **All breaks seen go through +0xf457a8.** Three ways lead there: headlight cases from the collision queue (at least one in each of the 27 crashes), bumpers, mirrors and wings from the damage cage (+0x3d51e10), one bonnet from a script call (+0x5c1aed0). The second watched function, +0x149a140, was not hooked in this run: the start given for it ended in the middle of an instruction. Whether 90 % of the lost parts were seen can't be said, because the count of lost parts was not logged either. Both are mended for the next run.
- **Prediction 2 is wrong.** The 30 rows are the 30 cells of the body `chassis`, not the 38 bodies. So their flags say nothing about second versions.
- **The first reading was too narrow.** The part table holds no strength, but the damage cage does: see E038.
- Bends, median of nine: stock 3.49, without "damage of a car" 4.08, without tearing data 3.68. All inside the stock car's middle half (3.01 to 6.55).
- Not predicted: **without tearing data the soft parts come off more often**, 15 in nine crashes against 5 (stock) and 1 (`vitrdmg`).

**Second run `pb12`** (its first start was stopped by a time limit of the queue, not by the game; repeated under the same name). 27 crashes, no exception, `packs.rpf` unchanged, both break functions hooked, lost parts counted.

- **Q1:** 62 of the 64 counted losses are in the log (97 %), all through +0xf457a8, none through +0x149a140. By the letter the limit asks for this in both runs, and `pb11` had no count. The four runs of E038 (`mt11`, `mt12`, `mt21`, `mt22`), with the same watcher and copies of the same car, make up for it: 38 of 41, 46 of 50, 62 of 64, 61 of 62. The rest was not traced.
- New: a front wheel came off twice, once on each copy, also by the collision queue.
- **Q3, by the limits: no difference seen in how much a car bends.** Medians: stock 4.37, `vitrdmg` 4.61, `vitrtea` 3.94, both inside the stock car's middle half (3.75 to 4.64).
- Soft parts off, nine crashes each: `vitrtea` 12, stock 7, `vitrdmg` 2. The same order as in `pb11` (15, 5, 1), though the gap to the stock car is smaller. This was not predicted, so it is a lead and not a result.
- **Q2** stays without an answer: the flags belong to the cells of the body, not to the second versions of parts.
