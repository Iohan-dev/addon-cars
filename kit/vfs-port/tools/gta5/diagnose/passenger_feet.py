import sys,os; sys.path[:0]=["compiler","research","studio","."]
from pathlib import Path
import numpy as np
from reference_fragment import ReferenceFragment
from damage_lattice import bind_matrices
from reference_data import reference
sk=reference("vitello_hi.zft")[1]["drawable"]["skeleton"]; names=[b["name"] for b in sk]
S=Path(os.path.expanduser("~/.cache/donors")); D=Path(os.environ["DIR"])
a,b=bind_matrices(ReferenceFragment(S/"vitello.zft")),bind_matrices(ReferenceFragment(D/"dyfurai.zft"))
for want,label in (((.381,.988,-.09),"passenger left foot"),((.488,.948,-.09),"passenger right foot"),((-.386,.807,-.09),"stock driver left foot"),((-.222,.809,-.096),"Furai driver left foot")):
    m=(a if "stock" in label or "pass" in label else b); d=np.linalg.norm(m[:,3,:3]-want,axis=1); o=d.argsort()[:5]; print(label,[(names[i],round(float(d[i])*100,1)) for i in o])
print("joints between seats and footwell, passenger side:")
for i,n in enumerate(names):
    p=b[i][3,:3]
    if any(k in n for k in ("foot","feet","pedal","gas","brake_m","clutch","knee","ik","rest","grip","hand_","pside_f")): print(f"  {n:26} parent {names[sk[i]['parent']] if sk[i]['parent'] is not None and sk[i]['parent']>=0 else '-':20} {a[i][3,:3].round(3)} -> {p.round(3)}")
