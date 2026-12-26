"""Create editable Vehicle Forge projects and optionally round-trip source archives."""
import argparse
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
from cabin import COLUMN, CUSHION, HUB
from identity import CAR, ROOT, key
from render import load

LIFT = CAR["cabin"]["seat_anchor_lift"]
PANELS = ("door_left", "door_right", "hood", "trunk")
HUBS = {"lf":"wheel_front_left", "rf":"wheel_front_right",
        "lr":"wheel_rear_left", "rr":"wheel_rear_right"}


def oriented(point):
    x,y,z=point
    return [-y,z,-x]


def native_parts(preset):
    """Native part per material; graphite keeps its black mirror caps."""
    parts = dict(CAR.get("native_parts", {}))
    if preset == "graphite" and "mirror_caps" in parts:
        parts["mirror_caps"] = parts["dark"]
    return parts


def project_data(preset):
    path = ROOT/"art"/f"{preset}.glb"
    doc, _, _ = load(path)
    info = doc["scenes"][0]["extras"]
    if info["options"] != CAR[preset] or info["model"] != CAR["model"]:
        raise ValueError(f"Rebuild {path.name} before generating the project")
    # Mirror caps and engine enamel stay out of the body paint role so the
    # graphite preset's black caps and the red engine survive a respray.
    materials = {"paint":"metallic_paint", "accent":"accent", "rubber":"rubber",
                 "bright":"chrome", "upholstery":"interior", "bronze":"metal", "lens":"glass",
                 "steel":"metal", "dark":"matte", "glass":"glass", "plate":"matte",
                 "engine_enamel":"accent", "mirror_caps":"accent",
                 "pinstripe":"accent", "stripe":"matte"}
    # Lamps stay automatic: Forge skips overridden materials when it moves
    # tail emitters off the donor tail joints, which leaves the lenses dark.
    roles = {m["name"]: materials[m["name"]] for m in doc["materials"]
             if not any(m["emissiveFactor"])}
    # Our +Z nose, +X left becomes -Z nose, -X left in Studio.
    # Native wheels: the game's own Phoenix wheels and tyres (and brake scale) on our hubs;
    # the GT's wheel meshes only mark the hub positions.
    config = dict(orientation=[0,1,0,0], import_mode="manual", uniform_fit=True,
                  wheel_source="native", material_overrides=roles,
                  apply_seat_anchors=True, steering_target=oriented(HUB),
                  steering_normal=oriented(-COLUMN),
                  seat_preview={side:dict(position=oriented(CUSHION*[1,d,1]+[0,0,LIFT]),
                                          yaw=0,confidence="Cushion center, trial fit")
                                for side,d in (("left",1),("right",-1))},
                  wheels={k:dict(node=v,point=[0,0,0]) for k,v in HUBS.items()},
                  panels={p:[dict(node=p)] for p in PANELS})
    return dict(schema=1,source=path.name,model=CAR["model"],modelYear=str(CAR["year"]),
                manufacturer=CAR["make"],name=CAR["name"]+" "+CAR["trim"],
                modelName=CAR["name"],variant=CAR["trim"],category=CAR["class"].title(),
                version=CAR["package_version"],template=CAR["stock_reference"],
                author="",license="Private project. Redistribution rights unspecified.",
                description=f"Original {preset.title()} design study. Source only.",
                config=config, fit=dict(private_handling_info=True,handling_overrides=CAR["handling"],
                         native_parts=native_parts(preset)))


def check_archive(project, path):
    from complex_drawable import scene_nodes
    from panels import assignments
    from glb_geometry import primitive_streams
    from vehicle_lighting import detect, joint_name
    from seat_group import steering_component, steering_instance
    p = project.load(project.unpack(path))
    rows = project.validate(p, source_only=True)
    cfg = p["config"]
    if int(project.model_hash(p["model"]),16) != key(CAR["model"]):
        raise ValueError("Studio changed the model ID")
    source = Path(p["source"])
    if source.read_bytes() != path.with_suffix(".glb").read_bytes():
        raise ValueError("Round-trip geometry mismatch")
    doc, blob = project.read_geometry_source(source)
    instances, hubs = scene_nodes(doc, cfg)
    for corner in HUBS:
        expected = [(1 if corner[0]=="r" else -1)*CAR["body"]["track"]/2,
                    CAR["body"]["wheel_radius"],
                    (1 if corner[1]=="r" else -1)*CAR["body"]["wheelbase"]/2]
        np.testing.assert_allclose(hubs[corner],expected,atol=1e-6)
    panels = assignments(doc, cfg, instances)
    if set(panels.values()) != set(PANELS):
        raise ValueError("Missing moving panel")
    steering=steering_instance(doc,cfg)
    if steering is None or doc["nodes"][steering[0]]["name"]!="steering_wheel":
        raise ValueError("Expected an independent steering wheel")
    pts=steering_component(doc,blob,cfg)
    center=np.asarray(cfg["steering_target"])
    rim=pts[np.linalg.norm(pts[:,:2]-center[:2],axis=1)>.17]
    np.testing.assert_allclose((rim.min(0)+rim.max(0))/2,center,atol=1e-6)
    np.testing.assert_allclose([s["position"] for s in cfg["seat_preview"].values()],
                               [oriented(CUSHION+[0,0,LIFT]),oriented(CUSHION*[1,-1,1]+[0,0,LIFT])])
    fit=project.effective_fit(p)
    if not fit.get("private_handling_info") or fit.get("handling_overrides",{})!=CAR["handling"]:
        raise ValueError("Handling must stay local to the GT")
    for mesh in doc["meshes"]:
        for primitive in mesh["primitives"]:
            primitive_streams(doc,blob,primitive)
    lamps = detect(doc,blob,cfg)
    expected = {kind+"_"+side for kind in ("headlight","headlight_hi","taillight",
                "brakelight","reversinglight") for side in ("l","r")}
    expected.update("indicator_"+corner for corner in HUBS)
    if (len(lamps)!=14 or {joint_name(lamp) for lamp in lamps.values()}!=expected
            or sum(r["role"]=="light" for r in rows)!=14):
        raise ValueError("Review lighting assignments")
    print(path.name, "passed source validation,", len(hubs), "hubs,", len(panels),
          "panel surfaces,", len(rows), "materials,",len(lamps),"lamp joints")


def generate(forge_root=None):
    with TemporaryDirectory() as temp:
        if forge_root:
            # Only use a trusted Studio checkout. Keep settings and library temporary.
            os.environ["LOCALAPPDATA"] = temp
            (Path(temp)/"VehicleForge"/"Projects").mkdir(parents=True)
            sys.path[:0] = [str(forge_root/"studio"),str(forge_root)]
            import project
        for preset in CAR["presets"]:
            path = ROOT/"art"/f"{preset}.vehicle"
            data = project_data(preset)
            path.write_text(json.dumps(data,indent=2)+"\n")
            if forge_root:
                p = project.load(path)
                p["source"] = str(path.parent/p["source"])
                archive = path.with_suffix(".vadd")
                project.export(p,archive)
                check_archive(project,archive)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--studio",type=Path,help="Trusted local Vehicle Forge checkout for .vadd export")
    root=cli.parse_args().studio
    generate(root.resolve() if root else None)
