"""Small modelling helpers for the Griya Sunyata props. Run inside Blender.

All sizes and positions are in centimetres (the unit used in the Unreal level script);
they are converted to Blender metres here. Blender +Z is up.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

CM = 0.01
EXPORT_DIR = "/home/hafidzprasetya/UnrealProjects/GriyaSunyata/SourceAssets/Models/custom"


def reset():
    """Empty the scene and drop unused data, so every build starts clean."""
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.materials):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


def mat(name, color, rough=0.6, metal=0.0, emission=None, strength=1.0):
    """Flat PBR material. The name is what the Unreal script matches to swap in a textured one."""
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = strength
    return m


def _finish(obj, material, bevel):
    if material:
        obj.data.materials.append(material)
    if bevel:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel * CM
        mod.segments = 2
        mod.limit_method = "ANGLE"
    for poly in obj.data.polygons:
        poly.use_smooth = False
    return obj


def box(name, size, loc, material=None, bevel=0.25, rot=(0.0, 0.0, 0.0)):
    """Box of size (x, y, z) cm centred on loc cm. rot is XYZ Euler in degrees."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size) * CM, verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = Vector(loc) * CM
    obj.rotation_euler = [math.radians(a) for a in rot]
    return _finish(obj, material, bevel)


def cyl(name, radius, depth, loc, material=None, axis="Z", verts=24, bevel=0.15, radius2=None):
    """Cylinder (or cone frustum when radius2 is given) along an axis, sizes in cm."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=radius * CM,
                          radius2=(radius2 if radius2 is not None else radius) * CM, depth=depth * CM)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = Vector(loc) * CM
    if axis == "X":
        obj.rotation_euler = (0.0, math.radians(90.0), 0.0)
    elif axis == "Y":
        obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    obj = _finish(obj, material, bevel)
    for poly in obj.data.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    return obj


def sphere(name, radius, loc, material=None, scale=(1.0, 1.0, 1.0)):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=radius * CM)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = Vector(loc) * CM
    obj.scale = scale
    if material:
        obj.data.materials.append(material)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def torus(name, major, minor, loc, material=None, axis="Z"):
    """Ring, sizes in cm. axis is the direction the hole points along."""
    bpy.ops.mesh.primitive_torus_add(major_radius=major * CM, minor_radius=minor * CM, major_segments=20, minor_segments=8,
                                     location=Vector(loc) * CM)
    obj = bpy.context.object
    obj.name = name
    if axis == "X":
        obj.rotation_euler = (0.0, math.radians(90.0), 0.0)
    elif axis == "Y":
        obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    if material:
        obj.data.materials.append(material)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def join(name, parts, origin=(0.0, 0.0, 0.0)):
    """Apply modifiers and transforms, merge the parts into one object, put its origin at `origin` cm."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(parts) > 1:
        bpy.ops.object.join()
    result = bpy.context.view_layer.objects.active
    result.name = name
    result.data.name = name
    shift = Vector(origin) * CM
    result.data.transform(Matrix.Translation(-shift))
    result.location = shift
    return result


def size_cm(obj):
    """World bounding box of an object as (min, max) in cm, for checking against the level script."""
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))) / CM
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))) / CM
    return tuple(round(v, 1) for v in lo), tuple(round(v, 1) for v in hi)


def export(obj, filename=None):
    """Write one object as .glb with its origin at the world origin, so Unreal gets the pivot we chose."""
    import os

    os.makedirs(EXPORT_DIR, exist_ok=True)
    path = os.path.join(EXPORT_DIR, (filename or obj.name) + ".glb")
    keep = obj.location.copy()
    obj.location = (0.0, 0.0, 0.0)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True)
    obj.location = keep
    return path
