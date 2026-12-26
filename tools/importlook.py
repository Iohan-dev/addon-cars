"""Run by importcar.py inside Blender, without network: turns somebody's model into source.glb and takes pictures of a .glb.
  blender -b --factory-startup --disable-autoexec -P importlook.py -- convert SOURCE OUT.glb
  blender -b --factory-startup --disable-autoexec -P importlook.py -- pictures IN.glb FOLDER"""
import math, sys
from pathlib import Path
import bpy
from mathutils import Vector

what, src, out = sys.argv[sys.argv.index("--")+1:]; src, out = Path(src), Path(out)
kind = src.suffix.lower()
if kind == ".blend":
    bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False, use_scripts=False)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    {".glb": lambda f: bpy.ops.import_scene.gltf(filepath=f), ".gltf": lambda f: bpy.ops.import_scene.gltf(filepath=f), ".fbx": lambda f: bpy.ops.import_scene.fbx(filepath=f),
     ".obj": lambda f: bpy.ops.wm.obj_import(filepath=f)}[kind](str(src))
scene = bpy.context.scene

if what == "convert":
    for o in scene.objects:
        o.hide_set(False); o.hide_viewport = False
    keep = [o for o in scene.objects if o.type in ("MESH", "EMPTY", "CURVE", "SURFACE", "FONT")]
    for o in list(scene.objects):
        if o not in keep:
            bpy.data.objects.remove(o)
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", export_apply=True, export_animations=False, export_yup=True, use_active_scene=True, export_extras=True)
else:
    for m in bpy.data.materials:                            # the plain view shows a material's own colour
        n = m.node_tree and next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if n:
            c, glow = n.inputs["Base Color"].default_value, n.inputs["Emission Color"].default_value; lit = n.inputs["Emission Strength"].default_value > 0 and max(glow[:3]) > 0
            m.diffuse_color = [*(glow if lit else c)[:3], 1]
    meshes = [o for o in scene.objects if o.type == "MESH" and len(o.data.vertices)]
    corners = [o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
    lo, hi = (Vector([f(c[i] for c in corners) for i in range(3)]) for f in (min, max)); mid, size = (lo+hi)/2, (hi-lo).length
    scene.render.engine = "BLENDER_WORKBENCH"; s = scene.display.shading; s.light, s.color_type, s.show_cavity, s.show_backface_culling = "STUDIO", "TEXTURE", True, False
    scene.render.resolution_x, scene.render.resolution_y = 960, 600; scene.render.image_settings.file_format = "PNG"
    for m in bpy.data.materials:          # the game's own surfaces have no colour in the file: show what they look like
        k = {"p9": (.01, .01, .01), "p11": (.7, .7, .75), "p23": (.45, .45, .47), "p30": (.015, .015, .015), "p31": (.25, .25, .27), "p44": (.03, .03, .03), "p0": (.1, .22, .5)}.get(m.name.split()[0] if m.name.split() else "")
        if k:
            m.diffuse_color = (*k, 1)
    cam = bpy.data.objects.new("look", bpy.data.cameras.new("look")); scene.collection.objects.link(cam); scene.camera = cam
    cam.data.type = "ORTHO"; cam.data.clip_end = 100*size; cam.data.clip_start = size/1000
    out.mkdir(parents=True, exist_ok=True)
    span = hi-lo
    # name: from where, picture's width in metres. Front is what lies towards +Y in Blender, right what lies towards +X.
    for name, d, w in (("front", (0, 1, 0), span.x), ("rear", (0, -1, 0), span.x), ("left", (-1, 0, 0), span.y), ("right", (1, 0, 0), span.y), ("top", (0, -.0001, 1), span.y), ("corner", (-1, 1.3, .7), span.length*.8)):
        d = Vector(d).normalized(); cam.location = mid+d*size*2; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        if name == "top":
            cam.rotation_euler = (0, 0, math.pi/2)
        cam.data.ortho_scale = max(w, span.z*1.6)*1.08; scene.render.filepath = str(out/f"{name}.png"); bpy.ops.render.render(write_still=True)
print("importlook done")
