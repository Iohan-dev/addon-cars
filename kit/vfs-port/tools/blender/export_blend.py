"""Background Blender: write the car from the saved .blend. blender -b FILE.blend -P export_blend.py -- EDIT.glb"""
import sys
import bpy

out = sys.argv[sys.argv.index("--")+1]
car = next((c for c in bpy.data.collections if c.name.startswith("Furai (goes")), None)
if not car:
    sys.exit("The collection 'Furai (goes into the game)' is missing")
bpy.ops.object.select_all(action="DESELECT") if bpy.context.object and bpy.context.object.mode == "OBJECT" else None
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", collection=car.name, export_extras=True, export_animations=False,
                          export_apply=True, use_visible=False, use_renderable=False)
print("exported", out)
