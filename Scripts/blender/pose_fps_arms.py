"""Pose the downloaded "FPS Arms" (HuskySkullz, CC BY 4.0, see SourceAssets/Models/fps_arms_huskyskull/LICENSE.md)
into the two hands the game needs, and export them as static meshes. Run headless:

    ~/Apps/blender-5.3/blender -b --python Scripts/blender/pose_fps_arms.py -- [roll=<deg>] [preview]

  hand_torch  the left forearm and hand round the torch of build_hands.torch(). The fingers are closed joint by
              joint until each segment touches the torch, so the grip neither floats nor cuts into it.
              Origin: the centre of the lens; the beam points along Unreal +X. `roll` turns the hand about the beam.
  hand_right  the right hand, fingers loosely curled, with a hand's length of sleeve. Laid out in the frame of the
              mannequin's hand_r bone (fingers -X, palm +Y, thumb +Z in Unreal), origin at the wrist.

The source rig stands in a T-pose with both palms up (+Z), fingers along +-X, thumbs toward +Y, and is about
1.5 times life size; SCALE brings it to an adult's hand.
"""
import math
import os
import sys

_HERE = "/home/hafidzprasetya/UnrealProjects/GriyaSunyata/Scripts/blender"
exec(open(os.path.join(_HERE, "props_lib.py")).read())
ROOT = os.path.dirname(os.path.dirname(_HERE))
SOURCE = os.path.join(ROOT, "SourceAssets", "Models", "fps_arms_huskyskull", "download", "fps_arms.glb")
SCALE = 0.64
FINGERS = ("Index", "Middle", "Ring", "Pinky")
FINGER_R = 1.15            # half the thickness of a finger of the source model, cm
TORCH_R = 1.9 / SCALE      # the torch body radius, in the source model's size
TILT = 0.85                # how far the torch leans along the palm: the beam leaves past the thumb, the tail by the heel
SEAT = 0.9                 # where the torch crosses the middle finger's line, as a share of the palm length from the wrist


def load():
    bpy.ops.import_scene.gltf(filepath=SOURCE)
    for obj in list(bpy.context.scene.objects):
        if obj.type == "MESH" and obj.parent is None:            # a stray sphere in the download
            bpy.data.objects.remove(obj, do_unlink=True)
    arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    return arm, meshes


def bone(arm, prefix):
    return next(pb for pb in arm.pose.bones if pb.name.startswith(prefix + "_"))


def head(arm, pb):
    return arm.matrix_world @ pb.head


def tail(arm, pb):
    return arm.matrix_world @ pb.tail


def end_of(arm, pb):
    """Where this segment ends: its child's head, or its own tail for the last one."""
    kids = [c for c in pb.children if not c.name.split("_")[0].endswith("end")]
    return head(arm, kids[0]) if kids else tail(arm, pb)


def dist_to_axis(p, c, a):
    v = p - c
    return (v - a * v.dot(a)).length


def curl(arm, pb, toward, stop, step=2.0, limit=105.0):
    """Turn pb about the local axis that brings its end toward `toward` until stop(end) is true."""
    pb.rotation_mode = "XYZ"
    best = None
    for axis in (0, 2):
        for sign in (1.0, -1.0):
            pb.rotation_euler = (0.0, 0.0, 0.0)
            e = [0.0, 0.0, 0.0]
            e[axis] = sign * math.radians(10.0)
            pb.rotation_euler = e
            bpy.context.view_layer.update()
            score = (end_of(arm, pb) - head(arm, pb)).normalized().dot(toward)
            if best is None or score > best[0]:
                best = (score, axis, sign)
    _, axis, sign = best
    angle = 0.0
    while angle < limit:
        angle += step
        e = [0.0, 0.0, 0.0]
        e[axis] = sign * math.radians(angle)
        pb.rotation_euler = e
        bpy.context.view_layer.update()
        h, e = head(arm, pb), end_of(arm, pb)
        if any(stop(h.lerp(e, t)) for t in (0.35, 0.7, 1.0)):
            break
    return angle


def flex(arm, pb, hinge, degrees):
    """Turn pb about the world-space axis `hinge` through its own joint.

    curl() picks one of the bone's local axes by trying them. The little finger's bones are rolled, so the axis
    it picked swung that finger sideways out of the fist, and past 90 degrees of curl the trial pointed backward.
    """
    world = arm.matrix_world @ pb.matrix
    pivot = Matrix.Translation(head(arm, pb))
    turned = pivot @ Matrix.Rotation(math.radians(degrees), 4, hinge) @ pivot.inverted() @ world
    pb.matrix = arm.matrix_world.inverted() @ turned
    bpy.context.view_layer.update()


def wrap(arm, finger, side, N, touching, limits=(88.0, 105.0, 75.0), step=2.0):
    """Close one finger round an object: each joint bends toward the palm until its segment touches."""
    first = bone(arm, f"{finger}1.{side}")
    along = (end_of(arm, first) - head(arm, first)).normalized()
    hinge = along.cross(N).normalized()
    angles = []
    for j, limit in zip((1, 2, 3), limits):
        pb = bone(arm, f"{finger}{j}.{side}")
        angle = 0.0
        while angle < limit:
            h, e = head(arm, pb), end_of(arm, pb)
            if any(touching(h.lerp(e, t)) for t in (0.35, 0.7, 1.0)):
                break
            flex(arm, pb, hinge, step)
            angle += step
        angles.append(angle)
    return angles


def bake(arm, meshes, keep):
    """The posed meshes as plain static copies, only the vertices for which keep(world_point) is true."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    out = []
    for obj in meshes:
        ev = obj.evaluated_get(depsgraph)
        mesh = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=depsgraph)
        mesh.transform(obj.matrix_world)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co)], context="VERTS")
        bm.to_mesh(mesh)
        bm.free()
        if len(mesh.vertices) == 0:
            continue
        copy = bpy.data.objects.new(obj.name + "_baked", mesh)
        bpy.context.collection.objects.link(copy)
        out.append(copy)
    return out


def frame(arm, side):
    """The hand's own axes from its bones, in world space: F wrist to middle knuckle, T across the knuckles toward
    the thumb, N out of the palm. Returns (wrist, F, T, N, palm length in cm)."""
    wrist = head(arm, bone(arm, f"Palm.{side}"))
    knuckle = head(arm, bone(arm, f"Middle1.{side}"))
    F = (knuckle - wrist).normalized()
    across = head(arm, bone(arm, f"Index1.{side}")) - head(arm, bone(arm, f"Pinky1.{side}"))
    T = (across - F * across.dot(F)).normalized()
    N = F.cross(T)
    # which side is the palm: the fingers of this rig lean slightly backward at rest, so that is the back.
    # Checked by eye on renders: with N toward the lean, the knuckles had to bend sideways to reach the torch.
    # The rig is not symmetric here: on the right hand the fingers lean toward the palm. Both checked on renders.
    lean = head(arm, bone(arm, f"Middle3.{side}")) - head(arm, bone(arm, f"Middle1.{side}"))
    toward = (lean - F * lean.dot(F)).dot(N)
    if (toward > 0.0) if side == "L" else (toward < 0.0):
        N = -N
    return wrist, F, T, N, (knuckle - wrist).length / CM


def palm_surface(meshes, wrist, F, T, N, length, start=0.45):
    """How far the palm skin stands out along N between `start` and the knuckles (cm)."""
    top = None
    for obj in meshes:
        for v in obj.data.vertices:
            d = (obj.matrix_world @ v.co - wrist) / CM
            if start * length <= d.dot(F) <= length and abs(d.dot(T)) < 4.0:
                top = d.dot(N) if top is None else max(top, d.dot(N))
    return top


def hand_torch(roll):
    reset()
    arm, meshes = load()
    bpy.context.view_layer.update()
    wrist, F, T, N, length = frame(arm, "L")
    elbow = head(arm, bone(arm, "Forearm.L"))
    along_arm = (wrist - elbow).normalized()
    # the torch lies across the palm, beam out past the thumb, tail by the heel of the hand
    a = (T + F * TILT).normalized()
    # a power grip holds the object under the crease at the root of the fingers, not in the middle of the palm
    top = palm_surface(meshes, wrist, F, T, N, length, start=min(0.8, SEAT - 0.1))
    c = wrist + (F * length * SEAT + T * 0.4 + N * (top + TORCH_R + 0.1)) * CM
    print(f"palm length {length:.1f} cm, palm skin {top:.2f} cm above the wrist line, torch radius {TORCH_R:.2f}")
    touching = lambda p: dist_to_axis(p, c, a) <= (TORCH_R + FINGER_R) * CM
    for finger in FINGERS:
        print(f"  {finger}: joints bent {wrap(arm, finger, 'L', N, touching)}")
    for j in (2, 3):                                                   # the thumb closes over the torch's top
        pb = bone(arm, f"Thumb{j}.L")
        curl(arm, pb, (c - head(arm, pb)).normalized(), lambda p: dist_to_axis(p, c, a) <= (TORCH_R + FINGER_R * 1.1) * CM, limit=60.0)
    parts = bake(arm, meshes, lambda p: (p - elbow).dot(along_arm) / CM > 2.0)
    bpy.data.objects.remove(arm, do_unlink=True)
    for obj in meshes:
        bpy.data.objects.remove(obj, do_unlink=True)
    # the torch, built at life size by build_hands.py, scaled up to the source model and laid in the grip
    lib = {"__name__": "build_hands"}
    exec(open(os.path.join(_HERE, "build_hands.py")).read(), lib)
    torch = join("torch", lib["torch"](lib["materials"]()))
    grip_centre = lib["U"](-5.5, 0.0, 0.0)                    # under the palm, in the torch's own frame (cm)
    lay = a.to_track_quat("X", "Z").to_matrix().to_4x4()
    torch.matrix_world = Matrix.Translation(c) @ lay @ Matrix.Scale(1.0 / SCALE, 4) @ Matrix.Translation(-grip_centre * CM)
    bpy.context.view_layer.update()
    lens = torch.matrix_world @ (lib["U"](lib["LENS_X"], 0.0, 0.0) * CM)
    inside = sum(1 for o in parts for v in o.data.vertices if dist_to_axis(v.co, c, a) < TORCH_R * CM * 0.97
                 and abs((v.co - c).dot(a)) < 6.0 / SCALE * CM)
    print("skin vertices inside the torch:", inside)
    obj = join("hand_torch", parts + [torch])
    # lens to the origin, beam along +X, the palm toward the torch's right (Unreal +Y), turned by `roll`, life size
    n_perp = (N - a * N.dot(a)).normalized()
    basis = Matrix((a, a.cross(n_perp).normalized() * -1.0, n_perp)).transposed()      # columns: beam, ?, palm
    want = Matrix((Vector((1.0, 0.0, 0.0)), Vector((0.0, 0.0, 1.0)), Vector((0.0, -1.0, 0.0)))).transposed()
    turn = (want @ basis.transposed()).to_4x4()
    obj.data.transform(Matrix.Scale(SCALE, 4) @ Matrix.Rotation(math.radians(roll), 4, "X") @ turn @ Matrix.Translation(-lens))
    obj.location = (0.0, 0.0, 0.0)
    return obj


# The mannequin's hand_r: the knuckles 9.5 cm from the wrist, and HeldItem (what the player picks up) at about
# (-6.5, 2.5, 3.2) in that bone's frame (fingers -X, palm +Y, thumb +Z). Measured in PIE with get_socket_transform.
MANNY_KNUCKLE = 9.5
GRIP = (6.5, 2.5, 3.2)          # along the fingers, out of the palm, toward the thumb (cm, mannequin size)
GRIP_R = 1.6                    # about the size of a key or a fuse held between the fingers


def hand_right():
    reset()
    arm, meshes = load()
    bpy.context.view_layer.update()
    wrist, F, T, N, length = frame(arm, "R")
    elbow = head(arm, bone(arm, "Forearm.R"))
    scale = MANNY_KNUCKLE / length                       # this hand at the mannequin's size, so items sit in it
    grip = wrist + (F * GRIP[0] + N * GRIP[1] + T * GRIP[2]) / scale * CM
    # a pinch grip round what the player picks up (a key, a fuse, a battery): each finger closes until it meets
    # the item at the grip point or reaches a loose curl, the thumb comes down on it from the other side.
    # A full fist looked like a punch on the way to the item, and the item stuck out through the knuckles.
    reach = (GRIP_R / scale + FINGER_R) * CM
    holding = lambda p: (p - grip).length <= reach
    for finger, limits in (("Index", (40.0, 55.0, 25.0)), ("Middle", (48.0, 60.0, 28.0)), ("Ring", (55.0, 64.0, 30.0)), ("Pinky", (60.0, 66.0, 32.0))):
        print(f"  {finger}: joints bent {wrap(arm, finger, 'R', N, holding, limits=limits)}")
    for j in (2, 3):
        pb = bone(arm, f"Thumb{j}.R")
        curl(arm, pb, (grip - head(arm, pb)).normalized(), holding, limit=60.0)
    along_arm = (wrist - elbow).normalized()
    # skin only, from a little behind the wrist: the mannequin's own painted cuff bends with its wrist in every
    # animation and covers the joint, where a cuff of this model, straight along the hand, stood open to the eye
    keep_from = (wrist - elbow).length * 0.92
    skin = [o for o in meshes if any(m and m.name == "Material.017" for m in o.data.materials)]
    for obj in [o for o in meshes if o not in skin]:
        bpy.data.objects.remove(obj, do_unlink=True)
    meshes = skin
    parts = bake(arm, meshes, lambda p: (p - elbow).dot(along_arm) > keep_from)
    bpy.data.objects.remove(arm, do_unlink=True)
    for obj in meshes:
        bpy.data.objects.remove(obj, do_unlink=True)
    obj = join("hand_right", parts)
    # into the hand_r frame (Unreal: fingers -X, palm +Y, thumb +Z; Blender y is Unreal -y), around the wrist
    source = Matrix((F, N, T)).transposed()
    target = Matrix((Vector((-1.0, 0.0, 0.0)), Vector((0.0, -1.0, 0.0)), Vector((0.0, 0.0, 1.0)))).transposed()
    obj.data.transform(Matrix.Scale(scale, 4) @ (target @ source.transposed()).to_4x4() @ Matrix.Translation(-wrist))
    obj.location = (0.0, 0.0, 0.0)
    print(f"hand_right at {scale:.2f} of the scan, grip point {GRIP} cm")
    return obj


def bounds(obj):
    pts = [v.co / CM for v in obj.data.vertices]
    return [round(min(p[i] for p in pts), 1) for i in range(3)], [round(max(p[i] for p in pts), 1) for i in range(3)]


def preview(obj, path, views):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.render.resolution_x, scene.render.resolution_y = 640, 480
    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = 0.6
    scene.world = world
    key = bpy.data.objects.new("Key", bpy.data.lights.new("Key", "AREA"))
    key.data.energy, key.data.size = 30.0, 0.4
    scene.collection.objects.link(key)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens, cam.data.clip_start = 35.0, 0.01
    scene.collection.objects.link(cam)
    scene.camera = cam
    out = []
    for tag, (eye, look) in views.items():
        cam.location = Vector(eye) * CM
        cam.rotation_euler = (Vector(look) * CM - cam.location).to_track_quat("-Z", "Y").to_euler()
        key.location = cam.location + Vector((0.0, 0.05, 0.2))
        key.rotation_euler = cam.rotation_euler
        scene.render.filepath = f"{path}_{tag}.png"
        bpy.ops.render.render(write_still=True)
        out.append(scene.render.filepath)
    for o in (key, cam):
        bpy.data.objects.remove(o, do_unlink=True)
    return out


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    roll = float(next((x.split("=")[1] for x in args if x.startswith("roll=")), "0"))
    global TILT, SEAT
    TILT = float(next((x.split("=")[1] for x in args if x.startswith("tilt=")), str(TILT)))
    SEAT = float(next((x.split("=")[1] for x in args if x.startswith("seat=")), str(SEAT)))
    shots = []
    if "right" not in args:
        obj = hand_torch(roll)
        print("hand_torch:", bounds(obj), "tris", sum(len(p.vertices) - 2 for p in obj.data.polygons), [m.name for m in obj.data.materials])
        if "preview" in args:
            # the player's eye sits behind and above the torch; Blender y is Unreal -y
            shots += preview(obj, os.path.join(ROOT, "Saved", f"arms_torch_r{int(roll)}"),
                             {"eye": ((-40.0, -14.0, 16.0), (-6.0, 0.0, 0.0)), "side": ((-8.0, -38.0, 2.0), (-8.0, 0.0, 0.0)),
                              "under": ((-10.0, 4.0, -32.0), (-10.0, 2.0, 0.0)), "other": ((-8.0, 38.0, 8.0), (-8.0, 2.0, 0.0)),
                              "front": ((26.0, -12.0, 10.0), (-8.0, 2.0, 0.0))})
        if "export" in args:
            print("  ->", export(obj))
    if "torch" not in args:
        obj = hand_right()
        print("hand_right:", bounds(obj), "tris", sum(len(p.vertices) - 2 for p in obj.data.polygons), [m.name for m in obj.data.materials])
        if "preview" in args:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=GRIP_R * CM, location=(-GRIP[0] * CM, -GRIP[1] * CM, GRIP[2] * CM))
            item = bpy.context.active_object                 # stands for the held item, in the preview only
            brass = bpy.data.materials.new("PreviewItem"); brass.diffuse_color = (0.8, 0.6, 0.1, 1.0)
            brass.use_nodes = True
            next(n for n in brass.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.8, 0.55, 0.08, 1.0)
            item.data.materials.append(brass)
            shots += preview(obj, os.path.join(ROOT, "Saved", "arms_right"),
                             {"back": ((-6.0, 16.0, 6.0), (-6.0, 0.0, 2.0)), "palm": ((-6.0, -18.0, 6.0), (-6.0, 0.0, 2.0)),
                              "pinky": ((-7.0, -5.0, -17.0), (-7.0, -1.0, 1.0)), "tips": ((-25.0, -7.0, 3.0), (-6.0, -1.0, 1.0)),
                              "wrist": ((14.0, 12.0, 14.0), (-3.0, 0.0, 0.0))})
            bpy.data.objects.remove(item, do_unlink=True)
        if "export" in args:
            print("  ->", export(obj))
    print("previews:", shots)


if __name__ == "__main__":
    main()
