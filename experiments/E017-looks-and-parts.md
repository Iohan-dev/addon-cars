# E017: is a look only a list of parts and a colour?

- **Question (study 14):** can a car be given a spoiler or a full race kit by changing the part list of its look, without new files?
- **Method:** Vitello copies with one field of the look changed (`lab/fields.sh wo1`; `tools/mods.py vitello --look HASH` lists the parts).
- **Control:** `vitwctl`, no change.
- **Runs:** `wo11 wo12`, views right, rear, top, doors.
- **Predictions, written before the runs:** `vitwspo` shows the spoiler and other bonnet of look 95767dec; `vitwful` the race kit of look 3b74e693 with the original pieces gone; `vitwcol` only changes the paint. None changes the driving.

## Results

Runs `wo11` and `wo12`, 23 December, the same both times:

| Car | Seen | Prediction |
|---|---|---|
| `vitwspo` part list of look 95767dec | its spoiler and dark parts, the plate | right |
| `vitwful` part list of look 3b74e693 | the race kit: livery, large wing, other bumpers; the original pieces are gone | right |
| `vitwcol` colour field | stays green like the control | **wrong**: the field does not decide the paint of a car placed by script |
