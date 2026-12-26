# E067: working dials in the Furai

Question: do the donor's two dial surfaces (E066) also work in a finished car whose dashboard was built for other instruments, without a change for the worse anywhere else?

Test copy `furaidial`: the played Furai plus three objects behind the wheel (`vfs-port/tools/gta5/furai_dials.py`): both surfaces at 75 % of their size, tilted by 20 degrees, and a black case behind them. The end of the old steering column, which stood in the air since the wheel was lowered, is left out. After the build `patchset.py ... dials vitello`. The mod's own display sat on its racing wheel, which this car doesn't have.

Place: searched with rays from the first person camera (50 cm behind and 24 cm above the wheel's middle) over 1,715 combinations of place, size and tilt; 95 % of the picture lies in the wheel's opening, 9 mm in front of the dashboard.

**Limits, written before the runs** (`fd2`, `fd3`: copy and stock Vitello, views `dash`, `first`, `firstrev`)

- Passed, in both runs: at rest the display shows gear, speed and rev band as on the Vitello in the same run; at full gas the band rises on both; the case doesn't go through wheel, hands or dashboard; `checkcar.py` finds nothing the played Furai doesn't have too; no exception, archives unchanged.
- Failed: display dark, frozen or in wrong colours; or something else on the car changed.
- Doesn't count: hands or wheel hide the whole display on the Vitello as well.

**`fd2`: failed, by a fault of the tool.** The printed face is there and in its place, the needles, gear and speed are missing. Read in the files: in the most detailed file the two surfaces had each other's material, so the film lay behind the face. `dials.py` took the surface with the smaller mean distance for the front one; the two have different vertices, and on tilted dials the mean says nothing. It now compares both at the same point of the picture. `fd3` had already started with the same set and doesn't count. New set `furaidial2` (the step done again), runs `fd4`, `fd5`, same limits.

**`fd4`, `fd5`: passed.** Picture for picture as on the Vitello in the same run: gear P, then 1; speed 0; rev band 1 at rest and 8.2 at full gas; both side bars, fuel among them, at the same height. The case goes through nothing. Exit 0, no exception, archives unchanged. `checkcar.py` gives the same result as for the played Furai, and a second build from the start (`FURAI_DIALS=1`, off by default) gives the same files.

**Answer:** yes. The surfaces may be smaller and tilted (here 75 % and 20 degrees); needles and print stay together. Whether the played Furai gets them is the user's choice.
