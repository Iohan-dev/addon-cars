# E006: may a record lie across the last 64 KiB boundary of a model file?

- **Found by:** E002. Shuffled cars lost their front wings and a wheel, and one crashed while loading. The crash read a pointer in a record that began 32 bytes before a 64 KiB boundary; what followed in memory was not the rest of the record.
- **Seen in the files:** in all 21 stock files no record crosses the last multiple of 64 KiB below the size of the section, while every other multiple is crossed by some record. The root's page map gives one block for a section that is a full multiple of 64 KiB, otherwise two.
- **Claim:** the game loads the full 64 KiB units as one block and the rest as another, at unrelated addresses. A record across that seam is torn.
- **Predictions (written before the runs):**
  1. Shuffled cars that keep the seam free (`--shuffle=1`, `--shuffle=2`) look, open, drive and unload like the control.
  2. A copy in stock order with only the joints' local matrices laid across the seam breaks: about half of its joints are in the wrong place, or the game crashes.
- **Control:** the unmodified copy in every run.

## Results

| Run | Car | Result |
|---|---|---|
| `free1` | both shuffled cars, seam free | like the control: complete, trunk 50.1 and 50.0, cover 30.0 and 30.0 degrees, no crash on unloading |
| `free2` | the same | the same: trunk 50.1 and 49.6, cover 30.0 and 29.9 degrees |
| `freew1`, `freew2` | the same, twelve crashes | drive and crash like a Vitello; no health lost by driving alone; engine health after a crash 0 to 0.48, the stock car had 0 to 0.71 (E004, also on the place in the run) |
| `seam1`, `seam2` | local matrices across the seam | **no visible effect: prediction 2 was wrong** |

- **Second prediction, written before its runs.** In the broken cars of E002 exactly one record lay across the seam: the skeleton's inverse bind matrices, with joints 0 to 167 before it. The missing parts hang on joints 189 to 195 (front left wheel), 304 to 307 and 315 to 316, all behind it. A copy in stock order with only this record across the seam (`--shuffle=across/b/^skeleton:.inverse`) will therefore lose its front wings and tail lamp strips, or show them torn, while bonnet, doors and bumpers (joints 9 to 63) stay.

| Run | Car | Result |
|---|---|---|
| `inv1`, `inv2` | inverse bind matrices across the seam | **as predicted:** both front wings and the tail lamp strips missing, other parts torn into spikes, in `inv2` the front left wheel gone; bonnet, boot, doors and bumpers whole |

- **Conclusion:** the claim holds. What is seen depends on what lies in memory behind the first block, so the same fault looks different from run to run. The game does not report it.
- **Limit:** in `inv1` and `inv2` only one kind of record was torn. That the crash in `kinds1` has the same cause rests on the address (a record 32 bytes before a 64 KiB boundary), not on its own experiment.
