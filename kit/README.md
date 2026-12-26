# Test kit

Everything that builds a test car and runs it in the game, copied from a private working folder. It needs Linux, an installed PengVIn (0.3.1 was used) with its source under `~/.local/share/PengVIn/current/source`, your own copy of game build 1.0.2.1, Rust, Python 3.11 or newer, git, bubblewrap and about 25 GB of free space.

| Folder | Content |
|---|---|
| `vfs-port/stage3` | The registration mod: gives the game new models, texts and one changed metadata entry in memory. No game file is changed |
| `vfs-port/stage5-labels`, `stage5-save` | Test mods for names and saves |
| `phoenix77gt/drive`, `probe` | Test mods: spawn, enter, cameras, driving, crash, damage, parts; and a check that all stock cars are still there |
| `vfs-port/forge-linux` | Vehicle Forge on Linux: patches and the command line `compile.py` |
| `vfs-port/tools/run.py` | Runs one test in a separate profile with a scratch copy of the saves |
| `vfs-port/tools/lab` | Test cars, the run queue, picture sheets and measurements |
| `vfs-port/tools/gta5`, `blender` | How one foreign body (a GTA V mod) was fitted; an example, not needed for a test car |

The names `phoenix77gt` and `vfs-port` come from the first car and the first task. They have no meaning here.

## From nothing to a control car

Run from the folder of the research repository.

```sh
cp settings.example.toml settings.toml       # fill in the paths; forge = "kit/vfs-port/build/vehicle-forge-furai", python = "kit/vfs-port/build/forge-venv/bin/python"
kit/vfs-port/tools/lab/setup.sh              # Python, Vehicle Forge with patches, the game's reference data (about 5 GB, outside every git folder)
tools/setup.sh                               # archive reader, commit check, lists of the archives
kit/vfs-port/build/forge-venv/bin/python tools/stock.py vitello          # private copy of the stock car's data; "all" for every car of the findings
cd kit/vfs-port
tools/lab/control.sh ctl                     # startup set build/startup-ctl with one unchanged copy of the Vitello
SET=startup-ctl CMP=vitello tools/lab/go.sh first 3 front,right,rear     # one game run, 2 to 5 minutes
build/forge-venv/bin/python tools/lab/sheet.py first.png front,right,rear first
```

Two places hold the paths. The tools of the repository read `settings.toml`. The scripts of the lab take the game's folder from PengVIn's own `~/.config/PengVIn/config.toml` and the rest from `FORGE_WORK` (reference data, `~/.local/share/vehicle-forge-linux-vitello`) and `DONOR_DIR` (private stock data, `~/.cache/donors`); write the same folders into `settings.toml` as `forge_work` and `donors`, or set the variables. PengVIn must have run once, with at least one story save: every test starts from a copy of it.

## From nothing to a new body

A body of boxes shows the whole way without a modeller: `tools/testbody.py` writes it, `newcar.sh` builds and checks it, 2 to 3 minutes.

```sh
$PWD/kit/vfs-port/build/forge-venv/bin/python tools/testbody.py DIR vitello mycar1          # DIR/body.glb and DIR/car.toml (from the research folder; donors: see step 3 of the workflow)
cd kit/vfs-port
tools/lab/newcar.sh DIR mycar                        # startup set build/startup-mycar; DIR/build.log and DIR/check.txt, which must end in "0 failed"
SET=startup-mycar CMP=vitello tools/lab/go.sh box1 3 front,right,rear
```

For a car of your own follow `../WORKFLOW.md`; this page is its step 1. `../RULES.md` says what is free and what is bound.

## Rules for runs

- `run.py` starts nothing unless its dry run shows only paths inside the run folder. Never point it at real saves or the real mods folder.
- The game opens on its own Hyprland workspace without focus (`tools/background.py`); on another desktop it is an ordinary window.
- `packs.rpf` is hashed before and after every run and must be unchanged.
- One game at a time; `queue.sh` sees to that.

Licence: GPL-3.0. `drive/person.rs` follows PengVIn's mod villain-wear (GPL-3.0); `stage3` ports the registration route of VISE (MIT); the patches are for Vehicle Forge (GPL-3.0).
