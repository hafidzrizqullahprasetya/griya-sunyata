"""Render the inventory icons from the item models. Run headless:

    ~/Apps/blender-5.3/blender -b --python Scripts/blender/render_icons.py

Each icon is the real prop (the .glb the game uses), seen from above at an angle, on a transparent
background, 256 x 256. Output: SourceAssets/UI/Icons/icon_<name>.png
"""
import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS = os.path.join(ROOT, "SourceAssets", "Models", "custom")
OUT = os.path.join(ROOT, "SourceAssets", "UI", "Icons")
ITEMS = ("key", "battery", "torch", "fuse")
SIZE = 256


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_scene():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.render.resolution_x = SIZE
    scene.render.resolution_y = SIZE
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    world = bpy.data.worlds.new("IconWorld")
    world.use_nodes = True
    background = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    background.inputs["Color"].default_value = (1.0, 0.86, 0.68, 1.0)   # lantern-warm fill
    background.inputs["Strength"].default_value = 0.55
    scene.world = world

    sun = bpy.data.lights.new("Key", "SUN")
    sun.energy = 3.2
    sun.angle = math.radians(12.0)
    sun_obj = bpy.data.objects.new("Key", sun)
    sun_obj.rotation_euler = (math.radians(38.0), 0.0, math.radians(-35.0))
    scene.collection.objects.link(sun_obj)

    cam = bpy.data.cameras.new("IconCam")
    cam.type = "ORTHO"
    cam_obj = bpy.data.objects.new("IconCam", cam)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return cam_obj


def frame(cam_obj, objects):
    points = [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]
    lo = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
    hi = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
    centre = (lo + hi) / 2.0
    radius = (hi - lo).length / 2.0
    # Looking down at 50 degrees, turned so a long object runs corner to corner of the square.
    direction = Vector((math.cos(math.radians(50.0)) * math.sin(math.radians(-45.0)),
                        -math.cos(math.radians(50.0)) * math.cos(math.radians(-45.0)),
                        math.sin(math.radians(50.0))))
    cam_obj.location = centre + direction * (radius * 6.0)
    cam_obj.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.ortho_scale = radius * 2.15
    cam_obj.data.clip_end = radius * 20.0


def main():
    os.makedirs(OUT, exist_ok=True)
    for name in ITEMS:
        clear()
        cam_obj = setup_scene()
        bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, name + ".glb"))
        meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        bpy.context.view_layer.update()
        frame(cam_obj, meshes)
        bpy.context.scene.render.filepath = os.path.join(OUT, f"icon_{name}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", bpy.context.scene.render.filepath)


main()
