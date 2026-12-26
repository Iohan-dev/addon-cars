# E061: does the rule about drivers keep the added car off the street?

25 December 2026, build 1.0.2.1. Follows E036 (TRA-004): the added copy of the Vitello has 64 % of a street group but makes up 3 to 8 % of its cars.

## Read

- A type record has a field `b6b97572` with a flag and two lists of tags, `Required` and `Blocked`. The names are the schema's; what they apply to is a guess from which cars have them: every supercar looked at requires `72f8bcde`; police, fishing, army and other special cars require other tags; saloons of the street group (`sugoi`, `raiden`) require none.
- **Guess:** the lists say who may drive the car. The game picks the copy, finds nobody fitting for the wheel, and gives the car up.

## Test

One street group with two copies of the Vitello, 39 % each, so both have the same chance in the same run (`tools/streets.py`, group `c3fc1123`; entry of `data.rpf` in memory only, as allowed for TRA-001):

- `trafone`: as the Vitello
- `traftwo`: `Required` emptied, nothing else (`setfield.py traftwo:type.b6b97572.Required=[]`)

Downtown as `ws11`, runs `dr1`, `dr2`, three rounds of 30 s each. Counted: cars set up, by model (`soundrecord`).

**Limits, written before the runs**

- **Confirmed:** in both runs at least 10 `traftwo`, and at least three times as many as `trafone`.
- **Refuted:** in both runs fewer than 5 `traftwo`, or no more than one and a half times as many as `trafone`.
- Anything else: a third run, then judged on the sum.
- Doesn't count: fewer than 20 stock cars of the group in the run, or the changed entry isn't served (`ours=` in the log).
- No exception, `data.rpf` and `packs.rpf` unchanged.

If it is refuted, the next fields in which the supercars differ from the group's cars are the class and the tags of the vehicle.

## Read while the queue was still before these runs (25 December, 15:10)

The Gemini worker found, and my own decompiles of the same functions confirm: +0x63fe80 chooses which model of a group is loaded next. It gives every model of the group a number made of how many cars of it are in use, how often it stands in two lists of models in use, a bonus for some, and a random part, and takes the lowest. +0x52b02c0 then picks the car for the street from the loaded models only. Neither reads the group's chance (record +0x10).

**So a new guess, written before `dr1` and `dr2`:** every model of a group has the same chance, whatever number stands beside it. The group has nine stock models; one added model then gets about 10 %, and E036 saw 3 to 13 %. For `dr1` and `dr2` this predicts that `trafone` and `traftwo` come about equally often, each about one car in eleven of the group's, so the driver rule is refuted.

**The runs of E036 counted again by model** (`ts3`, `ts4`, `ts6`, `ts7`, `ws11`, `ws12` together, 266 cars of the group): tailgater2 42, schafters 38, raiden 35, animus 34, vstr 31, meritlx 23, sugoi 20, an unnamed one 18, **the copy 16**, pmp700 9. So the copy, with sixteen times the chance of each stock model, came about as often as one of them. It isn't rare; it is one model among ten, and the number beside it does nothing.

## Result (`dr1`, `dr2`, `dr3`, 25 December)

Cars of the group that the game set up; the changed entry was served in all three runs, no exception, `packs.rpf` unchanged.

| Run | nine stock models | `trafone` (as the Vitello) | `traftwo` (no required driver tag) |
|---|---|---|---|
| `dr1` | 49 | 0 | 5 |
| `dr2` | 39 | 6 | 11 |
| `dr3` | 58 | 3 | 0 |
| together | 146 | 9 | 16 |

**By the limits: undecided.** On the sum `traftwo` came 1.8 times as often, less than the three times that would confirm the driver rule and more than the one and a half that would refute it. Three runs were the most I allow for one question, so it stays at that. What speaks against the rule all the same: the copy that keeps it was driven about nine times, and in `dr3` it was the only one of the two. The rule doesn't keep a car off the street.

**The other prediction, that every model has the same chance whatever number stands beside it, fits.** The nine stock models came 4 to 25 times each, 16 on average; the two copies, each given 39 % of the group, came 9 and 16 times. If the numbers counted, the copies would have made up four cars in five; they made up one in seven. A model comes in clumps, because the game loads a few models at a time, so single runs differ a lot.
