"""Convert one GTA V model with Forge's importer and save an editable project."""
import json, sys, os; from pathlib import Path
sys.path[:0]=["studio","compiler","research","."]
from gta5_archive import discover
import gta5_convert as g
files = discover(Path(sys.argv[1])); models = [k for k in files if k.endswith(".yft") and not k.endswith("_hi.yft")]
if len(sys.argv) < 4:                                       # only list what is there
    print("\n".join(Path(k).stem for k in models) or "no car model in it"); sys.exit()
key, out = next((k for k in models if sys.argv[2] in (k, Path(k).stem)), sys.argv[2]), Path(sys.argv[3])
glb = out/(Path(key).stem+".glb")
info = g.convert(files, key, glb)
(out/"convert-info.json").write_text(json.dumps(info, indent=2, default=str))
p = g.make_project(glb, info)
(out/(Path(key).stem+".vehicle")).write_text(json.dumps(p, indent=2)+"\n")
print("glb", glb, glb.stat().st_size, "bytes")
print(json.dumps({k:p[k] for k in ("model","name","manufacturer","category","template")}))
print("config keys", sorted(p["config"]), "fit", p["fit"])
