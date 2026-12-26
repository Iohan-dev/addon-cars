# E060: how does the game find a car's price, and which shop sells cars?

25 December 2026, build 1.0.2.1. Read only; nothing was run or changed. Follows E035 (BUY-001).

## Read

- **No shop list names a car.** `tools/shopcars.py`: 362 car items, all 362 in the price file, none in the shop file. In the unpacked archives the Vitello's item key stands in the item, price and award files and in the car's own family record, nowhere else. So a car is not sold as clothes or parts are, by a list of its shop. What sells cars is still unknown; the scripts are not unpacked.
- **The price table is searched in place.** One pointer (+0xabb9aa8) leads to the loaded price file; 38 functions read it. The ones looked at each contain the search themselves: a sorted list of rows of 0x28 bytes, halved until the key is met. Lists in that object: +0x30/+0x38, +0x48/+0x50, +0x60/+0x68 (first taken for what an item costs; wrong, see below), +0xa8/+0xb0, +0xc0/+0xc8, +0xf0/+0xf8 (pointer, 16-bit number of rows).
- Examples: +0x3e9b950 number of prices of an item (this is what the "cost call" of E035 answers), +0x2ec3150 its first price of kind 7c407083 (money).

## What follows

There is no single lookup to answer for our key, as there is for the item itself (+0xb1ed80). A price for an own item therefore needs a row in the live list: a longer copy of the sorted list with our row in it, and the pointer and the number in the loaded table changed to it. Gone when the game ends; no file changed. **This writes into the running game's tables and waits for the user's word.**

## Read later the same day: a public shop mod already does this

PandaMart 7 (Leering, MIT), read for facts, nothing copied. It sells 147 cars by a phone app, also some the game never sells:

- **What a car costs** (map `11f28028`, the list at +0x30 with its number at +0x38 in the loaded price file): each car item has three ways to be had. `catalog.py --prices` shows them: `82f1e033` for nothing, `c96fec6b` the full price (Vitello 750,000, Sultan 21,500), `f84593a4` a small one (43,750 and 5,400).
- **A car without a row** gets a copy of a sold car's row with its own key, in a longer copy of the list; then the pointer and the number are changed. In memory, once per session, after the player has an inventory. This is the way described above, tried by others in the game. **Correction of the first part, checked in the program and the file:** +0x30/+0x38 is what an item costs (map `11f28028`, 25,064 rows; read by +0x20a0680, the script call E035 used), and +0x60/+0x68 is what it sells for (`6778ed8b`, 6,022 rows; +0x3e9b950 and +0x2ec3150).
- **Buying:** the shop takes the money itself, asks the game for the item by the free way (`82f1e033`), looks up the new item by its number, attaches the car's data and moves it to a free garage place. All by the game's own script calls (add request +0x3e89820, outcome +0x3e89f60, move +0x3e8afa0).
- **Its list of cars is built in** (key and model name). An add-on needs a line there, or a shop of our own that makes the same calls.

So for our car three things are needed: the answered lookup (works, E035), a row of costs (waits for the user's word), and a line in a shop.
