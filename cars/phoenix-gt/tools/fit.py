"""Compare the closed GT mesh envelopes with an optional read-only audit CSV."""
import csv
from pathlib import Path
import sys

import numpy as np

from identity import ROOT, CAR, key
from render import load


def envelope(path):
    doc,tri,_=load(path)
    if doc.get("animations") or doc["scenes"][0]["extras"]["model"]!=CAR["model"]:
        raise ValueError("Expected a closed GT model")
    # load() returns forward, left, up. Game bounds use lateral, longitudinal, up.
    return np.ptp(tri,axis=(0,1))[[1,0,2]]


def observations(path):
    refs={CAR["stock_reference"],CAR["model"],CAR["listing"]["comparison"]}
    observed={}
    with path.open(newline="") as stream:
        rows=csv.DictReader(stream)
        if rows.fieldnames!=["model","id","status","bounds","span_x","span_y","span_z"]:
            raise ValueError("Use a report from audit 0.2.0 with dimension columns")
        for row in rows:
            name=row["model"]
            if name not in refs:
                continue
            if name in observed or int(row["id"],16)!=key(name):
                raise ValueError("Duplicate or mismatched reference identity")
            state=row["bounds"]
            values=[row[k] for k in ("span_x","span_y","span_z")]
            if state=="measured":
                sizes=np.array(values,dtype=float)
                if (row["status"]!="vehicle" or not np.isfinite(sizes).all()
                        or np.any(sizes<=.01) or np.any(sizes>30)):
                    raise ValueError("Invalid model measurement")
                observed[name]=sizes
            elif state in ("invalid","unknown","unloaded","skipped") and values==["","",""]:
                observed[name]=state
            else:
                raise ValueError("Inconsistent measurement state")
    if observed.keys()!=refs:
        raise ValueError("Report is missing a reference row")
    return observed


def summary(path=None):
    meshes={v:envelope(ROOT/"art"/f"{v}.glb") for v in ("factory","club")}
    def fmt(a):
        return "  ".join(f"{v: .3f}" for v in a)
    print("Lateral  longitudinal  vertical spans in metres")
    for variant,sizes in meshes.items():
        print(variant,fmt(sizes))
    if path:
        for name,sizes in observations(path).items():
            if isinstance(sizes,str):
                print(name,sizes)
                continue
            print(name,fmt(sizes))
            for variant,source in meshes.items():
                print(f"  {variant} mesh minus {name} bounds",fmt(source-sizes))


if __name__=="__main__":
    if len(sys.argv)>2:
        sys.exit("usage: fit.py [audit.csv]")
    summary(Path(sys.argv[1]) if len(sys.argv)==2 else None)
