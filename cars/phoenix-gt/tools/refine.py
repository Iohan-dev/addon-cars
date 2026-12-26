"""Refine a generated Model in Blender: bevelled boxes, soft cushions, smooth normals.

Blender runs headless on a copy of the triangles; results are cached by input hash in
build/refine, so tests and repeat exports need no Blender once a cache entry exists.
"""
import hashlib
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from geometry import Model, corner_normals
from identity import ROOT

SCRIPT = Path(__file__).with_name("blender_refine.py")
CACHE = ROOT/"build"/"refine"


def blender():
    exe = os.environ.get("BLENDER") or shutil.which("blender")
    if not exe:
        raise RuntimeError("Blender is needed to refine the GT (set BLENDER or install it)")
    return exe


def refine(model):
    groups = [(part, mat) for part in model.faces for mat in model.faces[part]]
    arrays = {}
    for i, (part, mat) in enumerate(groups):
        arrays[f"g{i}_tri"] = np.asarray(model.faces[part][mat], dtype=float)
        arrays[f"g{i}_tag"] = np.asarray(model.tags[part][mat], dtype=float)
    digest = hashlib.sha256(SCRIPT.read_bytes())
    for k in sorted(arrays):
        digest.update(k.encode())
        digest.update(np.ascontiguousarray(arrays[k]).tobytes())
    cached = CACHE/f"{digest.hexdigest()[:32]}.npz"
    if not cached.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/"in.npz", Path(tmp)/"out.npz"
            np.savez(src, **arrays)
            run = subprocess.run([blender(), "-b", "--factory-startup", "--python-exit-code", "1",
                                  "--python", str(SCRIPT), "--", str(src), str(dst)],
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if run.returncode or not dst.exists():
                raise RuntimeError("Blender refine failed:\n" + run.stdout[-3000:])
            shutil.copyfile(dst, cached)
    done = np.load(cached)
    out = Model()
    out.materials = model.materials
    out.pivots = model.pivots
    for i, (part, mat) in enumerate(groups):
        tri, tag = arrays[f"g{i}_tri"], arrays[f"g{i}_tag"]
        merged = np.concatenate([tri[tag == 0], done[f"g{i}_tri"]])
        keep = np.linalg.norm(np.cross(merged[:,1]-merged[:,0], merged[:,2]-merged[:,0]), axis=1) > 1e-10
        merged = merged[keep]
        out.faces[part][mat] = list(merged)
        out.tags[part][mat] = [0.]*len(merged)
        out.normals[(part, mat)] = corner_normals(merged)
    return out
