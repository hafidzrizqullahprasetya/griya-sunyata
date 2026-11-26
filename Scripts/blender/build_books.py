"""Turn the Poly Haven encyclopedia set (20 loose volumes, CC0) into three single-mesh shelf fillers:

    ~/Apps/blender-5.3/blender -b --python Scripts/blender/build_books.py

  books_row_a  the whole set standing in a row, 55 cm
  books_row_b  twelve volumes with one slumped against them, 38 cm
  books_stack  five volumes lying flat in an untidy pile
One mesh per shelf section keeps the level to a few dozen actors instead of several hundred. The volumes keep
their UVs; the materials are renamed BookCover / BookPaper so the level script can give them the textures that
were imported with the original set. Spines face -Y, origin: the left end of the row at shelf level.
"""
import math
import os
import random

_HERE = "/home/hafidzprasetya/UnrealProjects/GriyaSunyata/Scripts/blender"
exec(open(os.path.join(_HERE, "props_lib.py")).read())
SOURCE = os.path.join(os.path.dirname(os.path.dirname(_HERE)), "SourceAssets", "Models", "book_encyclopedia_set_01", "book_encyclopedia_set_01_1k.gltf")


def volumes():
    """The 20 books, each moved so that its left face is at x = 0, with plain stand-in materials."""
    bpy.ops.import_scene.gltf(filepath=SOURCE)
    cover, paper = mat("BookCover", (0.16, 0.05, 0.04), rough=0.7), mat("BookPaper", (0.55, 0.48, 0.36), rough=0.9)
    books = sorted((o for o in bpy.context.scene.objects if o.type == "MESH"), key=lambda o: o.name)
    out = []
    for obj in books:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        for i, slot in enumerate(obj.material_slots):
            slot.material = paper if "paper" in slot.material.name else cover
        xs = [v.co.x for v in obj.data.vertices]
        left, width = min(xs), max(xs) - min(xs)
        for v in obj.data.vertices:
            v.co.x -= left
        out.append((obj, width / CM))
    for o in [o for o in bpy.context.scene.objects if o.type != "MESH"]:
        bpy.data.objects.remove(o)
    return out


def copy(obj):
    """A lighter duplicate: the scanned volumes carry about 3,400 triangles each, far more than a shelf needs."""
    dup = obj.copy()
    dup.data = obj.data.copy()
    bpy.context.collection.objects.link(dup)
    dup.rotation_mode = "XYZ"                 # the glTF importer leaves objects in quaternion mode
    thin = dup.modifiers.new("Thin", "DECIMATE")
    thin.ratio = 0.14
    return dup


def row(name, books, rng, lean=None):
    """Stand the given volumes side by side; `lean` adds one more, slumped against the end of the row."""
    x, parts = 0.0, []
    for obj, width in books:
        dup = copy(obj)
        dup.location = (x * CM, rng.uniform(-0.8, 0.8) * CM, 0.0)       # pushed in to different depths
        parts.append(dup)
        x += width + rng.uniform(0.0, 0.25)
    if lean:
        obj, width = lean
        dup = copy(obj)
        angle = math.radians(17.0)
        dup.rotation_euler = (0.0, -angle, 0.0)                         # top toward the row
        dup.location = ((x + 23.7 * math.sin(angle) + 0.4) * CM, 0.0, 0.0)
        parts.append(dup)
    return join(name, parts)


def stack(name, books, rng):
    z, parts = 0.0, []
    for obj, width in books:
        dup = copy(obj)
        dup.rotation_euler = (0.0, math.radians(90.0), math.radians(rng.uniform(-9.0, 9.0)))      # on its side, spine still to -Y
        dup.location = (rng.uniform(-1.0, 1.0) * CM, rng.uniform(-1.0, 1.0) * CM, (z + width) * CM)
        parts.append(dup)
        z += width
    return join(name, parts)


def main():
    reset()
    books = volumes()
    rng = random.Random(1928)
    made = [row("books_row_a", books, rng),
            row("books_row_b", rng.sample(books, 12), rng, lean=books[13]),
            stack("books_stack", rng.sample(books, 5), rng)]
    for obj, _ in books:
        bpy.data.objects.remove(obj)
    for obj in made:
        lo, hi = size_cm(obj)
        print(f"{obj.name}: min {lo} max {hi} cm, {sum(len(p.vertices) - 2 for p in obj.data.polygons)} tris, materials {[m.name for m in obj.data.materials]}")
        print("  ->", export(obj))


if __name__ == "__main__":
    main()
