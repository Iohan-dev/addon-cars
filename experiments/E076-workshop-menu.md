# E076: what does the game's workshop ask, and does it take an add-on car?

- **Why:** own parts are only worth building if the workshop's own menu takes an add-on car and lists its parts. So far only the list call was tested, by our own script (E040). PROJECT-OASIS warns: "Avoid taking independent vehicles into mod shops. A crash has been observed there." It names no cause.
- **Cars:** the stock Vitello and an add-on that is an unchanged copy of it, one after the other in the same run.
- **Place:** Euroform Automotive, the workshop for luxury cars, at -1157.93, -134.54, 2.50 (place from gta6-mod-shops, Nemilosu-Kazzak, MIT).
- **Save:** the end-of-story save given by the user on 26 December 2026, scratch copy. Control run `ws0`: loads with our mods, 9 stacks of cash, about 2.88 million together, five garages; the user's own saves unchanged.
- **Way:** the car is put down before the door and driven in through the title's own inputs (view `shop`). `phoenix77gt/drive/shop.rs` stands in front of the function every workshop list ends in (+0x32ecb40; found by VISE, letilav0, MIT) and passes each call on unchanged. It notes car, slot, kinds of shop and the parts in the answer.
- **Limits, written before the first run, two runs each:**

| Question | Passed | Failed |
|---|---|---|
| does the copy get in and out? | no exception, car and player outside again | exception: its place in the program is read before anything is built |
| is the menu the same? | the copy is asked for the same slots and kinds of shop as the Vitello, and gets the same parts | shut, fewer slots or other parts: look for the call that answers differently |
| can a stock part be bought? | cash goes down by the shown price once, the part is on the car | which call refused, with its answer |

- At most three attempts to get the test into the menu by itself. After that the user drives in while the log runs.
- **Not part of this:** own parts, own prices.

## Results

Runs of 26 and 27 December 2026, none with an exception. The user's own saves and `packs.rpf` were unchanged after each.

| Run | Car | Result |
|---|---|---|
| `wx1` | copy, as spawned | refused at the door: "Mod shops won't service stolen vehicles with advanced trackers". A rule of the game for any spawned car, not for add-ons. Cured in the test by marking the car as the player's and taking the tracker off through the game's own calls |
| `wm1` | copy, then stock Vitello | both in and out again. The workshop asked the same 402 questions about both, for 64 slots, and got the same 1,515 parts |
| `wm2` | copy | dialog "Unregistered vehicle…" first, then the menu |
| `wm3` | copy | "Luxury Build – Standard" bought: 1,063,000 -> 1,059,560, the shown 3,440 |
| `wm4` | copy | twelve pages of bodywork |
| `wm5`-`wm8` | both | same menus; the key presses of the test came too late to buy |
| `wm9` | copy | "Ducktail", 690: 12,042 -> 11,352, "Purchased", "Applied", on the car after leaving |
| `wm10` | stock Vitello | "Aggressive Top Mounted Wing", 1,410: 863,000 -> 861,590, "Applied" |

| Question | Result |
|---|---|
| does the copy get in and out? | **passed**, every run |
| is the menu the same? | **passed**: same slots, kinds of shop and parts |
| can a stock part be bought? | **passed** on both cars, exact price, charged once |

- The crash PROJECT-OASIS warns of didn't show. Its cause stays unknown to us.
- The menu sorts a page by price, not by the order of the car's list.
- Limit: one workshop (Euroform Automotive), one donor.
