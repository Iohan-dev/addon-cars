# E027: is the shader the cause of dim lenses?

- **Question (study 10):** the Furai's lenses stay dim (LAM-002). Address and part number are ruled out (E025). Is it the shader, `5a693bbe` in place of the stock `03b27476`?
- **Method:** one change in both directions.
  - `la3`: Vitello copy `vitlsha`, all bulbs drawn with the car's material of shader `5a693bbe` (`edits.sh`, op `shader`). Strips keep theirs.
  - `fulens`: copy of the built Furai, both headlamp lenses drawn with the stock material of `03b27476`, part 11, address (0.5, 1) (`tools/patchset.py`; the Furai itself and its Blender file are not touched).
- **Control:** `vitlctn` in the same run; the Furai of today with the same views (`fl12`).
- **Runs:** `la31`, `fl11` (changed), `fl12` (control), all at 22:00; repeats after the first look.
- **Predictions, written before the runs:** the bulbs of `vitlsha` go dim, its strips still glow. The headlamp lenses of the changed Furai glow clearly brighter than in `fl12`.
- **Limits:** in the file `_mid` of the Vitello copy the same change is made, in the base file not (it has no such material). The Furai's lenses lack one vertex channel (26) that every stock bulb has; if they stay dim or vanish, that channel is the next suspect.

## Second part: the second vertex colour

Read after `la31`: nearly every bulb of Vitello, Phoenix, Schafter3 and Emerus has channel 25 (second vertex colour) = `00 80 80 3f` and channel 26 = `ff ff xx 01..03`. The Furai's lenses have channel 25 = `c5 40 ff 21`, set by the compiler for every imported surface, and no channel 26.

- `la4`, left headlamp only, the right one is the control in each car: `vitlcol` channel 25 = `c540ff21`; `vitlchn` channel 26 = 0; `vitlcbo` both, and channels 30 and 31 = 0, so all values of a Furai lens; `vitlcan` plain copy.
- `fulen2`: as `fulens`, with channel 25 = `0080803f` on both headlamps.
- **Predictions, written before the runs:** the left headlamp of `vitlcol` and `vitlcbo` is clearly darker, that of `vitlchn` is not. The headlamps of `fulen2` are brighter than in `fl11` and `fl12`.
- **Runs:** `la41`, `fl13`.

## Results

`la31`, 23 December, one run: **the prediction was wrong.** With shader `5a693bbe` on all bulbs the lamps are as bright as in the control: share of pixels over 200 around the left headlamp 0.203 / 0.205, right 0.129 / 0.122, tail 0.038 / 0.039, brake 0.054 / 0.055 (control / changed). The built files hold the change (1,052 vertices in `_hi`, 494 in `_mid`). So the shader is not the cause of the dim lenses, and `5a693bbe` can make a lamp glow.

`fl11` (changed) and `fl12` (today's Furai), 23 December, one run each: **the prediction was right for the Furai.** From the front, the left headlamp's lens is lit over its whole face in `fl11` (pixels over 200: 0.026 against 0.003); in `fl12` only a streak shows. In the view into the beam both are the same, since the beam outshines the lens. The right lens is hidden in this view. Tail and brake lenses were not changed and are dark in both.

The two results together: the shader alone is not it (`la31`), so on the Furai it is part number 11 or the address, or the shader together with one of them. `fulen3` separates this: headlamps keep `5a693bbe` and get only part 11; the tail lens on `taillight_l` gets shader, part and address. Run `fl14`. **Prediction, written before the run:** part 11 alone lights the headlamp lens; the left tail lens lights up red.

**Seen on the way:** in the beam view a row of seven white dots hangs in front of the bonnet, clear of the Furai's lens, and in the front view one white and one green spot sit on the bonnet's edge. That is where the Vitello has its headlamps. The points of the catalogue do make a glow of their own, at the donor's place (LAM-002, LAM-006).

`la41`, 23 December, one run: **the prediction was wrong.** The left headlamps of all four cars are equally bright (share over 200 in the beam view 0.199 to 0.202, in the front view 0.087 to 0.094). Neither the second vertex colour nor channel 26 matters there.

This also shows a weakness of the Vitello as test car: most of its light comes from the points, not from the surface, so changes to the surface hardly show (only the colour did, E025). The seven dots in front of the Furai's bonnet are the seven points of the Vitello's `headlight_hi_l`.

## Third part: the points

- `fulen4`: as `fulens` (stock lamp material on both headlamps and the left tail lens), and 153 points of `headlight_*`, `headlight_hi_*` and `taillight_l` moved onto the Furai's own lenses (`tools/lamppoints.py`, `setfield.py`).
- **Predictions, written before the run `fl15`:** the seven floating dots are gone; both headlamps shine from their own lens in the beam view; the left tail lamp glows red, the right one stays dark.

## Results of the second and third part

One run each, 23 December, Furai at 22:00:

| Run | Headlamp lens | Points | Seen |
|---|---|---|---|
| `fl12` | as built | donor's | lens dark but for a streak; seven dots float before the bonnet |
| `fl11` | stock lamp shader, part 11, address | donor's | lens white over its whole face; dots still float |
| `fl13` | as `fl11`, second vertex colour of a bulb | donor's | as `fl11` |
| `fl14` | only part 11 | donor's | as `fl12`: **prediction wrong** |
| `fl15` | as `fl11` | on the Furai's lens | **no floating dots; the seven dots sit on the lens.** Prediction right |

- On the Furai the shader is needed for a bright lens, the part number alone does nothing. On the Vitello the shader makes no visible difference (`la31`), since its points outshine the surface.
- The points make their glow without any surface: `headlight_hi_l` has none on the Furai and all its seven points shine.
- **Tail lamp: prediction wrong.** With the bulb shader the left tail lens shows a white outline and no red (`fl14`, `fl15`), and its 137 moved points don't glow. The Vitello's tail lamp is a strip (flag 4, shader `29648098`), headlamps are bulbs (flag 0). So the points of a strip may need a surface with the strip shader. `fulen5` gives the lens that shader and the strip's vertex colours; run `fl16`. **Prediction, written before the run:** the left tail lens glows red.

`fl16`: **prediction wrong again**, the tail lens stays dark with the strip shader, and even the white outline is weaker. The headlamps repeat `fl15`: no floating dots, seven dots on the Furai's lens. So the moved headlamp points are seen twice, against floating dots in four runs with the donor's points (`fl11` to `fl14`).

Third and last try for the tail lamp: `fulen6` = `fulen4` with the lamp's row in the table changed from (221, 137, strip) to (221, 8, bulb) (`setfield.py CAR:lamp.taillight_l=221,8,0`). Eight points on the lens, bulb shader. Schafter3 has bulbs as tail lamps, so the game knows that form. **Prediction, written before the run `fl17`:** eight red dots glow on the left tail lens.


`fl17`, 23 December: **as predicted, the tail lens glows.** Eight red dots sit on the left tail lens in the rear and the brake view; in `fl15`, the same car with the row as a strip, there is nothing. So a strip's points need something more than a surface with the strip's material, a bulb's points need nothing but their place.

Repeat and extension `fulen7` (`fl18`): both tail lamps as bulbs with 60 points each over the whole lens (`lamppoints.py ... taillight_l:60 taillight_r=-taillight_l:60`); the right lens is the mirror image, since the Furai's right lens hangs on `chassis`. **Prediction, written before the run:** both tail lenses glow red as nearly closed lines; the right one too, though no surface hangs on its joint.

`fl18`, 23 December: **as predicted.** Both tail lenses glow as nearly closed red lines along their whole shape, the right one without a surface on its joint. The seven points of each high beam sit on the headlamp lens (third time).

## Conclusion

1. Glow points shine by themselves at the place the catalogue gives them, if their lamp is of the bulb kind (flag 0). Seen in every run since `fl11`.
2. A lamp of the strip kind (flag 4) stays dark on a foreign body; what ties its points to the mesh is still unknown. It need not be known: the same lamp as bulbs glows with 8 points (`fl17`) and with 60 (`fl18`).
3. The lens itself lights up only with the lamp shader (`fl11`, `fl13`, `fl15` to `fl18` against `fl12`, `fl14`).
