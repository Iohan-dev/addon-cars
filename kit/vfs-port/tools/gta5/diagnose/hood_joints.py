import sys,os; sys.path[:0]=["compiler","research","studio","."]
from pathlib import Path
import numpy as np
from reference_fragment import ReferenceFragment
from damage_lattice import bind_matrices
from reference_data import reference
names=[b["name"] for b in reference("vitello_hi.zft")[1]["drawable"]["skeleton"]]
S=Path(os.path.expanduser("~/.cache/donors")); D=Path(os.environ["DIR"])
a,b=bind_matrices(ReferenceFragment(S/"vitello.zft")),bind_matrices(ReferenceFragment(D/"dyfurai.zft"))
par=[x["parent"] for x in reference("vitello_hi.zft")[1]["drawable"]["skeleton"]]
print("joints with hood/engine/boot in the name or under bonnet/boot; place stock -> furai, axes changed?")
def under(i,root):
    while i is not None and i>=0:
        if names[i]==root: return True
        i=par[i]
    return False
for i,n in enumerate(names):
    if any(k in n for k in ("bonnet","hood","boot","engine","trunk","lid","handle","grip","cargo","prompt","interact","attach")) or under(i,"bonnet"):
        d=a[i][:3,:3]@b[i][:3,:3].T; ang=np.degrees(np.arccos(np.clip((np.trace(d)-1)/2,-1,1)))
        print(f"{i:3} {n:26} parent {names[par[i]] if par[i] is not None and par[i]>=0 else '-':18} {a[i][3,:3].round(2)} -> {b[i][3,:3].round(2)} moved {100*np.linalg.norm(a[i][3,:3]-b[i][3,:3]):.0f} cm turned {ang:.0f}")
