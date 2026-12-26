+++
claim = "The car is drawn with the inverse bind matrices of the base file, also close up where the mesh comes from _hi. The local matrices of the base file have no visible effect on a parked car or its lids."
system = "skeleton"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["ANA-004", "MES-002"]
affects = []
unknown = ["What reads the local matrices", "Whether the skeletons of _mid and _hi are used at all"]

[[evidence]]
kind = "game"
experiment = "E006-seam.md"
runs = 2
+++
With the inverse bind matrices of the base file torn after joint 167, the parts on later joints vanished or were stretched, in views where the detailed mesh is shown. The same damage to the local matrices changed nothing.

For a producer: the skeleton that counts is the one of the base file. If the three files disagree, the mesh of _hi is moved by the base file's joints.
