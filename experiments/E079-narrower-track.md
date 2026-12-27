# E079: a narrower track with the game's own wheel parts

27 December 2026, build 1.0.2.1.

- **Fault:** the i8's wheels stand 8 cm (front) and 12 cm (rear) outside its body (`i8day`, `i8in`). The body is fitted to the donor's wheelbase, but the hubs stay at the Vitello's 0.842 and 0.839 m from the middle, with its tyres 0.255 and about 0.355 m wide. The model's hubs, at the same scale, are at 0.755.
- **Read from the files** (`_common/wheel_spacing*`, `wheel_width*`): the slots `wheel_spacing`, `wheel_spacing_front`, `wheel_spacing_rear` have steps from -0.04 to +0.10, the slots `wheel_width...` from -0.18 to +1.0. Their feature carries `axle`, `Spacing` or `width`, and `incremental`.
- **Prediction:** the numbers are metres per wheel and add up over the slots: `wheel_spacing` -0.04 with `_front` -0.04 and `_rear` -0.04 brings each wheel in by 8 cm; `wheel_width_front` -0.04 and `_rear` -0.09 make the tyres narrower by that much.

**Limits, written before the runs** `tw1`, `tw2`: the five parts put on the i8 one after another, pictures from the rear before and after.

| Result | Limit, both runs |
|---|---|
| Passed | every slot reports its part; seen from behind no tyre stands outside the body; the wheels still turn and steer (`i8` drive run with the parts in its look) |
| Failed | a slot stays empty, or the wheels move by less than 5 cm |

## Results

Runs of 27 December 2026, no exception; the user's own saves and `packs.rpf` unchanged.

| Run | Result |
|---|---|
| `tw1`, `tw2` (parts put on by the test) | all five slots report their part; before, the wheels stand 8 to 12 cm outside the body, after it they are flush |
| `ih1`, `ih2` (parts in the car's own look) | flush from the start; the wheels turn and steer; circles of 11.4 m and 4.7 m radius, the Vitello beside it 11.4 and 4.7 |

- **Passed.** `ie1` and `ie2` don't count: a view name was wrong and the test mod did nothing. `queue.sh add` refuses such a name since.
- The collision discs and the driving are the donor's; the narrower track is seen, not felt.
