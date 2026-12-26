# E019: does an add-on answer to the game's own calls for glass, dirt, doors and colours?

- **Question (studies 8, 9, 11):** glass breaking, dirt, falling doors, colours and the workshop kit are asked for through script calls. Does a copy answer like the stock car?
- **Method:** views `tryfacts trydirt trywindown tryshot trywinoff tryfix trydoors` (one step each 0.7 s, answers in the log, all pictures kept; `lab/strip.py`).
- **Control:** the stock Vitello in the same run.
- **Runs:** `tr11 tr12`.
- **Predictions, written before the runs:** every step looks the same on both cars and the numbers in `facts` agree, except the name and perhaps the number of workshop parts. A bullet cracks the side window and leaves a star in the windscreen.

## Results

First run `tr11`: the add-on answers like the stock car.

- Dirt appears and washes off, the windscreen comes out and is there again after the repair, doors, lids and the engine cover fall off, on both cars.
- `facts` agree but for the plate style (3 on the copy, 0 on the stock car).
- **Failed parts of the test:** the shot call leaves no mark on either car, so `tryshot` says nothing about glass (prediction not tested). The lowered window can't be seen clearly in the picture.

Second run `tr12`: again both cars answer alike, step by step: windows down `0000001111` and up again, single windows out by script, repair, doors and lids off (body 0.938, then 0.877). Side windows do go down and up here; the shot leaves no mark again. Glass that is shot stays untested.
