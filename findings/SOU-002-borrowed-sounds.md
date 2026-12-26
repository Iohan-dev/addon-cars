+++
claim = "A mod can give an add-on the complete sounds of any stock car while the game runs: it fills in the one-time override just before the game picks the record. No file or table is changed, and nothing is left when the mod is gone."
system = "sound"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "raiden", "mule"]
scope = "cars"
depends_on = ["SOU-001"]
affects = []
unknown = ["Whether the engine speed fits a car with another gearbox"]

[[evidence]]
kind = "code"
rva = ["0xdef2c3", "0xdef480"]
says = "the 32-bit name is read once, looked up among the car records and cleared"

[[evidence]]
kind = "game"
experiment = "E034-sound-record.md"
runs = 3
seen = "sa3: three copies got the Vitello's, the Mule's and the Raiden's record at both spawns; sb1, sb2: a copy kept the Raiden's record for 120 s at both spawns, looked at every 10 s"

[[evidence]]
kind = "game"
experiment = "E034-sound-record.md"
runs = 4
seen = "rq3 to rq6: in a blind test of three rounds one person matched all nine copies to the stock Vitello, Mule and Raiden; the first two were heard as that engine; of a later recording of the Raiden's copy while driving the same person said that it now sounds like an electric car (25 December)"
+++
Own recordings are possible beside the game's sound: redline-suite f61d3c0 (ywsav, all rights reserved, nothing of it is used) plays engine loops of its own through the mod loader VISE, following the engine speed, and by road speed for electric cars. Not tried here.

**Judge an electric car while it drives.** Standing with gas and handbrake it gives almost only short knocks, with the sounds of the Raiden, the Neon and the Caddy alike (`kn3`); most likely the car working against its brake. While driving, the tones of the Raiden's motor rise with the speed on the stock car and on the copy (`kn1`, `kn2`, 44 to 47 and 68 to 72 Hz per m/s).

The choice is made anew each time a car appears, so the mod has to stay installed. Test mod: `phoenix77gt/drive/sound.rs`, `PHOENIX_SOUND_AS=<64-bit model name>=<32-bit donor name>`. The idea of swapping sounds in the running game is from redline-menu, which swaps the engine only.
