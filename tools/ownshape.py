"""Test only: gives the model of an add-on's own workshop part another shape: as wide as FACTOR times before.
  ownshape.py FROM TO PART FACTOR     PART as in sdk_addons (its three files PART.zft, PART_mid.zft, PART_hi.zft)
A mesh keeps its vertices as steps from an origin; origin and step size stand in front of them. Only these two numbers change, for the axis
across the car, so every vertex moves towards the middle and stays inside the boxes the file already has.
Run partboxes.py after it: each group of triangles has a sphere, which this tool leaves where it was (MES-004)."""
import hashlib, json, os, shutil, struct, sys
from pathlib import Path
import numpy as np
import anatomy, bytemap
from checkcar import sections
from position_buffer import AXES, decode_positions

source, target, part, factor = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], float(sys.argv[4])
if target.exists():
    raise SystemExit(f"{target} exists")
shutil.copytree(source, target, copy_function=lambda a, b: os.system(f"cp --reflink=auto '{a}' '{b}'"))
index = json.loads((target/"index.json").read_text())
for tier in ("", "_mid", "_hi"):
    path = target/"sdk_addons"/f"{part}{tier}.zft"; _, v, g = sections(path); m = bytemap.Map(part+tier, v, g); data = bytearray(path.read_bytes()); start = 16+len(v)
    if data[16:start] != v or data[start:start+len(g)] != g:
        raise SystemExit(f"{path.name}: sections are not stored one after the other")
    done = {}
    for _, rows in anatomy.models(m):
        for count, _, _, (at, size) in rows:
            if at in done:
                continue
            before = np.ptp(decode_positions(g, at, size, count)[:, 0]); axis = struct.unpack_from("<I", g, at+96+12)[0]; i = AXES[axis].index(0)
            for o in (at+96+4*i, at+96+16+4*i):
                struct.pack_into("<f", data, start+o, struct.unpack_from("<f", data, start+o)[0]*factor)
            done[at] = before, np.ptp(decode_positions(bytes(data[start:]), at, size, count)[:, 0])
    print(f"{path.name}: {len(done)} meshes, width {max(a for a, _ in done.values()):.3f} -> {max(b for _, b in done.values()):.3f} m")
    path.unlink(); path.write_bytes(data); index["stagedFiles"][f"sdk_addons/{path.name}"] = hashlib.sha256(data).hexdigest()
(target/"index.json").write_text(json.dumps(index, indent=2))
