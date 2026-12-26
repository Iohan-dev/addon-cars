# Technical decisions

Newest last. Each entry: what was decided, why, and what it rests on. Failed experiments are in `experiments/`, open questions in `OPEN.md`.

| Date | Decision | Why |
|---|---|---|
| 2026-12-23 | The control car is an unmodified copy of the Vitello under a new name, with its own name in the handling file | Shows what the add-on route itself changes. Without its own handling name it can crash the game (LOA-005, E003) |
| 2026-12-23 | A finding is "verified" only after a one-variable experiment seen twice | Crash results differ widely between equal runs (DAM-008). A cause that fits every symptom can still be chance (E005) |
| 2026-12-23 | Names found inside the game's data stay out of the published tables | They are game content; only names we worked out or that are public are listed. Exempt since 26 December: the joints of a skeleton and the model names, without which no body can be built or spawned |
| 2026-12-23 | Model files are padded or laid out so that nothing crosses the last 64 KiB boundary | The game loads two blocks at unrelated addresses (ANA-004) |
| 2026-12-23 | Numbers from a parked car count only until something moves it | Aeroplanes taxi over the test place (E004) |
| 2026-12-23 | Damage of two cars is compared only when both ran in both places of a run | Later cars seem to be hit harder, perhaps by traffic (E004) |
| 2026-12-23 | Any stock vehicle can be the donor: its facts are read from the archives by name, instead of pinned profiles | Six new types spawn sets were built this way without hand work (TYP-004) |
| 2026-12-23 | Driving tests press the player's own inputs; the task calls for steering and braking are not used | The task "vehicle temp action" did nothing with actions 23, 7 and 8. Inputs drive the car like a person does |
| 2026-12-23 | At most four cars per run, each looked at by name | The test runner supports four add-ons beside the Phoenix; more made runs fail |
| 2026-12-23 | Sound is recorded with the game muted, by the emulator's own capture | Runs must not disturb the user. Comparison is by numbers (levels per band), listening stays with the user |
| 2026-12-23 | A joint, a record or a table is tested by hiding it, not by deleting it | Deleting moves everything behind it and changes more than one thing. A changed name hash changes only the search |
| 2026-12-23 | A lookup table is always filled again after a name changes | Six runs hung because the table still had the old slot (E008) |
| 2026-12-23 | Workshop, shop and NPC questions are asked through the game's own calls, on scratch saves, in views of the test mod | Reading the program for each would take far longer; the calls give the game's own answer |
| 2026-12-23 | Traffic groups are read, not changed | They lie in `data.rpf`, outside the one entry that may be changed in memory. Needs the user's decision |
| 2026-12-23 | Public projects and add-ons are read as references and credited; their claims start at inferred, whatever they say themselves | PROJECT-OASIS (noncommercial licence) names much that we lacked, but its reports mark many parts as not tested in game. Its code is not used here. Claims that our own reader repeats on stock files move up (LAM-006, WHE-001) |
| 2026-12-23 | Nothing that depends on s21carloader is used | Two of the three add-ons read need it; it switches off the check of the game's archives |
| 2026-12-23 | Donor route stays; building without a donor is noted only (LOA-010) | A donor brings tested values for what is not understood |
| 2026-12-23 | Stance and wheel sizes go through the wheel table and shared wheel parts, not through a memory writer | The game has its own parts for camber, track and size (WOR-004) |
| 2026-12-23 | The lookup-table rule of checkcar.py asks whether each joint can be reached, not whether the order is that of stock | The old rule failed the Corsa, which works |
| 2026-12-23 | The registration mod asks for an add-on's stock textures with the game's own request function | Files outside an archive have no texture list, so nobody else asks (MAT-005). It only calls a function; no data of the game is changed |
| 2026-12-23 | Switches that proved useless (weight, group, look-ups by model) were taken out of the mod | Less code between the game and the add-on; the tries are described in E031 |
