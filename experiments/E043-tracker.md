# E043: which record gives a car the Advanced Tracker?

- **Question (INS-001):** an add-on inherits the donor's Advanced Tracker. From where, and how does a producer leave it out?
- **Read first:** Kerosene (ACDevkit, MIT) and real-garages-vi (korpsicle, MIT) say that a tracker is a part like a rim: slot `tracker` (8c570222), items `basic_tracker` 8bc8be8d, `integrated_tracker` 3a402c7e, `advanced_tracker` bcd8a25f, `military_tracker` 6cfddd3e. Their code is not used.
- **Repeated in our files:** the four names give these hashes. 672 of 3,879 looks list one of them (411 integrated, 198 advanced, 63 military). Of the Vitello's 20 looks exactly one does, `539d2986`, with the advanced one, and that is the look every Vitello copy of ours is made from; the Furai carries the entry too. No family record lists a tracker among the usable parts.
- **Method:** `_GET_CURRENT_MOD_ITEM_IN_SLOT` for the slot `tracker`, each 0.7 s. View `trylooks` puts on looks in turn, view `tryuntrack` takes the item off with the call the workshop's scripts use and reads on for 6 s.
- **Cars:** `vittrk0` (copy, unchanged), `vittrno` (copy, its look's entry `bcd8a25f` replaced by a part it lists already, `00d34c67`), stock Vitello. Runs `tk1`, `tk2`.
- **Limits, written before the runs:** passed if the slot reads `bcd8a25f` on `vittrk0` and nothing on `vittrno`, on the stock car `bcd8a25f` with look `539d2986` and nothing with `a442345e`, and after the removal nothing from 1 s to 6 s, in two of two runs. Failed if the slot doesn't match the look or the tracker comes back. Doesn't count if the call returns nothing on the stock car with `539d2986` as well.
- **Prediction, written before the runs:** passes.

## Results

`tk1` and `tk2`, 24 December, slot read 9 to 10 times per view, the same in both runs, no exception, `packs.rpf` unchanged:

| Car | At the spawn | Look `a442345e` put on (has none) | Look `539d2986` put on (has the advanced one) | After the remove call |
|---|---|---|---|---|
| `vittrk0` | `bcd8a25f` | still `bcd8a25f` | `bcd8a25f` | empty, for the 5.6 s watched |
| `vittrno`, entry replaced | empty | empty | **still empty** | empty |
| stock Vitello | `bcd8a25f` | still `bcd8a25f` | `bcd8a25f` | empty, for the 5.6 s watched |

- **The look a car is made with gives it the tracker: passed.** With the entry it has one, with the entry replaced it has none, two of two runs.
- **Removal: passed.** Empty until the end of the view.
- **One part of the prediction was wrong:** a look put on later (view `trylooks`) neither takes the tracker off nor gives one, on the stock car either. It changes other parts (E039), but not this slot.
