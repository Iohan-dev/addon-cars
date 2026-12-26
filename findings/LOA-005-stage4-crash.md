+++
claim = "A stock car can crash the game after an add-on made from it has been unloaded, because both use the same name for their handling file."
system = "loading"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix"]
scope = "any vehicle"
depends_on = ["LOA-004", "LOA-009"]
affects = ["HAN-003"]
unknown = ["Why one of the crashes stopped at another place (+0x2215c35, a thread that hung) instead of +0x1c3a4de"]

[[evidence]]
kind = "game"
experiment = "E003-handling-name.md"
runs = 2

[[evidence]]
kind = "code"
rva = ["0x1c3a4de", "0x2e1bfd0", "0x51b1310"]
says = "look up a loaded handling file by the 64-bit hash of its name, then a table inside it; the crash is a read of freed memory in that table"
+++

The first crash (stage 4, stock Phoenix after the Phoenix GT) and five later ones stopped at `+0x1c3a4de` with the donor's name hash
in a register. With the add-on's own name in its handling file the same series of eight cars ran to its end twice; with the donor's
name it stopped after three and after six cars.

After the fix in our Vehicle Forge clone the Furai and the stock Vitello were spawned and removed in turn, eight cars per run, twice
without a crash (`fixa1`, `fixa2`). Before it, the same pair crashed at `+0x1c3a4de` (`furaia1`).

**For a producer:** no file of an add-on may carry the donor's name. The patch `own-handling-name.patch` for Vehicle Forge writes the
own name and refuses a package without it; `tools/ownname.py` corrects a set built without the patch.
