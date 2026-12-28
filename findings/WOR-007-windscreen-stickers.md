+++
claim = "The game's windscreen stickers and sunstrips show only if the corners of the windscreen carry the window's number (first byte of channel 24: 93 left, 94 right half; rear 97, 98), 255 in the last two bytes of that channel, and a place on the pictures of channels 30 and 31. Glass made by Vehicle Forge has none of them: the workshop sells the stickers, takes the money, and nothing shows."
system = "workshop"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "deviant", "emerus", "thrax", "schafter3", "Furai on vitello", "BMW i8"]
scope = "cars and add-ons with a windscreen"
depends_on = ["WOR-005", "WOR-006", "GLA-002"]
affects = []
unknown = ["Which of the values a sticker needs one by one: number and places alone weren't enough, all together were", "Whether anything of the shop uses the numbers of the side windows (101 to 107); ours still have 0 there"]

[[evidence]]
kind = "game"
experiment = "E089-what-can-go-wrong-with-parts.md"
runs = 7
seen = "ks1, stock Vitello: lettering and white strip show; ks2, ks3: nothing on i8 and Furai; ks4, ks5: number and places alone, no sticker, only the Furai's glass shines differently; ks6, ks7: with 255 in the other bytes lettering and strips show on both, at the upper edge, the right way round"

[[evidence]]
kind = "command"
run = 'python glassmarks.py --check deviant emerus thrax'
expect = 'deviant_hi: 824 of 824'
+++
| Value | Stock windscreen |
|---|---|
| channel 24, byte 0 | 93 left half, 94 right half (seen from the driver's seat forwards); rear window 97, 98; side windows 101, 102, 104 to 107 |
| byte 1 | 13 at the upper edge, rising to 255 lower down; ours is 255 everywhere |
| bytes 2, 3 | 255; Vehicle Forge writes 0 and 60 |
| channel 30 | the livery's view from above, unbroken over roof, glass and bonnet |
| channel 31 | a picture of the glass alone: the middle at 0.25 (rear 0.75), the upper edge at 0.01, one scale for both directions, as large as fits into 0.5 x 0.24 |

**For producers:** `tools/glassmarks.py SET CAR` writes all of it into a finished set, `newcar.sh` calls it, `checkcar.py` warns if it is missing. Stickers of our own as an extra part (E085) don't need it.
