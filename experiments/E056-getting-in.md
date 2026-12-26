# E056: does an add-on lose the movements that were made for its donor?

24 December 2026, build 1.0.2.1. Row 24 (MET-008): file 147 of `packs.rpf` names the Vitello 27 times.

- **Read:** the file is a tree of rules for people's movements (conditions such as `CAIConditionHealthState`, `CAIConditionCrouched`; branches such as `Enter`, `Exit`, `Stationary`, `Injured`). Some branches are chosen by the car, in lists of a car's name or `default` (`CTC_Vehicle`). The Vitello has 27 such entries, Phoenix 25, Schafter 11, Banshee 8, Italirsx 7, Deviant 6; Thrax, Emerus, Furia, Tempesta, Mule and Sanchez none.
- **So** an add-on is never in these lists and takes `default`, like the Emerus. Its donor's exceptions are lost.
- **Runs `an11`, `an12`:** `vitpctl` (an unchanged copy) and the stock Vitello, views out, in, in2, in3: the player gets out and in.
- **Prediction, written before the runs:** no difference to be seen. The exceptions sit in branches for special cases (injured, crouching).
- **Limits, written before the runs:** differs if in both runs the same pictures show another door or another pose of the person on copy and stock car; same if they don't. Doesn't count if the player doesn't get out or in.

## Result

**Same.** In both runs the poses and the door agree in every picture taken at the same moment, and the player gets out and in on both cars. The door turns to 0.96 to 0.98 rad on both. It is open for 1.77 / 1.77 s while getting out (copy) and 1.77 / 1.82 s (stock), and for 1.52 / 1.53 s and 1.51 / 1.52 s while getting in. Predicted. Being injured, crouching or hurried wasn't tried. `packs.rpf` unchanged.
