+++
claim = "A sedan, SUV, pickup, van, motorcycle and truck use the same model file format as the seven cars. All 18 files are walked without unexplained bytes, and every anatomy rule holds."
system = "types"
level = "consistent"
build = "1.0.2.1"
vehicles = ["asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["ANA-001", "ANA-002", "ANA-004", "COL-003"]
affects = ["TYP-002", "TYP-004"]
unknown = []

[[evidence]]
kind = "command"
run = 'python bytemap.py --types'
expect = '(?s)\A(?:[^\n]*unknown 0 \(0\.000%\)[^\n]*\n){18}\Z'

[[evidence]]
kind = "command"
run = 'python bytemap.py --rebuild sanchez mule granger3600lx'
expect = '(?s)(?:[^\n]*reads the same: True; put back: byte-identical\n){3}'

[[evidence]]
kind = "command"
run = 'python anatomy.py boxes --types'
expect = '(?s)\A(?:[^\n]*ranges fit the models: True[^\n]*0\.00 mm outside them\n){18}\Z'

[[evidence]]
kind = "command"
run = 'python anatomy.py children --types'
expect = 'mule: 103 of 103 parts found by the hash of their shape'
+++
The only new record is the stored pose at root slot 0x90 (TYP-002). One rule became sharper: in the stock file `mule_mid` the seam (ANA-004) lies between the head `{6, name hash}` of a texture reference and its entry, so the game does not read across the two halves.

Other vehicles are copied with `copymodels.py MODEL...` (model files), `rtcopy.py MODEL...` (ray tracing) and `donorfacts.py OUT.json MODEL...` (metadata places and counts); any of the 327 stock vehicles works the same way.
