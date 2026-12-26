# E018: what do the lamp positions in the type record and the ray-tracing files do?

- **Question (study 10):** where does the glow of a lamp come from, and what is lost without the ray-tracing files?
- **Method:** `vitlcor` = Vitello copy with `coronaPositions` 0–4 one metre higher (`lab/fields.sh la1`); for the second half the plain copy with and without its ray-tracing files (`PHOENIX_RT=off`).
- **Control:** `vitlctl`, and `rt12` for `rt11`.
- **Runs:** `la11 la12` at 22:00 (front, rear, beam, brake), `rt11` without and `rt12` with ray-tracing files (front, rear, right, top).
- **Predictions, written before the runs:** the glow of `vitlcor` hangs one metre above its lamps while light on the ground and the lens stay (LAM-001). Without ray-tracing files the car has no mirror image in the ground and in windows, and its shadow stays.

## Results

Runs `la11` and `la12`, 23 December, the same both times: on `vitlcor` the bright glare on the near headlamp is **gone**. The changed points belong to five lamps, `headlight_l` with its only point among them; `headlight_r` keeps its own. Nothing hangs above the car. The lens, the tail lamps and the light on the ground stay.

- Glow one metre above the lamp: **wrong**. The glare vanishes. Why is not known: a missing surface is not the reason, as points shine without one elsewhere (E027).
- Lens and light on the ground stay: right.

Runs `rt11` (without) and `rt12` (with ray-tracing files) by day: no difference in any view, shadow included. The first half of the prediction (no mirror image) could not be judged: the apron has no surface that mirrors a car.
