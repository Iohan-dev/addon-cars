+++
claim = "When two loaded files carry a record under the same name, unloading one can take the other's entry out of the game's list, because the entry is looked for by name only. The game's own cars never share such names; two add-ons of one donor, or an add-on and its donor, share all of the donor's records of designs, and then lose the masks of stripes."
system = "loading"
level = "verified"
build = "1.0.2.1"
vehicles = ["Furai on vitello", "BMW i8", "vitello"]
scope = "add-ons that carry records of their donor under its names"
depends_on = ["LOA-004", "MET-006"]
affects = ["WOR-006"]
unknown = ["Whether the pointer into the unloaded file, which stays behind, has ever crashed a game; not seen here"]

[[evidence]]
kind = "game"
experiment = "E087-stock-liveries-on-our-cars.md"
runs = 20
seen = "Furai without the correction: 6 of 12 starts with one to four designs in one colour, and the masks of just these designs never asked for; pw15: the log says which records lie in another file, and that names all three black and all three right designs. With the correction 8 of 8 starts right (6 Furai, 2 i8); in four of them the game would have taken 20 to 83 entries of the other car"

[[evidence]]
kind = "code"
rva = ["0xa793a0", "0xed14d0", "0x49890", "0x5002ca0"]
says = "adding appends without looking for the name; removing gets the record but searches by name and takes the entry it hits; the look of a part asks the same list by name; a paint without any picture name counts as ready"

[[evidence]]
kind = "command"
run = 'python twins.py'
expect = '12 stock cars, 359 records; 0 pairs of them share a name'
+++
The list is the table at +0x85681b0 (number at +0x14, places at +0x18 counted from the heap at +0xab83ec0; of an entry: data +0x10, loaded +0x19, name +0x20). It holds the records of designs (kind `b07176ab`: three masks at +0x10, +0x18, +0x20) of all files that are loaded just then. The program has 93 functions of the same shape as the removal, one for each kind of record, so the rule holds for every kind; in our files only this one is shared.

Which entry is hit depends on the order in which the files were loaded, so another part of the 48 designs fails in each start.

**For producers:** the loader puts it right (`vfs-port/stage3/twins.rs`: of two entries with one name the one goes whose data is the record that is unloaded). With another loader (VISE, or files made with Vehicle Forge alone) the fault stays. `tools/twins.py SET` lists shared names, `checkcar.py` prints them. Giving the records names of their own in the add-on's file isn't enough: the parts of the donor's list ask for the old names.
