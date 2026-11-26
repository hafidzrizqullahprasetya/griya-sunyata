"""The player's hands, made as real hands rather than the template mannequin. Run headless:

    ~/Apps/blender-5.3/blender -b --python Scripts/blender/build_hands.py -- [hand_torch] [hand_right] [preview]

  hand_torch  the left hand round a two-cell torch of the 1980s (red plastic, chrome head), with the shirt cuff.
              Origin: the centre of the lens; the torch points along Unreal +X. It hangs in front of the camera
              the whole game, and the beam (SpotLight1) sits at its origin.
  hand_right  the right hand, relaxed and half open, for picking things up. Origin: the wrist, laid out along
              the mannequin's hand_r bone (fingers -X, palm +Y, thumb +Z), so it can sit on that bone and follow
              the interaction animations.

Each hand is built from bones' worth of capsules (palm, three segments per finger, two for the thumb, knuckle
pads), fused into one surface with a voxel remesh and smoothed, so the joints read as knuckles instead of a
glove. Nails are separate pieces. Sizes are an adult's hand, in cm. Positions below are written in Unreal axes
(x forward, y right, z up) and converted with U().
"""
import math
import os
import random
import sys

_HERE = "/home/hafidzprasetya/UnrealProjects/GriyaSunyata/Scripts/blender"
exec(open(os.path.join(_HERE, "props_lib.py")).read())
ROOT = os.path.dirname(os.path.dirname(_HERE))


def U(x, y, z):
    """Unreal axes (x forward, y right, z up) to Blender axes, in cm."""
    return Vector((x, -y, z))


def materials():
    return {
        "Skin": mat("Skin", (0.36, 0.20, 0.12), rough=0.55),          # sawo matang; Unreal gives it subsurface shading
        "Nail": mat("Nail", (0.62, 0.42, 0.36), rough=0.35),
        "Sleeve": mat("Sleeve", (0.30, 0.27, 0.22), rough=0.9),       # a worn khaki work shirt
        "TorchBody": mat("TorchBody", (0.22, 0.025, 0.02), rough=0.45),
        "TorchMetal": mat("TorchMetal", (0.8, 0.8, 0.78), rough=0.2, metal=1.0),
        "TorchLens": mat("TorchLens", (1.0, 0.86, 0.6), rough=0.1, emission=(1.0, 0.82, 0.55), strength=4.0),
        "TorchSwitch": mat("TorchSwitch", (0.03, 0.03, 0.03), rough=0.6),
    }


# ------------------------------------------------------------------ building blocks
def _frame(axis, up):
    """Columns: side, up, along. `up` is bent to be square to `axis`."""
    along = axis.normalized()
    side = up.cross(along).normalized()
    return Matrix((side, along.cross(side).normalized(), along)).transposed()


def _capsule(bm, a, b, ra, rb, segments=20, up=None, flat=1.0):
    """A tapered rod from a to b (Blender cm vectors) with a ball on each end, added to bm (in metres).
    With `up` (the back of the finger) the section is squashed to `flat` along it, as real fingers are."""
    axis = b - a
    length = axis.length
    if length < 1e-4:
        return
    basis = _frame(axis, up if up is not None else (Vector((0, 0, 1)) if abs(axis.normalized().z) < 0.9 else Vector((1, 0, 0))))
    squash = (basis @ Matrix.Diagonal((1.0, flat, 1.0)) @ basis.transposed()).to_4x4()
    cone = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=ra * CM, radius2=rb * CM, depth=length * CM)
    rot = axis.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + axis / 2.0) * CM) @ squash @ rot, verts=cone["verts"])
    for centre, radius in ((a, ra), (b, rb)):
        ball = bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=max(8, segments // 2), radius=radius * CM)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(centre * CM) @ squash, verts=ball["verts"])


def _finger(bm, points, radii, dorsal_of, flat=0.8):
    """One finger along `points`: squashed segments, a bump on the back of each knuckle, a pad under the tip.
    dorsal_of(point) gives the direction the back of the finger faces there."""
    for i, (a, b, ra, rb) in enumerate(zip(points, points[1:], radii, radii[1:])):
        _capsule(bm, a, b, ra, rb, up=dorsal_of((a + b) / 2.0), flat=flat)
    for i in (0, 1, 2):
        up = dorsal_of(points[i])
        _blob(bm, points[i] + up * radii[i] * (0.45 if i else 0.55), (radii[i] * (0.62 if i else 0.7),) * 3)
    pad = (points[-2] + points[-1]) / 2.0 - dorsal_of(points[-1]) * radii[-1] * 0.28
    _blob(bm, pad, (radii[-1] * 0.95, radii[-1] * 0.95, radii[-1] * 0.95))


def _blob(bm, centre, size, rot=None):
    """An ellipsoid (size = radii in cm along its own x, y, z), for palms and pads."""
    ball = bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0)
    m = Matrix.Diagonal((size[0] * CM, size[1] * CM, size[2] * CM, 1.0))
    if rot is not None:
        m = rot.to_4x4() @ m
    bmesh.ops.transform(bm, matrix=Matrix.Translation(centre * CM) @ m, verts=ball["verts"])


def _fuse(name, bm, material, voxel=0.16, keep=0.35):
    """Turn the overlapping pieces into one skin: voxel remesh, smooth, thin out, unwrap."""
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    remesh = obj.modifiers.new("Remesh", "REMESH")
    remesh.mode, remesh.voxel_size = "VOXEL", voxel * CM
    smooth = obj.modifiers.new("Smooth", "CORRECTIVE_SMOOTH")
    smooth.iterations, smooth.factor, smooth.smooth_type = 8, 0.7, "LENGTH_WEIGHTED"
    smooth.use_only_smooth = True
    thin = obj.modifiers.new("Thin", "DECIMATE")
    thin.ratio = keep
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.01)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.data.materials.append(material)
    obj.select_set(False)
    return obj


def _nail(name, tip, base, outward, width, material, lift=0.0):
    """A fingernail on the back of the last finger segment: from `base` toward `tip`, lifted along `outward`."""
    along = (tip - base).normalized()
    side = along.cross(outward).normalized()
    up = side.cross(along).normalized()
    length = (tip - base).length * 0.62
    centre = base + along * ((tip - base).length * 0.6) + up * lift
    bm = bmesh.new()
    ball = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=1.0)
    basis = Matrix((along * (length / 2.0), side * (width / 2.0), up * 0.22)).transposed().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(centre * CM) @ Matrix.Scale(CM, 4) @ basis, verts=ball["verts"])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.materials.append(material)
    return obj


def _sleeve(name, start, end, radius, material, rng):
    """A shirt cuff and sleeve: a tube with a few soft folds, open at the hand end."""
    part = bmesh.new()
    axis = end - start
    rot = axis.normalized().to_track_quat("Z", "Y").to_matrix()
    rings, sides = 14, 28
    verts = []
    for i in range(rings + 1):
        t = i / rings
        ring = []
        for k in range(sides):
            a = math.tau * k / sides
            fold = 0.18 * math.sin(a * 3 + t * 5.0 + rng.uniform(0, 0.3)) + 0.12 * math.sin(a * 7 - t * 9.0)
            r = radius * (1.0 + 0.06 * t) + fold + (0.35 if i < 2 else 0.0)        # a turned-back cuff at the hand end
            local = Vector((math.cos(a) * r, math.sin(a) * r, axis.length * t))
            ring.append(part.verts.new((start + rot @ local) * CM))
        verts.append(ring)
    for i in range(rings):
        for k in range(sides):
            face = part.faces.new((verts[i][k], verts[i][(k + 1) % sides], verts[i + 1][(k + 1) % sides], verts[i + 1][k]))
            face.smooth = True
    uv = part.loops.layers.uv.new("UVMap")
    for face in part.faces:
        for loop in face.loops:
            co = loop.vert.co
            loop[uv].uv = (math.atan2(co.y, co.x) / math.tau, co.z * 10.0)
    mesh = bpy.data.meshes.new(name)
    part.to_mesh(mesh)
    part.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    solid = obj.modifiers.new("Solid", "SOLIDIFY")
    solid.thickness = 0.25 * CM
    obj.data.materials.append(material)
    return obj


# ------------------------------------------------------------------ the torch
TORCH_R = 1.9          # body radius
LENS_X = 6.5           # the lens face; the model's origin


def _ring_point(x, phi, rho):
    """A point around the torch axis: phi = 0 on top, positive toward Unreal +Y (right)."""
    return U(x, rho * math.sin(phi), rho * math.cos(phi))


def torch(M):
    """A two-cell torch: ribbed red body, chrome neck and reflector ring, black slide switch, glowing lens."""
    parts = []
    body = cyl("torch_body", TORCH_R, 17.0, (-8.5 - 0.0, 0.0, 0.0), M["TorchBody"], axis="X", verts=32, bevel=0.2)
    body.location = U(-8.5, 0.0, 0.0) * CM
    parts.append(body)
    for i in range(7):                                    # grip ribs
        ring = torus(f"torch_rib{i}", TORCH_R, 0.12, (0.0, 0.0, 0.0), M["TorchBody"], axis="X")
        ring.location = U(-14.0 + i * 1.3, 0.0, 0.0) * CM
        parts.append(ring)
    cap = cyl("torch_cap", TORCH_R * 1.04, 1.2, (0.0, 0.0, 0.0), M["TorchMetal"], axis="X", verts=32, bevel=0.15)
    cap.location = U(-17.3, 0.0, 0.0) * CM
    parts.append(cap)
    neck = cyl("torch_neck", TORCH_R * 1.02, 2.2, (0.0, 0.0, 0.0), M["TorchMetal"], axis="X", verts=32, bevel=0.1, radius2=2.6)
    neck.location = U(1.1, 0.0, 0.0) * CM
    parts.append(neck)
    head = cyl("torch_head", 2.75, 4.2, (0.0, 0.0, 0.0), M["TorchBody"], axis="X", verts=36, bevel=0.2)
    head.location = U(4.3, 0.0, 0.0) * CM
    parts.append(head)
    bezel = torus("torch_bezel", 2.55, 0.32, (0.0, 0.0, 0.0), M["TorchMetal"], axis="X")
    bezel.location = U(LENS_X - 0.1, 0.0, 0.0) * CM
    parts.append(bezel)
    lens = cyl("torch_lens", 2.35, 0.3, (0.0, 0.0, 0.0), M["TorchLens"], axis="X", verts=36, bevel=0.0)
    lens.location = U(LENS_X - 0.25, 0.0, 0.0) * CM
    parts.append(lens)
    switch = box("torch_switch", (2.4, 1.0, 0.7), (0.0, 0.0, 0.0), M["TorchSwitch"], bevel=0.2)
    switch.location = U(-2.6, 0.0, TORCH_R + 0.2) * CM
    parts.append(switch)
    return parts


# ------------------------------------------------------------------ the left hand round the torch
# per finger, index to little: (x of the knuckle, segment lengths, base radius)
GRIP = (
    (-1.4, (4.3, 2.6, 2.1), 0.95),
    (-3.6, (4.7, 2.9, 2.3), 1.0),
    (-5.8, (4.4, 2.7, 2.2), 0.93),
    (-7.8, (3.5, 2.1, 1.9), 0.8),
)


def hand_torch(M):
    rng = random.Random(7)
    skin = bmesh.new()
    nails = []
    tips = []
    for n, (x, lengths, r) in enumerate(GRIP):
        rho = TORCH_R + r + 0.08                        # the finger's centre line, resting on the torch
        phi = math.radians(-62.0 - n * 4.0)             # knuckles along the upper left
        knuckle = _ring_point(x - 0.6, phi + math.radians(8.0), rho + 1.25)
        points, radii = [knuckle], [r * 1.12]
        for i, length in enumerate(lengths):
            phi -= length / rho * (1.06 if i == 0 else 1.0)
            lean = -0.25 * (i + 1)                      # fingers drift back a little as they wrap
            points.append(_ring_point(x + lean, phi, rho + (0.25 if i == 0 else 0.0)))
            radii.append(r * (0.93, 0.86, 0.74)[i])
        axis_x = x
        _finger(skin, points, radii, lambda p, ax=axis_x: (p - U(ax, 0.0, 0.0)).normalized())
        tip_dir = points[-1] - points[-2]
        tips.append((points[-2], points[-1] + tip_dir.normalized() * radii[-1] * 0.55))
        outward = (points[-1] - U(x + lean, 0.0, 0.0)).normalized()
        nails.append(_nail(f"nail_{n}", tips[-1][1], points[-2], outward, radii[-1] * 1.3, M["Nail"], lift=radii[-1] * 0.72))
    # palm: between the knuckle row and the heel of the hand, on the left of the torch
    for x, phi, rho, size in ((-4.6, -96.0, TORCH_R + 2.0, (4.6, 2.0, 3.0)), (-6.9, -128.0, TORCH_R + 1.8, (2.6, 1.8, 2.4)),
                              (-2.6, -122.0, TORCH_R + 1.9, (2.4, 1.8, 2.2)), (-4.7, -72.0, TORCH_R + 2.3, (4.2, 1.5, 1.7))):
        centre = _ring_point(x, math.radians(phi), rho)
        normal = (centre - U(x, 0.0, 0.0)).normalized()
        rot = Vector((1.0, 0.0, 0.0)).rotation_difference(Vector((1.0, 0.0, 0.0))).to_matrix()
        _blob(skin, centre, size, Matrix((U(1, 0, 0).normalized(), normal.cross(U(1, 0, 0)).normalized(), normal)).transposed())
    # thumb: from the base of the palm forward along the top left, tip near the neck
    thumb = [_ring_point(-7.5, math.radians(-70.0), TORCH_R + 2.4), _ring_point(-3.6, math.radians(-38.0), TORCH_R + 1.45),
             _ring_point(-0.4, math.radians(-24.0), TORCH_R + 1.05), _ring_point(2.0, math.radians(-18.0), TORCH_R + 0.95)]
    for a, b, ra, rb in zip(thumb, thumb[1:], (1.55, 1.2, 1.08), (1.25, 1.1, 0.86)):
        _capsule(skin, a, b, ra, rb)
    _blob(skin, thumb[1], (1.25, 1.25, 1.25))
    t_out = (thumb[-1] - U(2.0, 0.0, 0.0)).normalized()
    nails.append(_nail("nail_thumb", thumb[-1] + (thumb[-1] - thumb[-2]).normalized() * 0.55, thumb[-2], t_out, 1.25, M["Nail"], lift=0.66))
    # wrist and forearm, going back and down to the left, into the sleeve
    wrist = U(-11.8, -4.2, -1.0)
    elbow = U(-34.0, -9.5, -8.5)
    _capsule(skin, U(-8.6, -3.6, 0.2), wrist, 2.6, 2.45)
    _capsule(skin, wrist, elbow, 2.45, 3.1)
    hand = _fuse("hand_torch_skin", skin, M["Skin"])
    sleeve = _sleeve("hand_torch_sleeve", U(-13.5, -4.9, -1.6), U(-40.0, -11.0, -10.5), 3.5, M["Sleeve"], rng)
    return join("hand_torch", [hand, sleeve] + nails + torch(M), origin=tuple(U(LENS_X, 0.0, 0.0)))


# ------------------------------------------------------------------ the right hand, relaxed
# in the mannequin hand_r frame (cm): fingers toward -X, palm toward +Y, thumb toward +Z. The wrist is the origin.
# per finger, index to little: (z of the knuckle, segment lengths, base radius, curl of each joint in degrees, spread)
OPEN = (
    (2.3, (4.5, 2.6, 2.0), 0.9, (22.0, 32.0, 18.0), 7.0),
    (0.75, (4.9, 3.0, 2.2), 0.95, (26.0, 38.0, 22.0), 1.0),
    (-0.8, (4.6, 2.8, 2.1), 0.9, (31.0, 43.0, 25.0), -5.0),
    (-2.25, (3.7, 2.1, 1.85), 0.78, (37.0, 48.0, 28.0), -12.0),
)
DORSAL = Vector((0.0, -1.0, 0.0))        # the back of this hand faces -Y


def hand_right(M):
    skin = bmesh.new()
    nails = []
    palm_length = 9.2
    for n, (z, lengths, r, curls, spread) in enumerate(OPEN):
        knuckle = Vector((-palm_length + 0.35 * abs(n - 1.2), -0.3, z))
        points, radii = [knuckle], [r * 1.08]
        heading, bend = math.radians(spread), 0.0
        for i, length in enumerate(lengths):
            bend += math.radians(curls[i])
            step = Vector((-math.cos(bend) * math.cos(heading), math.sin(bend), math.sin(heading) * math.cos(bend)))
            points.append(points[-1] + step.normalized() * length)
            radii.append(r * (0.92, 0.84, 0.72)[i])
        _finger(skin, points, radii, lambda p: DORSAL)
        tip = points[-1] + (points[-1] - points[-2]).normalized() * radii[-1] * 0.55
        side = (points[-1] - points[-2]).normalized()
        back = (DORSAL - side * DORSAL.dot(side)).normalized()
        nails.append(_nail(f"rnail_{n}", tip, points[-2], back, radii[-1] * 1.3, M["Nail"], lift=radii[-1] * 0.72))
    _blob(skin, Vector((-5.0, 0.1, 0.05)), (4.7, 1.4, 3.95))                    # palm, as wide as the four knuckles
    _blob(skin, Vector((-2.9, 1.05, 2.3)), (2.5, 1.3, 1.7))                     # mound at the root of the thumb
    _blob(skin, Vector((-3.6, 0.9, -2.5)), (2.9, 1.1, 1.3))                     # mound on the little-finger side
    _blob(skin, Vector((-7.6, -0.75, 0.2)), (1.6, 0.9, 3.6))                    # the knuckle ridge on the back
    thumb = [Vector((-1.4, 0.9, 2.1)), Vector((-4.1, 2.1, 4.3)), Vector((-6.5, 3.0, 5.25)), Vector((-8.3, 3.55, 5.6))]
    thumb_back = Vector((0.0, -0.55, 0.85)).normalized()
    _finger(skin, thumb, [1.65, 1.25, 1.06, 0.84], lambda p: thumb_back, flat=0.85)
    nails.append(_nail("rnail_thumb", thumb[-1] + (thumb[-1] - thumb[-2]).normalized() * 0.5, thumb[-2], thumb_back, 1.25, M["Nail"], lift=0.64))
    _capsule(skin, Vector((-0.8, 0.15, 0.0)), Vector((3.5, 0.0, 0.0)), 2.45, 2.55, up=DORSAL, flat=0.72)    # the wrist, into the sleeve
    hand = _fuse("hand_right_skin", skin, M["Skin"])
    # written in the bone's frame with Unreal axes: convert to Blender axes like U() does
    obj = join("hand_right", [hand] + nails)
    obj.data.transform(Matrix.Scale(-1.0, 4, Vector((0.0, 1.0, 0.0))))
    obj.data.flip_normals()
    return obj


BUILDERS = {"hand_torch": hand_torch, "hand_right": hand_right}


def preview(path, objs):
    """One render per object and view: from where the player's eye is, and from the side. Glued into one image."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.render.resolution_x, scene.render.resolution_y = 640, 480
    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = 0.5
    scene.world = world
    key = bpy.data.objects.new("Key", bpy.data.lights.new("Key", "AREA"))
    key.data.energy, key.data.size = 25.0, 0.4
    scene.collection.objects.link(key)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 50.0
    cam.data.clip_start = 0.01
    scene.collection.objects.link(cam)
    scene.camera = cam
    shots = []
    for obj in objs:
        for o in objs:
            o.hide_render = o is not obj
        pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        centre = sum(pts, Vector()) / 8.0
        if obj.name == "hand_torch":
            centre = obj.matrix_world @ (U(-6.0, 0.0, 0.0) * CM)                  # the grip, not the whole sleeve
        views = ((U(-38.0, 14.0, 17.0), "eye"), (U(-6.0, 30.0, 4.0), "side")) if obj.name == "hand_torch" else \
                ((U(4.0, -6.0, 28.0), "back"), (U(-8.0, 26.0, 2.0), "side"))
        for offset, tag in views:
            cam.location = centre + offset * CM
            cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
            key.location = cam.location + Vector((0.1, 0.1, 0.25))
            key.rotation_euler = (centre - key.location).to_track_quat("-Z", "Y").to_euler()
            out = f"{path[:-4]}_{obj.name}_{tag}.png"
            scene.render.filepath = out
            bpy.ops.render.render(write_still=True)
            shots.append(out)
    print("previews:", shots)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    reset()
    M = materials()
    made = []
    for name, builder in BUILDERS.items():
        if args and name not in args and not (len(args) == 1 and args[0] == "preview"):
            continue
        obj = builder(M)
        lo, hi = size_cm(obj)
        print(f"{name}: min {lo} max {hi} cm, {sum(len(p.vertices) - 2 for p in obj.data.polygons)} tris, materials {[m.name for m in obj.data.materials]}")
        print("  ->", export(obj))
        made.append(obj)
    if "preview" in args:
        preview(os.path.join(ROOT, "Saved", "hands_preview.png"), made)
