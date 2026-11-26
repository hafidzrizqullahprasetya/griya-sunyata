"""Build the outdoor pieces of Griya Sunyata and export them as .glb: the see-through window, the roofs,
the yard fence, and the plants of the lowland Javanese forest around the house.

Run headless:
    ~/Apps/blender-5.3/blender -b --python Scripts/blender/build_outdoor.py -- atlas     # leaf textures only
    ~/Apps/blender-5.3/blender -b --python Scripts/blender/build_outdoor.py -- preview   # models + preview render

Sizes are in cm and match Scripts/build_graybox.py. Trees are grown branch by branch; their leaves are
cards that use the leaf textures rendered by `atlas`. Material slot names are what the Unreal level
script matches (Bark, LeafBroad, LeafBamboo, Fern, Taro, RoofTile, Brick, WindowGlass, ...).
"""
import math
import os
import random
import sys

_HERE = "/home/hafidzprasetya/UnrealProjects/GriyaSunyata/Scripts/blender"
exec(open(os.path.join(_HERE, "props_lib.py")).read())
ROOT = os.path.dirname(os.path.dirname(_HERE))
ATLAS_DIR = os.path.join(ROOT, "SourceAssets", "Textures", "foliage")


def materials():
    return {
        "Wood": mat("Wood", (0.16, 0.09, 0.05), rough=0.55),
        "PaintedWood": mat("PaintedWood", (0.13, 0.19, 0.15), rough=0.8),
        "Iron": mat("Iron", (0.07, 0.065, 0.06), rough=0.55, metal=1.0),
        "WindowGlass": mat("WindowGlass", (0.30, 0.34, 0.30), rough=0.12),
        "RoofTile": mat("RoofTile", (0.24, 0.10, 0.06), rough=0.85),
        "Brick": mat("Brick", (0.30, 0.13, 0.09), rough=0.9),
        "Plaster": mat("Plaster", (0.55, 0.52, 0.45), rough=0.9),
        "Bark": mat("Bark", (0.075, 0.055, 0.04), rough=0.95),
        "Bamboo": mat("Bamboo", (0.16, 0.20, 0.07), rough=0.5),
        "Stem": mat("Stem", (0.07, 0.13, 0.05), rough=0.6),
        "LeafBroad": mat("LeafBroad", (0.03, 0.08, 0.025), rough=0.7),
        "LeafBamboo": mat("LeafBamboo", (0.05, 0.10, 0.03), rough=0.7),
        "Fern": mat("Fern", (0.035, 0.09, 0.03), rough=0.7),
        "Taro": mat("Taro", (0.03, 0.09, 0.035), rough=0.6),
        "Grass": mat("Grass", (0.04, 0.09, 0.03), rough=0.8),
        "ClockFace": textured("ClockFace", os.path.join(ROOT, "SourceAssets", "Textures", "pictures", "clock_face.png"), rough=0.5),
        "Rock": mat("Rock", (0.16, 0.16, 0.14), rough=0.9),                # Unreal swaps in mossy rock
        "LeafDry": mat("LeafDry", (0.20, 0.11, 0.04), rough=0.8),          # the broad-leaf texture, browned
        "Hill": mat("Hill", (0.05, 0.045, 0.03), rough=1.0),               # Unreal swaps in the forest-floor ground
        "Gown": textured("Gown", os.path.join(ROOT, "SourceAssets", "Textures", "figure", "kuntilanak_gown.png"), rough=0.92),
        "Nail": mat("Nail", (0.05, 0.04, 0.035), rough=0.4),
        "Skin": mat("Skin", (0.50, 0.55, 0.50), rough=0.6),                # bloodless
        "Hair": mat("Hair", (0.008, 0.008, 0.010), rough=0.45),
        "Hollow": mat("Hollow", (0.004, 0.003, 0.003), rough=1.0),
    }


def textured(name, image_path, rough=0.8):
    """Material whose base colour is a picture (Scripts/make_gown_texture.py paints the gown)."""
    m = mat(name, (0.6, 0.6, 0.55), rough=rough)
    if os.path.exists(image_path):
        node = m.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(image_path, check_existing=True)
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        m.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    return m


# ================================================================== mesh building blocks
class Part:
    """One mesh under construction (cm), with a UV layer. Finished with .object(name, material)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.normals = {}          # vert -> custom normal, for leaf cards

    def tube(self, pts, radii, sides, cap=True, uv_box=None):
        """Tube along pts. uv_box = (u0, u1, v0, v1) maps around -> u and start..end -> v; default tiles per metre."""
        rings, prev_n = [], None
        for i, p in enumerate(pts):
            if i == 0:
                t = pts[1] - p
            elif i == len(pts) - 1:
                t = p - pts[i - 1]
            else:
                t = pts[i + 1] - pts[i - 1]
            t = t.normalized()
            if prev_n is None:
                ref = Vector((1, 0, 0)) if abs(t.x) < 0.9 else Vector((0, 1, 0))
                n = t.cross(ref).normalized()
            else:
                n = (prev_n - t * prev_n.dot(t)).normalized()
            b = t.cross(n)
            prev_n = n
            rings.append([self.bm.verts.new((p + (n * math.cos(math.tau * k / sides) + b * math.sin(math.tau * k / sides)) * radii[i]) * CM)
                          for k in range(sides)])
        length = 0.0
        total = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)) or 1.0
        for i in range(len(rings) - 1):
            step = (pts[i + 1] - pts[i]).length
            for k in range(sides):
                face = self.bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
                face.smooth = True
                for loop, (du, dv) in zip(face.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                    if uv_box:
                        u0, u1, v0, v1 = uv_box
                        loop[self.uv].uv = (u0 + (u1 - u0) * (k + du) / sides, v0 + (v1 - v0) * (length + dv * step) / total)
                    else:
                        loop[self.uv].uv = ((k + du) / sides, (length + dv * step) / 100.0)
            length += step
        if cap:
            self.bm.faces.new(rings[-1])
            self.bm.faces.new(list(reversed(rings[0])))

    def quad(self, a, b, c, d, uvs=((0, 0), (1, 0), (1, 1), (0, 1)), normal=None):
        verts = [self.bm.verts.new(p * CM) for p in (a, b, c, d)]
        face = self.bm.faces.new(verts)
        for loop, uv in zip(face.loops, uvs):
            loop[self.uv].uv = uv
        if normal is not None:
            for v in verts:
                self.normals[v] = normal
        return verts

    def card(self, centre, right, up, width, height, normal=None):
        r, u = right.normalized() * width / 2, up.normalized() * height
        self.quad(centre - r, centre + r, centre + r + u, centre - r + u, normal=normal)

    def strip(self, path, right, width_at, normal_bias=None):
        """Ribbon along `path` (list of points); `right` is the sideways direction, width_at(s) its width."""
        n = len(path) - 1
        for i in range(n):
            s0, s1 = i / n, (i + 1) / n
            r0, r1 = right.normalized() * width_at(s0) / 2, right.normalized() * width_at(s1) / 2
            self.quad(path[i] - r0, path[i] + r0, path[i + 1] + r1, path[i + 1] - r1,
                      uvs=((0, s0), (1, s0), (1, s1), (0, s1)), normal=normal_bias)

    def box(self, size, loc):
        geom = bmesh.ops.create_cube(self.bm, size=1.0)
        bmesh.ops.scale(self.bm, vec=Vector(size) * CM, verts=geom["verts"])
        bmesh.ops.translate(self.bm, vec=Vector(loc) * CM, verts=geom["verts"])

    def object(self, name, material):
        mesh = bpy.data.meshes.new(name)
        self.bm.normal_update()
        self.bm.verts.ensure_lookup_table()
        custom = None
        if self.normals:
            custom = [tuple(self.normals.get(v, v.normal)) for v in self.bm.verts]
        self.bm.to_mesh(mesh)
        self.bm.free()
        if custom:
            mesh.normals_split_custom_set_from_vertices(custom)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(material)
        return obj


def _perp(d, angle):
    """Unit vector perpendicular to d, turned by `angle` around it."""
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    a = d.cross(ref).normalized()
    b = d.cross(a)
    return a * math.cos(angle) + b * math.sin(angle)


# ================================================================== trees
def _grow(bark, leaves, rng, spec, start, direction, length, radius, level, crown):
    rings = spec["rings"][level]
    d = direction.normalized()
    pts, radii, p = [start.copy()], [radius], start.copy()
    for i in range(1, rings + 1):
        jitter = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * spec["wobble"][level]
        d = (d + jitter + Vector((0, 0, spec["lift"][level]))).normalized()
        p = p + d * (length / rings)
        pts.append(p.copy())
        radii.append(max(radius * (1.0 - spec["taper"] * i / rings), 0.6))
    if level == 0:                                  # root flare
        radii[0] *= 1.7
        radii[1] *= 1.15
    bark.tube(pts, radii, spec["sides"][level], cap=level == 0)

    last = level == len(spec["rings"]) - 1
    if last or level >= 1:
        # leaf cards along the outer part of the branch
        count = spec["leaves"] if last else 1
        for j in range(count):
            t = rng.uniform(0.45, 1.0) if last else 1.0
            f = t * rings
            i = min(int(f), rings - 1)
            at = pts[i].lerp(pts[i + 1], f - i)
            outward = (at - crown).normalized()
            normal = (outward + Vector((0, 0, 0.7)) + Vector((rng.uniform(-.5, .5), rng.uniform(-.5, .5), rng.uniform(-.3, .3)))).normalized()
            right = _perp(normal, rng.uniform(0, math.tau))
            up = normal.cross(right)
            size = spec["leaf_size"] * rng.uniform(0.75, 1.2)
            leaves.card(at - up * size * 0.35 + outward * 8.0, right, up, size, size, normal=(outward + Vector((0, 0, 0.6))).normalized())
    if last:
        return
    count = spec["children"][level]
    start_t = spec["from"][level]
    spin = rng.uniform(0, math.tau)
    for c in range(count):
        t = start_t + (1.0 - start_t) * (c + rng.uniform(0.2, 0.8)) / count
        f = t * rings
        i = min(int(f), rings - 1)
        base = pts[i].lerp(pts[i + 1], f - i)
        axis = (pts[i + 1] - pts[i]).normalized()
        tilt = math.radians(spec["angle"][level] + rng.uniform(-12, 12))
        child_dir = axis * math.cos(tilt) + _perp(axis, spin + c * 2.399) * math.sin(tilt)
        child_len = length * spec["ratio"][level] * rng.uniform(0.8, 1.15) * (1.0 - 0.3 * t)
        child_r = radii[i] * spec["thin"][level]
        _grow(bark, leaves, rng, spec, base, child_dir, child_len, child_r, level + 1, crown)
    # the leader carries on as one more child, so the top of the tree is not a stump
    _grow(bark, leaves, rng, spec, pts[-1], d, length * spec["ratio"][level] * 0.8, radii[-1], level + 1, crown)


def _tree(name, M, seed, height, trunk_r, spec, leaf="LeafBroad"):
    rng = random.Random(seed)
    bark, leaves = Part(), Part()
    crown = Vector((0, 0, height * (0.55 + spec["from"][0] * 0.45)))
    _grow(bark, leaves, rng, spec, Vector((0, 0, -20.0)), Vector((rng.uniform(-.05, .05), rng.uniform(-.05, .05), 1)), height, trunk_r, 0, crown)
    return join(name, [bark.object(name + "_bark", M["Bark"]), leaves.object(name + "_leaves", M[leaf])])


def tree_a(M):
    """Old broadleaf tree, about 17 m, heavy limbs and a wide crown that starts high. Origin: base of the trunk."""
    spec = {"rings": (9, 6, 4, 3), "sides": (12, 8, 6, 4), "wobble": (0.05, 0.14, 0.2, 0.25), "lift": (0.02, 0.10, 0.08, 0.02),
            "taper": 0.62, "children": (7, 4, 3), "from": (0.5, 0.3, 0.25), "angle": (62, 48, 45), "ratio": (0.42, 0.5, 0.5),
            "thin": (0.5, 0.55, 0.55), "leaves": 7, "leaf_size": 140.0}
    return _tree("tree_a", M, 11, 1300.0, 36.0, spec)


def tree_b(M):
    """Spreading tree, about 11 m, with limbs starting low. Origin: base of the trunk."""
    spec = {"rings": (7, 6, 4, 3), "sides": (10, 8, 6, 4), "wobble": (0.09, 0.16, 0.2, 0.25), "lift": (0.02, 0.07, 0.05, 0.0),
            "taper": 0.66, "children": (8, 4, 3), "from": (0.32, 0.3, 0.25), "angle": (70, 50, 45), "ratio": (0.5, 0.5, 0.5),
            "thin": (0.5, 0.55, 0.55), "leaves": 7, "leaf_size": 130.0}
    return _tree("tree_b", M, 23, 850.0, 30.0, spec)


def tree_c(M):
    """Tall slender tree, about 21 m, bare trunk and a small crown at the very top. Origin: base of the trunk."""
    spec = {"rings": (12, 5, 4, 3), "sides": (10, 6, 5, 4), "wobble": (0.035, 0.14, 0.2, 0.25), "lift": (0.02, 0.12, 0.1, 0.03),
            "taper": 0.6, "children": (6, 3, 3), "from": (0.72, 0.3, 0.25), "angle": (55, 46, 45), "ratio": (0.26, 0.5, 0.5),
            "thin": (0.48, 0.55, 0.55), "leaves": 7, "leaf_size": 115.0}
    return _tree("tree_c", M, 37, 1750.0, 24.0, spec)


def shrub(M):
    """Woody undergrowth, about 2.5 m. Origin: centre at ground level."""
    spec = {"rings": (4, 4, 3), "sides": (6, 5, 4), "wobble": (0.15, 0.2, 0.25), "lift": (0.0, 0.05, 0.0),
            "taper": 0.6, "children": (7, 3), "from": (0.12, 0.3), "angle": (55, 45), "ratio": (0.75, 0.55),
            "thin": (0.6, 0.6), "leaves": 5, "leaf_size": 75.0}
    return _tree("shrub", M, 51, 170.0, 5.0, spec)


# ================================================================== bamboo, fern, taro
def bamboo(M):
    """Bamboo clump: 14 jointed culms up to 11 m, fanning out, leafy from the middle up. Origin: clump centre at ground level."""
    rng = random.Random(5)
    culms, leaves = Part(), Part()
    for i in range(14):
        ang = rng.uniform(0, math.tau)
        out = Vector((math.cos(ang), math.sin(ang), 0.0))
        foot = out * rng.uniform(6.0, 48.0)
        height = rng.uniform(650.0, 1100.0)
        lean = rng.uniform(0.10, 0.34)
        r0 = rng.uniform(3.6, 5.2)
        joint = rng.uniform(34.0, 44.0)
        pts, radii = [], []
        n = int(height / joint)
        for k in range(n + 1):
            s = k / n
            p = foot + out * (height * lean * s * s) + Vector((0, 0, height * s))   # arching outward
            r = r0 * (1.0 - 0.75 * s)
            if 0 < k < n:                                   # the ring at each joint
                up = Vector((0, 0, 1.2))
                pts += [p - up, p, p + up]
                radii += [r, r * 1.22, r]
            else:
                pts.append(p)
                radii.append(r)
            if s > 0.42 and k < n and k % 2 == 0:           # leafy side twigs
                side = _perp(Vector((0, 0, 1)), rng.uniform(0, math.tau))
                tip = p + side * rng.uniform(70, 120) + Vector((0, 0, rng.uniform(10, 45)))
                culms.tube([p, p.lerp(tip, 0.5) + Vector((0, 0, 8)), tip], [0.8, 0.6, 0.3], 4, cap=False)
                for _ in range(2):
                    normal = (side * 0.3 + Vector((rng.uniform(-.4, .4), rng.uniform(-.4, .4), 1))).normalized()
                    right = _perp(normal, rng.uniform(0, math.tau))
                    size = rng.uniform(70, 105)
                    leaves.card(p.lerp(tip, rng.uniform(0.4, 0.9)) - normal.cross(right) * size * 0.3, right, normal.cross(right), size, size,
                                normal=(side * 0.5 + Vector((0, 0, 1))).normalized())
        culms.tube(pts, radii, 6)
    return join("bamboo", [culms.object("bamboo_culms", M["Bamboo"]), leaves.object("bamboo_leaves", M["LeafBamboo"])])


def fern(M):
    """Ground fern, 14 arching fronds, about 1.2 m tall and 2.4 m across. Origin: crown at ground level."""
    rng = random.Random(9)
    fronds = Part()
    for i in range(14):
        ang = i * math.tau / 14 + rng.uniform(-0.2, 0.2)
        out = Vector((math.cos(ang), math.sin(ang), 0.0))
        length = rng.uniform(110.0, 165.0)
        rise = rng.uniform(0.45, 0.75)
        path = []
        for k in range(7):
            s = k / 6
            path.append(out * (length * 0.8 * s) + Vector((0, 0, 6 + length * rise * math.sin(math.pi * s * 0.8))))
        right = out.cross(Vector((0, 0, 1)))
        fronds.strip(path, right, lambda s: 46.0, normal_bias=Vector((0, 0, 1)))
    return join("fern", [fronds.object("fern_fronds", M["Fern"])])


def taro(M):
    """Keladi / taro: 8 large heart-shaped leaves on long stalks, about 1.5 m. Origin: base at ground level."""
    rng = random.Random(13)
    stalks, blades = Part(), Part()
    for i in range(8):
        ang = i * math.tau / 8 + rng.uniform(-0.3, 0.3)
        out = Vector((math.cos(ang), math.sin(ang), 0.0))
        height = rng.uniform(85.0, 150.0)
        reach = rng.uniform(25.0, 70.0)
        tip = out * reach + Vector((0, 0, height))
        mid = out * (reach * 0.25) + Vector((0, 0, height * 0.55))
        stalks.tube([Vector((0, 0, 0)) + out * 4, mid, tip], [2.4, 1.8, 1.2], 6, cap=False)
        size = rng.uniform(60.0, 95.0)
        droop = rng.uniform(0.45, 0.8)
        # the blade hangs from the stalk: its top (v = 1) points down and outward
        path = []
        for k in range(5):
            s = k / 4
            along = (s - 0.3) * size
            path.append(tip - out * along * (-1.0) * 0.0 + out * along + Vector((0, 0, -droop * size * max(s - 0.3, -0.1) ** 1.0 * 0.9 - (4 * (s - 0.3) ** 2) * 6)))
        right = out.cross(Vector((0, 0, 1)))
        blades.strip(path, right, lambda s: size * 0.9, normal_bias=(out * 0.4 + Vector((0, 0, 1))).normalized())
    return join("taro", [stalks.object("taro_stalks", M["Stem"]), blades.object("taro_blades", M["Taro"])])


# ================================================================== window, roofs, fence
def window_open(M):
    """Glazed window behind iron bars with its louvred shutters swung open outside, 120 x 140 cm.
    Origin: bottom centre, on the room-side wall face. The room side is -Y, the garden is +Y (wall 20 cm thick)."""
    W, H, face, depth = 120.0, 140.0, 8.0, 20.0
    parts = [
        box("frame_l", (face, depth, H), (-W / 2 + face / 2, depth / 2, H / 2), M["Wood"], bevel=0.5),
        box("frame_r", (face, depth, H), (W / 2 - face / 2, depth / 2, H / 2), M["Wood"], bevel=0.5),
        box("frame_top", (W, depth, face), (0, depth / 2, H - face / 2), M["Wood"], bevel=0.5),
        box("sill", (W + 10, depth + 8, 6.0), (0, depth / 2 - 3, 3.0), M["Wood"], bevel=0.8),
        box("sill_out", (W + 16, 7.0, 4.0), (0, depth + 2.0, 1.0), M["Plaster"], bevel=0.4),
    ]
    z0, z1 = 6.0, H - face
    inner_w = W - 2 * face
    for side in (-1, 1):                                  # two glazed leaves, six panes each
        cx, lw = side * inner_w / 4, inner_w / 2
        for sx in (-1, 1):
            parts.append(box(f"sash_stile_{side}_{sx}", (4.0, 3.0, z1 - z0), (cx + sx * (lw / 2 - 2.0), 9.0, (z0 + z1) / 2), M["Wood"], bevel=0.2))
        for k in range(4):
            z = z0 + 2.0 + k * (z1 - z0 - 4.0) / 3
            parts.append(box(f"sash_rail_{side}_{k}", (lw - 8.0, 3.0, 4.0 if k in (0, 3) else 2.2), (cx, 9.0, z), M["Wood"], bevel=0.2))
        parts.append(box(f"sash_mullion_{side}", (2.2, 3.0, z1 - z0 - 8.0), (cx, 9.0, (z0 + z1) / 2), M["Wood"], bevel=0.2))
        parts.append(box(f"pane_{side}", (lw - 8.0, 0.4, z1 - z0 - 8.0), (cx, 9.0, (z0 + z1) / 2), M["WindowGlass"], bevel=0))
    parts.append(cyl("espagnolette", 0.6, z1 - z0 - 10, (0, 7.0, (z0 + z1) / 2), M["Iron"], axis="Z", verts=8, bevel=0))
    parts.append(box("latch", (7.0, 1.2, 2.0), (2.0, 6.6, (z0 + z1) / 2), M["Iron"], bevel=0.2))
    for i in range(5):                                     # iron bars on the room side
        x = -W / 2 + face + (i + 0.5) * inner_w / 5
        parts.append(cyl(f"bar_{i}", 0.9, H - face - 6, (x, 1.6, (z0 + z1) / 2), M["Iron"], axis="Z", verts=10, bevel=0))
    for z in (z0 + 28, z1 - 28):
        parts.append(box(f"crossbar_{z}", (inner_w, 0.8, 3.0), (0, 1.6, z), M["Iron"], bevel=0))
    leaf_w = inner_w / 2
    for side in (-1, 1):                                   # shutters folded back against the outside wall
        cx, y = side * (W / 2 + leaf_w / 2 + 1.0), depth + 2.5
        for sx in (-1, 1):
            parts.append(box(f"leaf_stile_{side}_{sx}", (5.0, 3.5, z1 - z0), (cx + sx * (leaf_w / 2 - 2.5), y, (z0 + z1) / 2), M["PaintedWood"], bevel=0.3))
        for z in (z0 + 3, z1 - 3, (z0 + z1) / 2):
            parts.append(box(f"leaf_rail_{side}_{z}", (leaf_w - 10, 3.5, 6.0), (cx, y, z), M["PaintedWood"], bevel=0.3))
        for i in range(20):
            z = z0 + 7 + i * (z1 - z0 - 14) / 19
            if abs(z - (z0 + z1) / 2) >= 4.5:
                parts.append(box(f"slat_{side}_{i}", (leaf_w - 10, 4.6, 0.8), (cx, y, z), M["PaintedWood"], bevel=0, rot=(-38.0, 0.0, 0.0)))
        for z in (z0 + 20, z1 - 20):                       # strap hinges
            parts.append(box(f"hinge_{side}_{z}", (14.0, 0.6, 3.0), (side * (W / 2 + 6.0), depth + 4.6, z), M["Iron"], bevel=0.1))
    return join("window_open", parts)


TILE = 140.0     # cm of roof covered by one repeat of the tile texture


def _slope(part, origin, u_axis, v_axis, outline):
    """One roof plane. outline = (u, v) corners counter-clockwise seen from outside; UVs follow the slope."""
    pts = [origin + u_axis * u + v_axis * v for u, v in outline]
    verts = [part.bm.verts.new(p * CM) for p in pts]
    face = part.bm.faces.new(verts)
    for loop, (u, v) in zip(face.loops, outline):
        loop[part.uv].uv = (u / TILE, v / TILE)


def _caps(part, a, b, radius=11.0, lap=38.0):
    """Row of half-round ridge tiles from a to b, each overlapping the next."""
    n = max(int((b - a).length / lap), 1)
    for i in range(n):
        p0, p1 = a.lerp(b, i / n), a.lerp(b, (i + 1.12) / n)
        part.tube([p0, p1], [radius, radius * 0.86], 8, cap=True)


def roof_main(M):
    """Hip roof (limasan) over the two rooms: 1420 x 800 cm at the eaves, ridge 250 cm above them, with ridge
    and hip tiles, fascia boards and rafter tails. Origin: centre of the eaves rectangle, at eaves height."""
    hx, hy, rise = 710.0, 400.0, 250.0
    rx = hx - hy
    ls = math.hypot(hy, rise)
    tiles, caps, wood = Part(), Part(), Part()
    X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
    _slope(tiles, Vector((0, -hy, 0)), X, Vector((0, hy, rise)) / ls, [(-hx, 0), (hx, 0), (rx, ls), (-rx, ls)])
    _slope(tiles, Vector((0, hy, 0)), -X, Vector((0, -hy, rise)) / ls, [(-hx, 0), (hx, 0), (rx, ls), (-rx, ls)])
    _slope(tiles, Vector((hx, 0, 0)), Y, Vector((-hy, 0, rise)) / ls, [(-hy, 0), (hy, 0), (0, ls)])
    _slope(tiles, Vector((-hx, 0, 0)), -Y, Vector((hy, 0, rise)) / ls, [(-hy, 0), (hy, 0), (0, ls)])
    up = Vector((0, 0, 4.0))
    _caps(caps, Vector((-rx, 0, rise)) + up, Vector((rx, 0, rise)) + up)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _caps(caps, Vector((sx * hx, sy * hy, 0)) + up, Vector((sx * rx, 0, rise)) + up)
    # fascia boards under the eaves, a boarded soffit, and the ends of the rafters
    for y in (-hy, hy):
        wood.box((2 * hx, 3.0, 16.0), (0, y * (1 - 2.0 / hy), -9.0))
    for x in (-hx, hx):
        wood.box((3.0, 2 * hy, 16.0), (x * (1 - 2.0 / hx), 0, -9.0))
    wood.box((2 * hx - 8, 2 * hy - 8, 2.0), (0, 0, -16.0))
    for i in range(int(2 * hx / 60) + 1):
        x = -hx + 20 + i * 60.0
        if x < hx - 10:
            for y in (-hy, hy):
                wood.box((6.0, 22.0, 9.0), (x, y * (1 - 13.0 / hy), -22.0))
    for i in range(int(2 * hy / 60) + 1):
        y = -hy + 20 + i * 60.0
        if y < hy - 10:
            for x in (-hx, hx):
                wood.box((22.0, 6.0, 9.0), (x * (1 - 13.0 / hx), y, -22.0))
    return join("roof_main", [tiles.object("roof_tiles", M["RoofTile"]), caps.object("roof_caps", M["RoofTile"]), wood.object("roof_wood", M["Wood"])])


def roof_corridor(M):
    """Gable roof over the walled passage to the gate: 320 x 1060 cm, ridge 110 cm up, running along Y, with
    ridge tiles, fascia and brick gable ends. Origin: centre of the eaves rectangle, at eaves height."""
    hx, hy, rise = 160.0, 530.0, 110.0
    ls = math.hypot(hx, rise)
    tiles, caps, wood, gable = Part(), Part(), Part(), Part()
    Y = Vector((0, 1, 0))
    _slope(tiles, Vector((hx, 0, 0)), Y, Vector((-hx, 0, rise)) / ls, [(-hy, 0), (hy, 0), (hy, ls), (-hy, ls)])
    _slope(tiles, Vector((-hx, 0, 0)), -Y, Vector((hx, 0, rise)) / ls, [(-hy, 0), (hy, 0), (hy, ls), (-hy, ls)])
    _caps(caps, Vector((0, -hy, rise + 4)), Vector((0, hy, rise + 4)))
    for x in (-hx, hx):
        wood.box((3.0, 2 * hy, 14.0), (x * (1 - 2.0 / hx), 0, -8.0))
    wood.box((2 * hx - 8, 2 * hy - 8, 2.0), (0, 0, -14.0))
    for y in (-hy + 12.0, hy - 12.0):                       # triangular gable walls
        a, b, c = Vector((-hx + 14, y, -2)), Vector((hx - 14, y, -2)), Vector((0, y, rise - 10))
        gable.quad(a, b, c, c, uvs=((0, 0), (1, 0), (0.5, 0.4), (0.5, 0.4)))
        gable.quad(b, a, c, c, uvs=((0, 0), (1, 0), (0.5, 0.4), (0.5, 0.4)))
    return join("roof_corridor", [tiles.object("c_tiles", M["RoofTile"]), caps.object("c_caps", M["RoofTile"]),
                                  wood.object("c_wood", M["Wood"]), gable.object("c_gable", M["Brick"])])


def fence_section(M):
    """Yard fence, one 300 cm bay: brick plinth 55 cm high, iron pickets with spear heads to 205 cm, two rails.
    Origin: centre of the bay at ground level; it runs along X."""
    L = 300.0
    parts = [box("plinth", (L, 24.0, 55.0), (0, 0, 27.5), M["Brick"], bevel=0.6),
             box("coping", (L, 30.0, 6.0), (0, 0, 58.0), M["Plaster"], bevel=0.8)]
    for z in (78.0, 178.0):
        parts.append(box(f"rail_{z}", (L, 3.0, 4.0), (0, 0, z), M["Iron"], bevel=0.2))
    n = 19
    for i in range(n):
        x = -L / 2 + (i + 0.5) * L / n
        parts.append(cyl(f"picket_{i}", 1.1, 132.0, (x, 0, 61.0 + 66.0), M["Iron"], axis="Z", verts=6, bevel=0))
        parts.append(cyl(f"spear_{i}", 2.2, 12.0, (x, 0, 61.0 + 132.0 + 6.0), M["Iron"], axis="Z", verts=6, bevel=0, radius2=0.1))
        parts.append(cyl(f"collar_{i}", 1.8, 2.0, (x, 0, 61.0 + 131.0), M["Iron"], axis="Z", verts=6, bevel=0))
    return join("fence_section", parts)


def fence_pillar(M):
    """Brick pillar between fence bays, 44 x 44 x 225 cm, plastered cap with a pyramid top. Origin: centre at ground level."""
    parts = [box("shaft", (44.0, 44.0, 205.0), (0, 0, 102.5), M["Brick"], bevel=0.8),
             box("base", (52.0, 52.0, 22.0), (0, 0, 11.0), M["Brick"], bevel=0.8),
             box("cap", (56.0, 56.0, 9.0), (0, 0, 209.5), M["Plaster"], bevel=1.0),
             cyl("pyramid", 34.0, 16.0, (0, 0, 222.0), M["Plaster"], axis="Z", verts=4, bevel=0, radius2=3.0)]
    parts[-1].rotation_euler = (0, 0, math.radians(45))
    return join("fence_pillar", parts)


# ================================================================== grass and the far ridge
def grass_patch(M):
    """Wild grass (alang-alang), a 3 x 3 m patch of about 70 tufts, 35 to 80 cm tall. Origin: centre at ground level."""
    rng = random.Random(21)
    blades = Part()
    up = Vector((0, 0, 1))
    for _ in range(70):
        at = Vector((rng.uniform(-150, 150), rng.uniform(-150, 150), -3.0))
        height, width = rng.uniform(35.0, 80.0), rng.uniform(40.0, 70.0)
        ang = rng.uniform(0, math.pi)
        lean = Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 1.0)).normalized()
        for turn in (0.0, math.pi / 2):                       # two crossed cards per tuft
            right = Vector((math.cos(ang + turn), math.sin(ang + turn), 0.0))
            blades.card(at, right, lean, width, height, normal=up)
    return join("grass_patch", [blades.object("grass_blades", M["Grass"])])


def _stone(part, rng, size, at, detail=4):
    """One stone into `part`: a sphere pushed in and out by smooth noise, wider than tall, a third of it buried."""
    from mathutils import noise

    geom = bmesh.ops.create_icosphere(part.bm, subdivisions=detail, radius=1.0)
    shift = Vector((rng.uniform(0, 60), rng.uniform(0, 60), rng.uniform(0, 60)))
    turn = Matrix.Rotation(rng.uniform(0, math.tau), 3, "Z")
    for v in geom["verts"]:
        d = v.co.normalized()
        bump = 1.0 + 0.30 * noise.noise(d * 1.2 + shift) + 0.13 * noise.noise(d * 3.1 + shift) + 0.04 * noise.noise(d * 8.0 + shift)
        flat = d.z if d.z > 0 else d.z * 0.55                              # a flatter underside
        local = turn @ Vector((d.x * size[0] / 2, d.y * size[1] / 2, flat * size[2] / 2))
        v.co = (local * bump + Vector((at[0], at[1], size[2] * 0.18))) * CM
    for face in {f for v in geom["verts"] for f in v.link_faces}:
        face.smooth = True


def rock_a(M):
    """Boulder, about 110 x 85 x 60 cm, rounded by the rain. Origin: centre at ground level."""
    part = Part()
    _stone(part, random.Random(31), (115.0, 88.0, 78.0), (0.0, 0.0))
    return join("rock_a", [part.object("rock_a_stone", M["Rock"])])


def rock_b(M):
    """A lower, longer boulder with a second stone leaning on it. Origin: centre at ground level."""
    rng = random.Random(47)
    part = Part()
    _stone(part, rng, (150.0, 95.0, 62.0), (0.0, 0.0))
    _stone(part, rng, (62.0, 55.0, 44.0), (78.0, 34.0))
    return join("rock_b", [part.object("rock_b_stone", M["Rock"])])


def rock_small(M):
    """Seven loose stones, fist to football size, scattered over about a metre. Origin: centre at ground level."""
    rng = random.Random(53)
    part = Part()
    for _ in range(7):
        w = rng.uniform(11.0, 30.0)
        _stone(part, rng, (w, w * rng.uniform(0.65, 0.95), w * rng.uniform(0.45, 0.7)), (rng.uniform(-55, 55), rng.uniform(-55, 55)), detail=2)
    return join("rock_small", [part.object("rock_small_stones", M["Rock"])])


def root_a(M):
    """Buttress roots of a forest tree: five roots leaving the trunk, snaking over the ground and diving into it
    one and a half to three metres out. Origin: the middle of the trunk at ground level."""
    rng = random.Random(61)
    part = Part()
    for i in range(5):
        heading = math.tau * i / 5 + rng.uniform(-0.35, 0.35)
        length = rng.uniform(150.0, 300.0)
        pts, radii = [], []
        steps = 9
        side = rng.uniform(-1.0, 1.0)
        for k in range(steps + 1):
            s = k / steps
            bend = heading + side * 0.5 * math.sin(s * math.pi * 1.3) + rng.uniform(-0.06, 0.06)
            reach = 14.0 + s * length
            rise = 30.0 * (1.0 - s) ** 2.2 + 5.0 * math.sin(s * math.pi) - 9.0 * s      # high at the trunk, under the soil at the tip
            pts.append(Vector((math.cos(bend) * reach, math.sin(bend) * reach, rise)))
            radii.append(13.0 * (1.0 - s) ** 1.3 + 2.2)
        part.tube(pts, radii, 8)
    return join("root_a", [part.object("root_a_roots", M["Bark"])])


def leaf_litter(M):
    """Fallen leaves: about 130 dry leaves lying on a 3 x 3 m patch, a few curled up off the ground.
    Origin: centre at ground level."""
    rng = random.Random(67)
    part = Part()
    up = Vector((0, 0, 1))
    for _ in range(130):
        at = Vector((rng.gauss(0.0, 85.0), rng.gauss(0.0, 85.0), rng.uniform(0.8, 2.6)))
        ang = rng.uniform(0, math.tau)
        right = Vector((math.cos(ang), math.sin(ang), 0.0))
        along = Vector((-math.sin(ang), math.cos(ang), rng.choice((0.0, 0.0, 0.0, 0.12, 0.3))))       # most lie flat
        length = rng.uniform(13.0, 24.0)
        part.card(at, right, along, length * rng.uniform(0.45, 0.6), length, normal=up)
    return join("leaf_litter", [part.object("leaf_litter_leaves", M["LeafDry"])])


def clock_face(M):
    """Dial for the grandfather clock: an enamel disc 31 cm across with its two hands, stopped at three minutes
    to twelve. It faces -Y; origin: the centre of the dial, on its back."""
    part = Part()
    radius, segments = 15.5, 64
    rim = [Vector((math.cos(math.tau * k / segments) * radius, 0.0, math.sin(math.tau * k / segments) * radius)) for k in range(segments)]
    verts = [part.bm.verts.new(p * CM) for p in rim]
    face = part.bm.faces.new(list(reversed(verts)))                 # wound to face -Y
    for loop in face.loops:
        x, z = loop.vert.co.x / CM, loop.vert.co.z / CM
        loop[part.uv].uv = (0.5 + x / radius * 0.48, 0.5 + z / radius * 0.48)       # the dial fills 96% of the picture
    disc = part.object("clock_face_disc", M["ClockFace"])
    pieces = [disc]
    for name, length, width, minutes in (("hour", 8.5, 1.5, 11.95 * 60.0 / 12.0), ("minute", 12.5, 1.0, 57.0)):
        angle = math.tau * minutes / 60.0                           # clockwise from twelve, seen from the front (-Y)
        hand = box(f"clock_hand_{name}", (width, 0.25, length), (0.0, -0.45 if name == "hour" else -0.75, length / 2.0 - 1.2), M["Iron"], bevel=0.05)
        hand.rotation_euler = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()
        turn = Matrix.Rotation(angle, 4, "Y")                       # about the axis through the dial; +angle turns twelve toward three as seen from -Y
        hand.matrix_world = turn @ hand.matrix_world
        pieces.append(hand)
    pieces.append(cyl("clock_boss", 1.3, 1.0, (0.0, -0.5, 0.0), M["Iron"], axis="Y", verts=16, bevel=0.1))
    return join("clock_face", pieces)


def hill_ring(M):
    """Wooded ridge all around the clearing, so the level has no visible edge: a ring from 75 m to 190 m out,
    rising to about 16 m with an uneven crest. Origin: centre of the ring at ground level."""
    rng = random.Random(4)
    segs, rows = 72, 7
    radii = [7000.0, 8200.0, 9800.0, 11800.0, 14000.0, 16500.0, 19000.0]
    heights = [-120.0, 380.0, 1100.0, 1750.0, 1900.0, 1500.0, 1000.0]
    crest = [1.0 + 0.28 * math.sin(3 * a + 0.4) + 0.18 * math.sin(7 * a + 2.0) + rng.uniform(-0.08, 0.08) for a in (math.tau * k / segs for k in range(segs))]
    ridge = Part()
    grid = []
    for i in range(rows):
        ring = []
        for k in range(segs):
            a = math.tau * k / segs
            r = radii[i] * (1.0 + 0.05 * math.sin(5 * a + i))
            ring.append(Vector((math.cos(a) * r, math.sin(a) * r, heights[i] * (crest[k] if i else 1.0))))
        grid.append(ring)
    for i in range(rows - 1):
        for k in range(segs):
            # wound so the faces look up and inward, toward the clearing (the other way round they are culled and the sky shows through)
            ridge.quad(grid[i][k], grid[i + 1][k], grid[i + 1][(k + 1) % segs], grid[i][(k + 1) % segs])
    bmesh.ops.remove_doubles(ridge.bm, verts=ridge.bm.verts, dist=0.001)
    for face in ridge.bm.faces:
        face.smooth = True
    return join("hill_ring", [ridge.object("hill", M["Hill"])])


# ================================================================== the apparition
def kuntilanak(M):
    """The woman in white: long stained gown with no feet under it, arms hanging in wide sleeves, pale hands,
    head bowed, black hair down to the waist and over the face. About 172 cm; she hovers a hand above the floor.
    Origin: on the floor under her; her front is -Y."""
    rng = random.Random(1988)
    gown, skin, hair, dark, nails = Part(), Part(), Part(), Part(), Part()

    # gown: rings from hem to neck, pleated more toward the hem, wider across the shoulders than deep.
    # Unwrapped as a cylinder for the painted texture: u around the body (front at 0.75), v from hem to neck.
    profile = [(9.0, 35.0, 1.0, 1.0, 0.13), (22.0, 31.0, 1.0, 1.0, 0.12), (42.0, 27.0, 1.0, 1.0, 0.10), (70.0, 22.0, 1.0, 1.0, 0.07),
               (98.0, 17.5, 1.05, 0.95, 0.04), (116.0, 13.5, 1.1, 0.85, 0.02), (130.0, 14.8, 1.18, 0.82, 0.015),
               # shoulders: a rounded slope from the upper arm up into the neck, not a shelf
               (138.0, 15.3, 1.24, 0.78, 0.01), (143.0, 15.0, 1.25, 0.76, 0.006), (146.5, 13.6, 1.22, 0.78, 0.0),
               (149.0, 11.2, 1.16, 0.82, 0.0), (151.0, 8.6, 1.08, 0.88, 0.0), (152.6, 6.4, 1.02, 0.94, 0.0),
               (154.0, 5.2, 1.0, 1.0, 0.0), (156.0, 4.6, 1.0, 1.0, 0.0)]
    segs, folds = 36, 9
    z_lo, z_hi = profile[0][0], profile[-1][0]
    phase = [rng.uniform(0, math.tau) for _ in profile]
    rings = []
    for i, (z, r, sx, sy, pleat) in enumerate(profile):
        ring = []
        for k in range(segs):
            a = math.tau * k / segs
            rr = r * (1.0 + pleat * math.sin(folds * a + phase[min(i, 3)]) + pleat * 0.5 * math.sin(3 * a + 1.3))
            zz = z + (rng.uniform(-4.0, 3.0) if i == 0 else 0.0)                 # ragged hem
            ring.append(Vector((math.cos(a) * rr * sx, math.sin(a) * rr * sy, zz)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        v0, v1 = (profile[i][0] - z_lo) / (z_hi - z_lo), (profile[i + 1][0] - z_lo) / (z_hi - z_lo)
        for k in range(segs):
            u0, u1 = k / segs, (k + 1) / segs
            gown.quad(rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k],
                      uvs=((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
    bmesh.ops.remove_doubles(gown.bm, verts=gown.bm.verts, dist=0.0005)      # weld the rings so the cloth shades as one surface
    for face in gown.bm.faces:
        face.smooth = True

    hands = []
    # arms in wide sleeves, hanging a little forward. The sleeves take a clean strip of the cloth, ending in the stained band.
    for side in (-1, 1):
        shoulder = Vector((side * 18.0, 0.0, 140.5))
        elbow = Vector((side * 22.5, -1.5, 116.0))
        cuff = Vector((side * 23.5, -5.0, 88.0))
        u = 0.08 if side < 0 else 0.42
        # a rounded shoulder under the cloth, then the sleeve hanging from it
        made = bmesh.ops.create_uvsphere(gown.bm, u_segments=18, v_segments=12, radius=6.9 * CM, calc_uvs=True,
                                         matrix=Matrix.Translation(Vector((side * 16.6, 0.0, 141.6)) * CM) @ Matrix.Diagonal((1.0, 0.96, 0.92, 1.0)))
        for face in {f for v in made["verts"] for f in v.link_faces}:
            face.smooth = True
            for loop in face.loops:                                           # a clean patch of the cloth
                loop[gown.uv].uv = (u + 0.02 + loop[gown.uv].uv.x * 0.10, 0.88 + loop[gown.uv].uv.y * 0.06)
        gown.tube([shoulder + Vector((0, 0, 1.0)), shoulder.lerp(elbow, 0.25), shoulder.lerp(elbow, 0.6) + Vector((side * 0.8, 0, 0)), elbow, elbow.lerp(cuff, 0.5), cuff],
                  [5.6, 5.9, 5.8, 5.9, 6.6, 7.8], 16, cap=False, uv_box=(u, u + 0.16, 0.90, 0.50))

        # hand: wrist, a flat palm turned toward the thigh, four jointed fingers and a thumb, long dark nails
        inward = Vector((-side, 0.0, 0.0))
        wrist = cuff + Vector((0, -0.3, 4.0))
        palm_top = cuff + Vector((0, -0.8, -3.5))
        palm_c = palm_top + Vector((0, -0.5, -4.2))
        skin.tube([wrist, palm_top], [2.1, 2.5], 10, cap=False)
        palm = sphere(f"palm_{side}", 4.3, tuple(palm_c), M["Skin"], scale=(0.42, 0.95, 1.12))
        palm.name = f"palm_{side}"
        extra = [palm]
        for f in range(4):
            across = (f - 1.5) * 1.75                                           # spread along the palm, front to back
            base = palm_c + Vector((0, across, -3.9 + abs(f - 1.5) * 0.5))
            lengths = [l * (1.0 - 0.1 * abs(f - 1.2)) for l in (3.9, 2.8, 2.3)]
            curl = rng.uniform(0.10, 0.26)
            pts, radii, p, ang = [base], [0.95], base.copy(), 0.05
            for seg, length in enumerate(lengths):
                ang += curl
                d = Vector((inward.x * math.sin(ang), -0.06 * (f - 1.5), -math.cos(ang))).normalized()
                p = p + d * length
                pts.append(p.copy())
                radii.append(0.86 - 0.14 * (seg + 1))
                if seg < 2:                                                   # knuckle: a slight swelling
                    pts.append(p + d * 0.35)
                    radii.append(0.92 - 0.14 * (seg + 1))
            skin.tube(pts, radii, 8)
            nails.tube([p - d * 0.4, p + d * 1.1, p + d * 2.6], [0.5, 0.42, 0.06], 6)
        t0 = palm_c + Vector((0, -3.4, 1.6))
        t1 = t0 + Vector((inward.x * 0.8, -2.6, -2.4))
        t2 = t1 + Vector((inward.x * 0.9, -0.9, -2.6))
        skin.tube([t0, t1, t1 + (t2 - t1) * 0.12, t2], [1.15, 0.95, 1.0, 0.6], 8)
        nails.tube([t2 - (t2 - t1).normalized() * 0.3, t2 + (t2 - t1).normalized() * 2.0], [0.5, 0.06], 6)
        hands.extend(extra)

    # neck and bowed head
    head_c = Vector((0.0, -3.5, 162.0))
    skin.tube([Vector((0, 0, 151.0)), Vector((0, -1.5, 157.0))], [4.2, 3.8], 10, cap=False)
    head = sphere("head", 9.3, tuple(head_c), M["Skin"], scale=(0.86, 0.98, 1.12))
    for side in (-1, 1):                                                         # hollow eyes and an open mouth, mostly under the hair
        dark.tube([head_c + Vector((side * 3.3, -8.2, 1.2)), head_c + Vector((side * 3.3, -9.3, 1.0))], [1.9, 1.6], 8)
    dark.tube([head_c + Vector((0, -8.0, -5.2)), head_c + Vector((0, -9.0, -5.6))], [1.9, 1.3], 8)

    # hair: a cap over the skull and long locks, some hanging straight down in front of the face
    cap = sphere("hair_cap", 9.9, (head_c.x, head_c.y + 0.6, head_c.z + 1.2), M["Hair"], scale=(0.9, 1.02, 1.12))
    locks = 86
    for i in range(locks):
        a = math.tau * i / locks + rng.uniform(-0.05, 0.05)
        out = Vector((math.cos(a), math.sin(a), 0.0))
        front = out.y < -0.35
        top = head_c + Vector((out.x * 5.0, out.y * 5.5, 10.0))
        brow = head_c + Vector((out.x * 9.3, out.y * 10.4, 3.5))
        length = rng.uniform(52.0, 78.0) if not front else rng.uniform(38.0, 62.0)
        spread = 10.5 if front else 15.5
        path = [top, brow]
        for k in range(1, 6):
            t = k / 5
            sway = Vector((rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), 0.0)) * t
            path.append(head_c + out * (10.2 + (spread - 10.2) * min(t * 2.0, 1.0)) + sway + Vector((0, -1.5 * t if front else 0.0, 3.5 - length * t)))
        right = out.cross(Vector((0, 0, 1)))
        width = rng.uniform(3.4, 4.8)
        hair.strip(path, right, lambda s, w=width: w * (1.0 - 0.72 * s), normal_bias=out)
    return join("kuntilanak", [gown.object("k_gown", M["Gown"]), skin.object("k_skin", M["Skin"]), nails.object("k_nails", M["Nail"]),
                               head, dark.object("k_dark", M["Hollow"]), cap, hair.object("k_hair", M["Hair"])] + hands)


BUILDERS = {"kuntilanak": kuntilanak, "grass_patch": grass_patch, "hill_ring": hill_ring, "window_open": window_open, "roof_main": roof_main, "roof_corridor": roof_corridor,
            "fence_section": fence_section, "fence_pillar": fence_pillar,
            "tree_a": tree_a, "tree_b": tree_b, "tree_c": tree_c, "shrub": shrub, "bamboo": bamboo, "fern": fern, "taro": taro,
            "clock_face": clock_face, "rock_a": rock_a, "rock_b": rock_b, "rock_small": rock_small, "root_a": root_a, "leaf_litter": leaf_litter}


def build_all(do_export=True, only=None):
    reset()
    M = materials()
    x = 0.0
    for name, builder in BUILDERS.items():
        if only and name not in only:
            continue
        obj = builder(M)
        lo, hi = size_cm(obj)
        print(f"{name}: min {lo} max {hi} cm, {sum(len(p.vertices) - 2 for p in obj.data.polygons)} tris, materials {[m.name for m in obj.data.materials]}")
        if do_export:
            print("  ->", export(obj))
        obj.location.x = (x - lo[0]) * CM
        x += (hi[0] - lo[0]) + 120.0


# ================================================================== leaf textures
def _leaf_outline(length, width, steps=10):
    left, right = [], []
    for i in range(steps + 1):
        t = i / steps
        w = width * (math.sin(math.pi * t) ** 0.7) * (1.0 - 0.35 * t)
        left.append((-w, length * t))
        right.append((w, length * t))
    return right + list(reversed(left[1:-1]))


def _flat(name, outline, loc, angle, material, z):
    mesh = bpy.data.meshes.new(name)
    ca, sa = math.cos(angle), math.sin(angle)
    verts = [(loc[0] + x * ca - y * sa, loc[1] + x * sa + y * ca, z) for x, y in outline]
    mesh.from_pydata(verts, [], [tuple(range(len(verts)))])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def _flat_colour(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    m.node_tree.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def _atlas_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 1.0
    cam.location = (0.5, 0.5, 5.0)
    scene.collection.objects.link(cam)
    scene.camera = cam
    greens = [_flat_colour(f"g{i}", c) for i, c in enumerate(((0.10, 0.22, 0.06), (0.07, 0.17, 0.05), (0.13, 0.25, 0.07), (0.06, 0.14, 0.05)))]
    twig = _flat_colour("twig", (0.10, 0.07, 0.04))
    vein = _flat_colour("vein", (0.20, 0.33, 0.12))
    return scene, greens, twig, vein


def _render(scene, name):
    os.makedirs(ATLAS_DIR, exist_ok=True)
    scene.render.filepath = os.path.join(ATLAS_DIR, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("atlas", scene.render.filepath)


def atlas():
    """Leaf textures for the cards, 512 x 512 RGBA, unlit colour (lighting happens in Unreal)."""
    # broadleaf spray: three twigs fanning from the bottom centre, leaves in pairs along them
    scene, greens, twig, vein = _atlas_scene()
    rng = random.Random(3)
    z = 0.0
    for base_angle in (-0.6, 0.0, 0.6):
        tip = (0.5 - math.sin(base_angle) * 0.78, 0.04 + math.cos(base_angle) * 0.78)
        _flat("twig", [(-0.006, 0), (0.006, 0), (0.003, 0.8), (-0.003, 0.8)], (0.5, 0.04), base_angle, twig, z)
        for k in range(9):
            t = 0.15 + 0.85 * k / 8
            at = (0.5 + (tip[0] - 0.5) * t, 0.04 + (tip[1] - 0.04) * t)
            for side in (-1, 1):
                z += 0.001
                length = rng.uniform(0.17, 0.25) * (1.0 - 0.3 * t)
                _flat("leaf", _leaf_outline(length, length * 0.24), at, base_angle + side * rng.uniform(0.7, 1.15), rng.choice(greens), z)
        z += 0.001
        _flat("leaf_tip", _leaf_outline(0.2, 0.05), tip, base_angle, rng.choice(greens), z)
    _render(scene, "leaf_broad")

    # bamboo spray: long narrow leaves in fans along thin twigs
    scene, greens, twig, vein = _atlas_scene()
    rng = random.Random(4)
    z = 0.0
    for base_angle in (-0.75, -0.25, 0.25, 0.75):
        _flat("twig", [(-0.004, 0), (0.004, 0), (0.002, 0.7), (-0.002, 0.7)], (0.5, 0.03), base_angle, twig, z)
        for k in range(6):
            t = 0.25 + 0.75 * k / 5
            at = (0.5 - math.sin(base_angle) * 0.7 * t, 0.03 + math.cos(base_angle) * 0.7 * t)
            for side in (-1, 1):
                z += 0.001
                length = rng.uniform(0.22, 0.32)
                _flat("leaf", _leaf_outline(length, length * 0.085), at, base_angle + side * rng.uniform(0.35, 0.8), rng.choice(greens), z)
    _render(scene, "leaf_bamboo")

    # fern frond: stem up the middle, leaflets in pairs, shorter toward the tip
    scene, greens, twig, vein = _atlas_scene()
    rng = random.Random(6)
    _flat("stem", [(-0.008, 0), (0.008, 0), (0.002, 0.98), (-0.002, 0.98)], (0.5, 0.0), 0.0, vein, 0.0)
    z = 0.0
    for k in range(26):
        t = 0.06 + 0.92 * k / 25
        length = 0.47 * (math.sin(math.pi * min(t * 1.15, 1.0)) ** 0.6) * (1.0 - 0.55 * t) + 0.02
        for side in (-1, 1):
            z += 0.001
            _flat("pinna", _leaf_outline(length, 0.021), (0.5, t), side * (1.25 - 0.35 * t), greens[(k + (side > 0)) % 4], z)
    _render(scene, "fern_frond")

    # grass tuft: blades fanning up from the bottom edge, some bent over
    scene, greens, twig, vein = _atlas_scene()
    rng = random.Random(8)
    z = 0.0
    for k in range(34):
        z += 0.001
        x = 0.5 + rng.gauss(0, 0.13)
        length = rng.uniform(0.55, 0.98)
        _flat("blade", _leaf_outline(length, rng.uniform(0.012, 0.022), steps=6), (x, 0.0), rng.gauss(0, 0.22), rng.choice(greens), z)
    _render(scene, "grass_tuft")

    # taro blade: one heart-shaped leaf, tip at the top, with pale veins
    scene, greens, twig, vein = _atlas_scene()
    half = [(0.0, 0.24), (0.10, 0.10), (0.24, 0.03), (0.38, 0.08), (0.46, 0.24), (0.47, 0.42), (0.40, 0.62), (0.26, 0.82), (0.10, 0.95), (0.0, 0.99)]
    outline = [(0.5 + x, y) for x, y in half] + [(0.5 - x, y) for x, y in reversed(half[1:-1])]
    _flat("blade", outline, (0, 0), 0.0, greens[1], 0.0)
    _flat("midrib", [(-0.008, 0.26), (0.008, 0.26), (0.002, 0.98), (-0.002, 0.98)], (0.5, 0.0), 0.0, vein, 0.001)
    for k in range(5):
        y = 0.30 + k * 0.13
        for side in (-1, 1):
            _flat("vein", [(-0.004, 0), (0.004, 0), (0.001, 0.36 - k * 0.05), (-0.001, 0.36 - k * 0.05)], (0.5, y), side * (1.0 - k * 0.08), vein, 0.002)
    for side in (-1, 1):
        _flat("vein_low", [(-0.004, 0), (0.004, 0), (0.001, 0.26), (-0.001, 0.26)], (0.5, 0.27), side * 2.3, vein, 0.002)
    _render(scene, "leaf_taro")


def preview(path, names=None):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.render.resolution_x, scene.render.resolution_y = 1700, 560
    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = 1.4
    scene.world = world
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(55), 0, math.radians(35))
    scene.collection.objects.link(sun)
    # show the leaf cards with their textures
    for slot, tex in (("LeafBroad", "leaf_broad"), ("LeafBamboo", "leaf_bamboo"), ("Fern", "fern_frond"), ("Taro", "leaf_taro")):
        m, f = bpy.data.materials.get(slot), os.path.join(ATLAS_DIR, tex + ".png")
        if m and os.path.exists(f):
            node = m.node_tree.nodes.new("ShaderNodeTexImage")
            node.image = bpy.data.images.load(f)
            bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            m.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
            m.node_tree.links.new(node.outputs["Alpha"], bsdf.inputs["Alpha"])
    objs = [o for o in scene.objects if o.type == "MESH" and (not names or o.name in names)]
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
    width = max(p.x for p in pts) - min(p.x for p in pts)
    top = max(p.z for p in pts)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(width * 1.03, top * 3.1)
    cam.location = (cx, -120.0, top * 0.5)
    cam.rotation_euler = (math.radians(90), 0, 0)
    cam.data.clip_end = 600.0
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "atlas" in args:
        atlas()
    else:
        only = [a for a in args if a in BUILDERS] or None
        build_all(only=only)
        if "preview" in args:
            preview(os.path.join(ROOT, "Saved", "outdoor_preview.png"))
