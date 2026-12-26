---
name: import-car
description: Bring an existing car model (GTA V mod, .glb, .gltf, .blend, .fbx, .obj) into GTA VI as an add-on car on Linux with PengVIn, or make a new add-on car from scratch. Use when someone asks to import, convert, port or add a vehicle.
---

# Import a car

1. Find the root of this repository: the folder with `IMPORT.md`, `WORKFLOW.md` and `RULES.md`, two levels above this file.
2. The person has a model: read `IMPORT.md` completely and follow it. There is no model yet: `WORKFLOW.md`.
3. Never set up (`kit/vfs-port/build` missing)? `kit/README.md`, "From nothing to a control car", comes first. It takes about half an hour and needs the person's own copy of the game.

Before you start, tell the person in two sentences what will not work (last section of `IMPORT.md`) and ask only what you can't find out: which file, and whether they have the right to use it.

Stop and ask the person when
- the licence is missing or forbids changes and they want to share the result;
- something would write to real saves, the real mods folder or a game file, or needs another entry of the game's data changed in memory;
- a guess in `map.toml` can't be settled from pictures and lists;
- three tries on one fault failed.

Report what you saw, with the run and the picture. A build without `FAIL` is not a tested car.
