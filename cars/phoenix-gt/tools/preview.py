"""Studio preview renders of a GT GLB in Blender (Cycles, CPU). No game files.

    blender -b --factory-startup --python tools/preview.py -- art/factory.glb out_dir [samples]

Writes front34.png, rear34.png, side.png and cockpit.png. Review aid only.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
src, out = Path(args[0]).resolve(), Path(args[1]).resolve()
samples = int(args[2]) if len(args) > 2 else 48
out.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src))
scene = bpy.context.scene
meshes = [o for o in scene.objects if o.type == "MESH"]
lo = Vector([min((o.matrix_world @ Vector(c))[i] for o in meshes for c in o.bound_box) for i in range(3)])
hi = Vector([max((o.matrix_world @ Vector(c))[i] for o in meshes for c in o.bound_box) for i in range(3)])
mid = (lo + hi) / 2
# The GLB's forward axis becomes Blender -Y or +Y; the longest horizontal span is the length.
along_x = (hi.x - lo.x) > (hi.y - lo.y)

floor = bpy.data.meshes.new("floor")
floor.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
ground = bpy.data.objects.new("floor", floor)
ground.location.z = lo.z
mat = bpy.data.materials.new("floor")
mat.use_nodes = True
mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.32, .32, .31, 1)
mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .8
floor.materials.append(mat)
scene.collection.objects.link(ground)

world = bpy.data.worlds.new("sky")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
sky = world.node_tree.nodes.new("ShaderNodeTexSky")
world.node_tree.links.new(sky.outputs[0], bg.inputs[0])
bg.inputs[1].default_value = .35
scene.world = world
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3.2
sun.data.angle = math.radians(4)
sun.rotation_euler = (math.radians(48), 0, math.radians(35))
scene.collection.objects.link(sun)

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = samples
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.view_settings.view_transform = "AgX"

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam


def shoot(name, offset, target=None, lens=50):
    # offset in car terms: forward, left, up (metres from the car centre).
    f, l, u = offset
    fwd = Vector((1, 0, 0)) if along_x else Vector((0, -1, 0))
    left = Vector((0, 1, 0)) if along_x else Vector((1, 0, 0))
    cam.location = mid + fwd * f + left * l + Vector((0, 0, u))
    aim = target if target is not None else mid
    cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.filepath = str(out / f"{name}.png")
    bpy.ops.render.render(write_still=True)


# Sign of "forward" is checked against the car: the hood side has the headlamps (+forward).
shoot("front34", (5.2, 4.2, 1.2))
shoot("rear34", (-5.2, 4.0, 1.4))
shoot("side", (0, 7.5, .4), lens=45)
shoot("cockpit", (-.15, 1.75, .42), target=mid + Vector((0.12, 0, 0.05)) + Vector((0, 0, 0)), lens=22)
