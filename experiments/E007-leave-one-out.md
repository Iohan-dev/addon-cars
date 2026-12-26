# E007: which registration records does a car need?

- **Question (study 1):** which of the things an add-on brings are needed before it can spawn, and what does each of them do?
- **Method:** unmodified Vitello copies, each without exactly one thing. `lab/leaveout.sh SET NAME=WHAT...` builds the set, `tools/leaveout.py` takes the record out of the vehicle table's list or keeps the loader mod from registering a file. The control car `vitctrl` has everything. Each set runs twice; every car is spawned, entered, looked at from 5.6, 22 and 80 m, and driven a little.
- **Predictions, written before the runs:**

| Left out | Prediction |
|---|---|
| base file `.zft` | does not spawn: the model never finishes loading |
| `_hi` file | spawns; seen from close by it looks like the medium level |
| `_mid` file | spawns; missing or rough at 22 m |
| `_vehicleinfostr` file | does not spawn: the type record waits for it |
| `_handlinginfo` file | does not spawn, for the same reason |
| changeset rows of the three model files | no difference, as the loader mod registers the files itself |
| driving profile under the car's name | spawns but drives badly, or crashes the game |
| type record | the game does not know the model at all |
| family record | spawns, perhaps without its body |
| body record | spawns without a body |
| part record | spawns without a body |
| look record | spawns like the control, with another colour |
| seven recipe records | does not spawn or spawns bare |
| object record in the component table | not drawn: it holds the switching distances |
| wheel table | brakes far too large, right rims turned inwards (E001) |

## Results

First runs `lo11 lo21 lo31 lo41`, second runs `lo12 lo22 lo32 lo33 lo42`. A stage says when the game first notices: at boot (the model is unknown), at the request, or never.

| Left out | Result | Prediction |
|---|---|---|
| base file `.zft` | the game does not know the model (`absent`) | wrong stage: the base file is what makes a model known, it does not hang in loading |
| type record | the game does not know the model | right |
| body record | crash at the spawn request: endless recursion, stack overflow at +0x5364402 | wrong: not a car without a body |
| driving profile under the car's name | crash at the spawn request, 0xc0000005 | right |
| object record in the component table | spawns; only the wheels and the player are drawn | right |
| wheel table | spawns; brakes far too large, right rims turned inwards | right |
| `_vehicleinfostr` file | spawns and drives, but stays the rough shell for good, at every distance | wrong: it does not block the spawn |
| `_hi` file | spawns; plain rims and panels close up | right |
| `_mid` file | spawns; no difference seen from 5.6, 22 and 80 m | wrong |
| `_handlinginfo` file | spawns and drives the same | wrong |
| changeset rows of the three model files | no difference | right |
| seven recipe records | no difference when spawned by script | wrong |

The second runs `lo12 lo22 lo42` gave the same result for every row above.

| Left out | Result | Prediction |
|---|---|---|
| family record | crash at the spawn request, 0xc0000005 at +0x55064bc (`lo32`, again in `lo33`) | wrong: not a car without a body |

| look record | never spawns: "the vehicle was not made in 30 s", no crash (`lo35`, again in `lo37`) | **wrong**: not a car in another colour |
| part record | spawns; only the wheels and the driver are drawn, at 5.6, 22 and 80 m (`lo35`, again in `lo36`) | right |

What follows: the rough shell every new car shows for a second (LOA-006) is the state before the vehicle info file has arrived.

`lo34` repeats the car without its body record: the same crash at the spawn request.
