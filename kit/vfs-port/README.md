# VISE registration port for PengVIn

This ports the vehicle add-on registration from upstream VISE's `vise-vfs` (Windows, MIT, `letilav0/VISE` at `9e52e7e687`) to a PengVIn native mod on Linux. It keeps archive signature verification on: resources are added as loose files and no archive file is changed. The one exception, approved by the user, is the vehicle metadata entry of `packs.rpf`, which stage 3 replaces only in memory.

Status and design are in [../CONTEXT.md](../../HISTORY.md).

| Stage | What it does | Status |
|---|---|---|
| [stage1](../../kit/vfs-port/stage1/lib.rs) | Read-only checks of the 27 prologues and vtable slots VISE relies on. A pass-through hook counts `RegisterStreamingFile` calls, and a snapshot covers mounts and streaming modules. | Passed in game on 21 Dec 2026 |
| [stage2](../../kit/vfs-port/stage2/lib.rs) | Records when the vehicle changeset is resolved, relative to `RegisterStreamingFile` calls and ticks, and checks VISE's `common:/` slot rule. Changes nothing. | Passed in game on 21 Dec 2026: resolved at boot after 15,722 registrations, before tick 1 |
| [stage2b](../../kit/vfs-port/stage2b/lib.rs) | Read-only probe of how the vehicle metadata body in `packs.rpf` is read: a file watcher that never changes reads, plus registration and GetDevice hooks. | Done 21 Dec 2026: it is a DirectStorage read at a fixed offset, with no device path, so a VFS override is not possible |
| [stage3](../../kit/vfs-port/stage3/lib.rs) | Publishes a `common:/` relative device, registers one compiled add-on set, and serves its vehicle metadata body through PengVIn's in-memory read override (stock-hash guarded, nothing written to disk) | Passed in game on 21 Dec 2026: `phoenix77gt` is a valid vehicle, 329 stock statuses unchanged, `packs.rpf` byte-identical |
| stage4 (`run.py stage4`) | Stage 3 plus `phoenix77gt/drive` in auto mode: spawns the GT and then a stock Phoenix, seats the player, drives each for 20 s, and confirms driver + model + speed | Passed in game on 21 Dec 2026: gt=pass, stock=pass, `packs.rpf` byte-identical, the GT is visible in screenshots |
| [stage5-labels](../../kit/vfs-port/stage5-labels/lib.rs) | Read-only probe of the display-name and make label hashes and their text for the GT and two stock cars | Done 21 Dec 2026: the GT had no name text. Now served by [stage3/labels.rs](../../kit/vfs-port/stage3/labels.rs); the in-game popup shows "IMPONTE / PHOENIX GT (1977)" (`run.py stage5-name`) |
| [stage5-save](../../kit/vfs-port/stage5-save/lib.rs) (`run.py save-make`, `save-load`) | Makes a story save while in the GT, then loads it with the add-on off and back on | Passed 21 Dec 2026: the save loads and plays in both cases |

```sh
python3 -B tools/build.py stage1        # build and run unit tests
python3 -B tools/run.py stage1          # isolated dry run only
python3 -B tools/run.py stage1 --run    # isolated, muted game run; prints the reports
```

`reference/` holds pinned, read-only clones of VISE and Vehicle Forge. It is git-ignored and is never built or run.
