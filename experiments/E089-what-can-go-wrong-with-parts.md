# E089: what can go wrong when parts are added

28 December 2026, build 1.0.2.1. Asked for by the user: possible problems when new parts are added to the workshop, to the game's own cars and to imported cars. Sources: our own experiments, and reported faults of 18 public projects (collected by the Gemini worker, the ones used here checked at their source).

**Marks:** *guarded* = a tool or the mod stops it or warns; *tested* = seen in the game to be harmless or handled; *open* = not tested.

## Tests, limits written before the runs

Cars: Furai and i8 from `startup-garage`; test saves only; parts put on by the game's own call unless "workshop" is written.

| Test | Runs | Passed | Failed |
|---|---|---|---|
| A. All own parts of a car on at once, then each one off and on again | `ra1` i8, `ra2` Furai | every part has its slot, none takes another one off, none pokes through body or wheels in the pictures | a part drops another, or shows through |
| B. Smallest and largest stock rim | `rb1` i8, `rb2` Furai | wheel stays in the arch as with the stock rim, car's height the same, no exception | tyre through the body, car sinks or floats |
| C. Own parts from 80 m | `rc1`, both cars | parts seen, in the car's colours | gone or black |
| D. A save with own parts, loaded with a set in which one part is missing | `rd1`, `rd2` | car stays in the garage, the other parts stay | car gone, crash |
| E. The same part bought twice in the workshop | `re1` | second time costs nothing or is refused | paid twice |
| F. Everything that needs an own part on a stock car: record loaded anew, traffic, Vitello owned before, two mods on one list | none | waits for the user's word on E080 | |
