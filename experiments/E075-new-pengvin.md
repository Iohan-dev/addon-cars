# E075: do our mods run on PengVIn of 26 December?

PengVIn updated itself on 26 December 2026 at 13:27, from commit 66d550ab (22 Dec) to d99fc845 (26 Dec, 13:06). Its mod interface went from 1.7 to 1.10. By reading: additions at the end of the table (files shown in the title's folder, phone calls), and changed code in the reading of archives and in the file hooks, which our metadata entry in memory goes through.

- **Runs:** `pv0` stock cars only, no car of ours in the set; `pv1`, `pv2` the Furai as played with the stock Vitello beside it.
- **Limits, written before the runs:**

| Passed | Failed |
|---|---|
| the registration mod and the test mods compile and pass their own tests; both cars spawn and show in both runs; exit 0; `packs.rpf` unchanged; no exception | anything else: find the changed place; going back to the old version only with the user's word |

## Results

**Passed.** `pv2` and `pv3`: both cars spawned and showed in both runs, exit 0, `packs.rpf` unchanged, no exception. The registration mod and the test mods compiled and passed their own tests at the start of every run. The later runs of E073 (`hz0n`, `hz0d`, `nl1n`, `nl1d`) say the same.

- `pv1` doesn't count: it asked for a view with a name that doesn't exist, so it took no pictures.
- `pv0`, the run without a car of ours, was planned and not made: nothing failed that it could have explained.
- The old version is still on the disk. Nobody switched back.
