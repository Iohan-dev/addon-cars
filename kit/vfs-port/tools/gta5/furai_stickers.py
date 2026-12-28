"""Takes the race stickers off the Furai (E085): furai_stickers.py DIR OUT
DIR: folder with dyfurai.glb and dyfurai.vehicle as furai.sh builds them, stays as it is. OUT: the same two files without the stickers on body, nose and wing, for the car.
The workshop's livery (furai/parts.toml) takes its surfaces from DIR's model, so both always fit together. The labels in the engine bay and the badges stay on the car."""
import json, os, struct, sys
from pathlib import Path

CLONE = Path(os.environ.get("FORGE_CLONE") or Path(__file__).resolve().parents[2]/"build/vehicle-forge-furai"); sys.path.insert(0, str(CLONE/"compiler"))
from glb_geometry import read_geometry_source
from light_assignments import fingerprint

NAME, MATERIAL, NODES = "dyfurai", "vehicle_badges dy_stick", ("bodyshell", "nose_lid", "wing")


def main():
    src, out = map(Path, sys.argv[1:3]); data = (src/f"{NAME}.glb").read_bytes(); n, = struct.unpack_from("<I", data, 12); doc = json.loads(data[20:20+n]); project = json.loads((src/f"{NAME}.vehicle").read_text())
    light = project["config"]["lighting"]
    if light["source"] != fingerprint(*read_geometry_source(src/f"{NAME}.glb")):
        raise SystemExit("FAIL the lamp settings belong to another model: run furai.sh build first")
    named = json.dumps(project["config"]); gone = 0
    for i, node in enumerate(doc["nodes"]):
        if node.get("name") not in NODES:
            continue
        have = doc["meshes"][node["mesh"]]["primitives"]; keep = [q for q in have if doc["materials"][q["material"]]["name"] != MATERIAL]; first = next((j for j, q in enumerate(have) if q not in keep), None)
        if first is None or sum(x.get("mesh") == node["mesh"] for x in doc["nodes"]) != 1:
            raise SystemExit(f"FAIL {node['name']}: no stickers, or its mesh is used twice")
        if any(f'"{i}:{j}:' in named for j in range(first, len(have))):      # settings of lamps and hinges name surfaces by number
            raise SystemExit(f"FAIL {node['name']}: the project names a surface behind the stickers, whose number would change")
        doc["meshes"][node["mesh"]]["primitives"] = keep; gone += len(have)-len(keep)
    text = json.dumps(doc, separators=(",", ":")).encode(); text += b" "*(-len(text) % 4); rest = data[20+n:]
    out.mkdir(parents=True, exist_ok=True); (out/f"{NAME}.glb").write_bytes(struct.pack("<4sII", b"glTF", 2, 20+len(text)+len(rest))+struct.pack("<I4s", len(text), b"JSON")+text+rest)
    light["source"] = fingerprint(*read_geometry_source(out/f"{NAME}.glb")); (out/f"{NAME}.vehicle").write_text(json.dumps(project, indent=2)); print(f"{gone} surfaces with stickers taken off")


if __name__ == "__main__":
    main()
