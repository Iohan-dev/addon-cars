# E022: does a new item key in the family record make a new shop item?

- **Question (study 15):** a car's shop item is `CVehicleSpecData.itemId`. The key appears nowhere else but in the 13 text tables (`where.py --hash`, `rtread grep`). Copies keep the donor's key, so a bought copy would count as the donor. Does the game accept a key of our own?
- **Method:** `lab/fields.sh it1 vititmo:family.itemId=vititmo_item`; view `tryitems` asks the item database about keys: donor, own, Phoenix, a made-up number, a livery and a bumper canard of the Vitello. The calls only read.
- **Control:** the donor's key (must be valid) and the made-up number (must not be).
- **Runs:** `it11 it12`.
- **Prediction, written before the runs:** the own key is valid, because the database seems to be built from the family records. If not, items come from a list we have not found.

## Results

First run `it11`:

| Key | Valid item? |
|---|---|
| donor fc4e8c1a, Phoenix 6f433a91 | yes |
| livery a2609c0d, bumper canard b823bf6e | yes |
| own key a8b2c974 | **no** |
| made-up 12345678 | no |

**Prediction wrong:** the item database is not built from the family records. A key of our own names nothing until an item exists for it; where items are defined is open.

`it12`: the same six answers. Seen twice.
