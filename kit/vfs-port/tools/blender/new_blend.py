"""Background Blender: make the editable car. blender -b --factory-startup -P new_blend.py -- EDIT.glb OUT.blend PROJECT.json"""
import json, sys
import bpy
from math import pi

glb, out, project = sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Furai"
car = bpy.data.collections.new("Furai (goes into the game)")
guide = bpy.data.collections.new("Guides (not exported)")
for c in (car, guide):
    scene.collection.children.link(c)
bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[car.name]
bpy.ops.import_scene.gltf(filepath=glb)
MARKS = ("seat_dside_f", "seat_pside_f", "pedal_brake", "pedal_gas")
for o in list(bpy.data.objects):
    for c in list(o.users_collection):
        c.objects.unlink(o)
    car.objects.link(o)
    if o.type == "EMPTY":
        o.empty_display_type = "SPHERE"
        o.empty_display_size = .05
        o.show_name = o.show_in_front = o.name in MARKS
        o.hide_set(o.name not in MARKS)
    if o.type == "MESH" and any(m and "vehglass" in m.name for m in o.data.materials):
        o.show_transparent = True
# The game's tyres where it puts them: radius and width per axle in metres, over the fit's 0.976 scale.
for corner, w in json.load(open(project))["config"]["wheels"].items():
    x, y, z = w["point"]
    radius, width = (.331, .255) if corner[1] == "f" else (.360, .335)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius/.976, depth=width/.976, location=(x, -z, y), rotation=(0, pi/2, 0))
    o = bpy.context.object
    o.name = "tyre_"+corner
    o.display_type = "WIRE"
    o.hide_select = True
    for c in list(o.users_collection):
        c.objects.unlink(o)
    guide.objects.link(o)
bpy.ops.object.select_all(action="DESELECT")
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces[0]
            space.shading.type = "MATERIAL"
            space.clip_start = .01
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print("saved", out)
