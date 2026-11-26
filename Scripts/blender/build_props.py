"""Build the Griya Sunyata props that are not in the Poly Haven library and export them as .glb.

Run inside Blender:  exec(open(".../Scripts/blender/build_props.py").read()); build_all()
or build one prop:    build("door")

Period rule: the house was built in the 1920s (Indis style) and abandoned in 1988,
so every prop is something that could have stood in it by then.
Sizes are in cm and match the boxes in Scripts/build_graybox.py.
"""
import os

_HERE = "/home/hafidzprasetya/UnrealProjects/GriyaSunyata/Scripts/blender"
exec(open(os.path.join(_HERE, "props_lib.py")).read())


def materials():
    return {
        "Wood": mat("Wood", (0.16, 0.09, 0.05), rough=0.55),                  # old teak; Unreal swaps in the textured wood
        "PaintedWood": mat("PaintedWood", (0.13, 0.19, 0.15), rough=0.8),     # faded green shutter paint
        "Brass": mat("Brass", (0.62, 0.43, 0.14), rough=0.35, metal=1.0),
        "Iron": mat("Iron", (0.07, 0.065, 0.06), rough=0.55, metal=1.0),
        "Steel": mat("Steel", (0.20, 0.21, 0.20), rough=0.45, metal=1.0),      # painted safe / fuse box
        "Porcelain": mat("Porcelain", (0.82, 0.80, 0.74), rough=0.25),
        "Bakelite": mat("Bakelite", (0.05, 0.035, 0.03), rough=0.35),
        "Paper": mat("Paper", (0.70, 0.62, 0.44), rough=0.9),
        "Cloth": mat("Cloth", (0.33, 0.27, 0.17), rough=1.0),                  # radio speaker cloth
        "Glass": mat("Glass", (0.55, 0.50, 0.38), rough=0.15),
        "MoonGlow": mat("MoonGlow", (0.0, 0.0, 0.0), rough=1.0, emission=(0.30, 0.42, 0.75), strength=1.5),
    }


def door(M):
    """Panelled teak door leaf, 110 x 216 x 5 cm. Origin: hinge edge at floor level; the leaf runs along +X."""
    W, H, T = 110.0, 216.0, 5.0
    stile, top, mid, bottom, mullion = 12.0, 12.0, 14.0, 22.0, 9.0
    mid_z = 96.0
    parts = [
        box("stile_l", (stile, T, H), (stile / 2, 0, H / 2), M["Wood"]),
        box("stile_r", (stile, T, H), (W - stile / 2, 0, H / 2), M["Wood"]),
        box("rail_top", (W - 2 * stile, T, top), (W / 2, 0, H - top / 2), M["Wood"]),
        box("rail_mid", (W - 2 * stile, T, mid), (W / 2, 0, mid_z), M["Wood"]),
        box("rail_bottom", (W - 2 * stile, T, bottom), (W / 2, 0, bottom / 2), M["Wood"]),
    ]
    inner = W - 2 * stile
    pw = (inner - mullion) / 2
    for z0, z1, tag in ((bottom, mid_z - mid / 2, "low"), (mid_z + mid / 2, H - top, "up")):
        parts.append(box(f"mullion_{tag}", (mullion, T, z1 - z0), (W / 2, 0, (z0 + z1) / 2), M["Wood"]))
        for i, cx in enumerate((stile + pw / 2, W - stile - pw / 2)):
            parts.append(box(f"panel_{tag}_{i}", (pw, 2.0, z1 - z0), (cx, 0, (z0 + z1) / 2), M["Wood"], bevel=0))
            parts.append(box(f"field_{tag}_{i}", (pw - 9, 3.4, z1 - z0 - 9), (cx, 0, (z0 + z1) / 2), M["Wood"], bevel=1.0))
    for side in (-1, 1):                                    # knob, rose and key plate on both faces
        y = side * (T / 2 + 0.3)
        parts.append(box(f"plate_{side}", (5.0, 0.6, 20.0), (W - 6, y, mid_z), M["Brass"], bevel=0.3))
        parts.append(cyl(f"neck_{side}", 1.1, 4.0, (W - 6, side * (T / 2 + 2.3), mid_z + 4), M["Brass"], axis="Y"))
        parts.append(sphere(f"knob_{side}", 2.7, (W - 6, side * (T / 2 + 5.2), mid_z + 4), M["Brass"], scale=(1.0, 0.75, 1.0)))
        parts.append(cyl(f"keyhole_{side}", 0.7, 0.4, (W - 6, side * (T / 2 + 0.7), mid_z - 5), M["Iron"], axis="Y", bevel=0))
    return join("door", parts)


def door_frame(M):
    """Casing around a 110 x 220 cm doorway in a 20 cm wall. Origin: floor level, centre of the opening."""
    W, H, wall, face, proud = 110.0, 220.0, 20.0, 11.0, 2.0
    depth = wall + 2 * proud
    parts = [
        box("jamb_l", (face, depth, H + face), (-W / 2 - face / 2, 0, (H + face) / 2), M["Wood"], bevel=0.6),
        box("jamb_r", (face, depth, H + face), (W / 2 + face / 2, 0, (H + face) / 2), M["Wood"], bevel=0.6),
        box("head", (W + 2 * face + 6, depth + 2, face), (0, 0, H + face / 2), M["Wood"], bevel=0.8),
        box("cap", (W + 2 * face + 12, depth + 4, 3.0), (0, 0, H + face + 1.5), M["Wood"], bevel=0.8),
    ]
    return join("door_frame", parts)


def window(M):
    """Closed louvred shutters (jendela krepyak) behind iron bars, 120 x 140 cm, with moonlight behind the slats.
    Origin: bottom centre, on the wall face. The room side is -Y."""
    W, H, face, depth = 120.0, 140.0, 8.0, 7.0
    parts = [
        box("frame_l", (face, depth, H), (-W / 2 + face / 2, depth / 2, H / 2), M["Wood"], bevel=0.5),
        box("frame_r", (face, depth, H), (W / 2 - face / 2, depth / 2, H / 2), M["Wood"], bevel=0.5),
        box("frame_top", (W, depth, face), (0, depth / 2, H - face / 2), M["Wood"], bevel=0.5),
        box("sill", (W + 10, depth + 6, 6.0), (0, depth / 2 - 2, 3.0), M["Wood"], bevel=0.8),
        box("glow", (W - 2 * face, 0.5, H - face - 6), (0, depth + 1.0, (H - face + 6) / 2), M["MoonGlow"], bevel=0),
    ]
    leaf_w = (W - 2 * face) / 2
    z0, z1 = 6.0, H - face
    for side in (-1, 1):
        cx = side * leaf_w / 2
        for sx in (-1, 1):                                   # leaf stiles
            parts.append(box(f"leaf_stile_{side}_{sx}", (5.0, 3.5, z1 - z0), (cx + sx * (leaf_w / 2 - 2.5), depth / 2 + 1, (z0 + z1) / 2), M["PaintedWood"], bevel=0.3))
        for z, tag in ((z0 + 3, "b"), (z1 - 3, "t"), ((z0 + z1) / 2, "m")):
            parts.append(box(f"leaf_rail_{side}_{tag}", (leaf_w - 10, 3.5, 6.0), (cx, depth / 2 + 1, z), M["PaintedWood"], bevel=0.3))
        n = 20
        for i in range(n):                                   # angled louvre slats
            z = z0 + 7 + i * (z1 - z0 - 14) / (n - 1)
            if abs(z - (z0 + z1) / 2) < 4.5:
                continue
            parts.append(box(f"slat_{side}_{i}", (leaf_w - 10, 4.6, 0.8), (cx, depth / 2 + 1, z), M["PaintedWood"], bevel=0, rot=(38.0, 0.0, 0.0)))
    for i in range(5):                                       # iron bars on the room side
        x = -W / 2 + face + (i + 0.5) * (W - 2 * face) / 5
        parts.append(cyl(f"bar_{i}", 0.9, H - face - 6, (x, 1.2, (z0 + z1) / 2), M["Iron"], axis="Z", verts=10, bevel=0))
    for z in (z0 + 28, z1 - 28):
        parts.append(box(f"crossbar_{z}", (W - 2 * face, 0.8, 3.0), (0, 1.2, z), M["Iron"], bevel=0))
    return join("window", parts)


def desk(M):
    """Writing desk 160 x 66 x 78 cm with an open cavity for the top-left drawer. Origin: floor, centre. Front is -Y."""
    W, D, H = 160.0, 66.0, 78.0
    parts = [box("top", (W, D, 4.0), (0, 0, H - 2), M["Wood"], bevel=0.8)]
    ped_w, depth = 45.0, 60.0
    lx, rx = -W / 2 + ped_w / 2 + 2, W / 2 - ped_w / 2 - 2
    # left pedestal: cupboard below, drawer cavity (41 x 25) above
    parts += [
        box("lp_low", (ped_w, depth, 44.0), (lx, 2, 26), M["Wood"], bevel=0.4),
        box("lp_side_a", (2.0, depth, 26.0), (lx - ped_w / 2 + 1, 2, 61), M["Wood"], bevel=0.2),
        box("lp_side_b", (2.0, depth, 26.0), (lx + ped_w / 2 - 1, 2, 61), M["Wood"], bevel=0.2),
        box("lp_back", (ped_w, 2.0, 26.0), (lx, depth / 2 + 1, 61), M["Wood"], bevel=0.2),
        box("lp_door", (ped_w - 8, 1.2, 34.0), (lx, -depth / 2 + 2.2, 26), M["Wood"], bevel=0.8),
        sphere("lp_knob", 1.3, (lx + 14, -depth / 2 + 0.6, 30), M["Brass"]),
        # right pedestal: three fixed drawer fronts
        box("rp", (ped_w, depth, 70.0), (rx, 2, 39), M["Wood"], bevel=0.4),
        box("modesty", (W - 2 * ped_w - 4, 2.0, 40.0), (0, depth / 2, 52), M["Wood"], bevel=0.2),
    ]
    for i, z in enumerate((62.0, 40.0, 18.0)):
        parts.append(box(f"rp_front_{i}", (ped_w - 6, 1.2, 19.0), (rx, -depth / 2 + 2.2, z), M["Wood"], bevel=0.8))
        parts.append(box(f"rp_pull_{i}", (10.0, 1.4, 1.6), (rx, -depth / 2 + 0.9, z), M["Brass"], bevel=0.4))
    for x in (lx - ped_w / 2 + 3, lx + ped_w / 2 - 3, rx - ped_w / 2 + 3, rx + ped_w / 2 - 3):
        for y in (-depth / 2 + 5, depth / 2 - 1):
            parts.append(box(f"foot_{x}_{y}", (5.0, 5.0, 4.0), (x, y, 2), M["Wood"], bevel=0.5))
    return join("desk", parts)


def desk_drawer(M):
    """Drawer for the desk: front 41 x 3 x 24 cm with an open tray behind it.
    Origin: bottom centre of the front panel. The tray runs along +Y."""
    parts = [
        box("front", (41.0, 3.0, 24.0), (0, 0, 12), M["Wood"], bevel=0.5),
        box("field", (33.0, 0.8, 16.0), (0, -1.6, 12), M["Wood"], bevel=0.8),
        box("pull_plate", (12.0, 0.4, 3.2), (0, -2.1, 14), M["Brass"], bevel=0.3),
        torus("pull_ring", 2.6, 0.35, (0, -2.6, 12.2), M["Brass"], axis="Y"),
        cyl("keyhole", 0.7, 0.4, (0, -2.1, 6), M["Iron"], axis="Y", bevel=0),
        box("tray_bottom", (38.0, 60.0, 1.0), (0, 31.5, 1.5), M["Wood"], bevel=0),
        box("tray_l", (1.2, 60.0, 9.0), (-18.4, 31.5, 5.5), M["Wood"], bevel=0),
        box("tray_r", (1.2, 60.0, 9.0), (18.4, 31.5, 5.5), M["Wood"], bevel=0),
        box("tray_back", (38.0, 1.2, 9.0), (0, 61.0, 5.5), M["Wood"], bevel=0),
    ]
    return join("desk_drawer", parts)


def safe_body(M):
    """Wall safe shell 70 x 28 x 60 cm with an open cavity. Origin: bottom centre on the wall face; it sticks out along -Y."""
    W, D, H, t = 70.0, 28.0, 60.0, 4.0
    parts = [
        box("back", (W, 14.0, H), (0, -7, H / 2), M["Steel"], bevel=0.6),
        box("top", (W, D - 14, t), (0, -21, H - t / 2), M["Steel"], bevel=0.5),
        box("bottom", (W, D - 14, t), (0, -21, t / 2), M["Steel"], bevel=0.5),
        box("left", (t, D - 14, H - 2 * t), (-W / 2 + t / 2, -21, H / 2), M["Steel"], bevel=0.5),
        box("right", (t, D - 14, H - 2 * t), (W / 2 - t / 2, -21, H / 2), M["Steel"], bevel=0.5),
        box("shelf", (W - 2 * t, 12.0, 1.0), (0, -20, 30), M["Steel"], bevel=0),
    ]
    return join("safe_body", parts)


def safe_door(M):
    """Safe door 62 x 4 x 52 cm with a spoked handle, combination dial and maker plate.
    Origin: hinge edge, bottom, on the inner face. The door runs along +X; its outside is -Y."""
    W, T, H = 62.0, 4.0, 52.0
    parts = [
        box("slab", (W, T, H), (W / 2, -T / 2, H / 2), M["Steel"], bevel=0.6),
        box("field", (W - 10, 0.8, H - 10), (W / 2, -T - 0.2, H / 2), M["Steel"], bevel=1.0),
        box("plate", (16.0, 0.4, 5.0), (W / 2, -T - 0.8, H - 10), M["Brass"], bevel=0.3),
        cyl("dial_base", 5.2, 1.0, (W / 2 - 9, -T - 1.0, H / 2), M["Brass"], axis="Y", verts=32),
        cyl("dial", 4.2, 1.8, (W / 2 - 9, -T - 2.0, H / 2), M["Bakelite"], axis="Y", verts=32),
        cyl("dial_cap", 1.4, 2.6, (W / 2 - 9, -T - 2.6, H / 2), M["Brass"], axis="Y"),
        cyl("hub", 2.2, 3.0, (W / 2 + 12, -T - 1.5, H / 2), M["Brass"], axis="Y"),
        cyl("keyhole", 0.8, 0.4, (W / 2 + 12, -T - 0.7, H / 2 - 12), M["Iron"], axis="Y", bevel=0),
    ]
    for i in range(3):                                       # three-spoke handle
        parts.append(box(f"spoke_{i}", (1.6, 1.6, 15.0), (W / 2 + 12, -T - 2.4, H / 2), M["Brass"], bevel=0.4, rot=(0.0, i * 60.0, 0.0)))
    for z in (9.0, H - 9.0):                                 # hinge knuckles
        parts.append(cyl(f"hinge_{z}", 1.5, 8.0, (0.2, -T - 0.5, z), M["Steel"], axis="Z", verts=12))
    return join("safe_door", parts)


def fuse_box(M):
    """Wall fuse board 50 x 8 x 70 cm: porcelain screw fuses, one socket empty, knife switch, conduit.
    Origin: bottom centre on the wall face; it sticks out along -Y."""
    W, D, H = 50.0, 8.0, 70.0
    parts = [
        box("board", (W, 2.5, H), (0, -1.25, H / 2), M["Wood"], bevel=0.4),
        box("rim_l", (2.5, D, H), (-W / 2 + 1.25, -D / 2, H / 2), M["Steel"], bevel=0.3),
        box("rim_r", (2.5, D, H), (W / 2 - 1.25, -D / 2, H / 2), M["Steel"], bevel=0.3),
        box("rim_t", (W, D, 2.5), (0, -D / 2, H - 1.25), M["Steel"], bevel=0.3),
        box("rim_b", (W, D, 2.5), (0, -D / 2, 1.25), M["Steel"], bevel=0.3),
        cyl("conduit", 1.6, 40.0, (14, -3.0, H + 20), M["Steel"], axis="Z", verts=12, bevel=0),
    ]
    for i in range(4):                                       # fuse holders; the third socket is empty
        x = -16.5 + i * 11.0
        parts.append(box(f"base_{i}", (9.0, 2.5, 13.0), (x, -3.6, 46), M["Porcelain"], bevel=0.6))
        parts.append(cyl(f"thread_{i}", 2.6, 2.2, (x, -5.6, 46), M["Brass"], axis="Y", verts=16))
        if i != 2:
            parts.append(cyl(f"cap_{i}", 3.1, 3.4, (x, -8.0, 46), M["Porcelain"], axis="Y", verts=16, bevel=0.5))
            parts.append(cyl(f"window_{i}", 1.1, 0.4, (x, -9.8, 46), M["Glass"], axis="Y", verts=12, bevel=0))
        else:
            parts.append(cyl(f"hole_{i}", 1.9, 0.6, (x, -6.8, 46), M["Iron"], axis="Y", verts=16, bevel=0))
    parts += [                                               # knife switch
        box("switch_base", (16.0, 2.5, 22.0), (-9, -3.6, 18), M["Porcelain"], bevel=0.6),
        box("blade", (1.2, 1.2, 15.0), (-9, -8.2, 22), M["Brass"], bevel=0.2, rot=(-28.0, 0.0, 0.0)),
        cyl("handle", 1.5, 7.0, (-9, -12.0, 29), M["Bakelite"], axis="Y", verts=12),
        box("label", (12.0, 0.3, 5.0), (12, -2.7, 16), M["Paper"], bevel=0),
    ]
    return join("fuse_box", parts)


def radio(M):
    """1950s valve radio 46 x 30 x 32 cm in a wooden cabinet. Origin: centre. Front is -Y."""
    W, D, H = 46.0, 30.0, 32.0
    f = -D / 2
    parts = [
        box("cabinet", (W, D, H), (0, 0, 0), M["Wood"], bevel=3.0),
        box("grille", (W - 10, 0.8, 15.0), (0, f - 0.1, 4.5), M["Cloth"], bevel=0),
        box("dial_frame", (30.0, 1.0, 7.0), (0, f - 0.3, -8.5), M["Brass"], bevel=0.5),
        box("dial_glass", (27.5, 0.6, 4.8), (0, f - 0.7, -8.5), M["Glass"], bevel=0),
    ]
    for i in range(5):
        parts.append(box(f"bar_{i}", (W - 10, 1.4, 0.9), (0, f - 0.5, -1.5 + i * 3.0), M["Wood"], bevel=0.2))
    for x in (-19.0, 19.0):
        parts.append(cyl(f"knob_{x}", 2.3, 2.6, (x, f - 1.4, -8.5), M["Bakelite"], axis="Y", verts=20))
        parts.append(cyl(f"knob_cap_{x}", 0.9, 3.0, (x, f - 1.6, -8.5), M["Brass"], axis="Y", verts=12, bevel=0))
        parts.append(box(f"foot_{x}", (5.0, 5.0, 1.6), (x * 0.9, 0, -H / 2 - 0.6), M["Bakelite"], bevel=0.4))
    return join("radio", parts)


def lock_housing(M):
    """Brass housing for four number wheels, 46 x 3 x 12 cm. Origin: centre. Wheels sit on the +Y side."""
    parts = [box("plate", (46.0, 3.0, 12.0), (0, 0, 0), M["Brass"], bevel=0.6),
             box("window", (42.0, 1.0, 9.6), (0, 1.4, 0), M["Iron"], bevel=0)]
    for x in (-21.0, 21.0):
        for z in (-4.2, 4.2):
            parts.append(cyl(f"rivet_{x}_{z}", 0.7, 0.8, (x, 1.6, z), M["Brass"], axis="Y", verts=10, bevel=0))
    return join("lock_housing", parts)


def lock_cover(M):
    """Brass case over the four number wheels, 46.8 x 8.1 x 12.8 cm, with one window per wheel so only the
    digit in front shows. Same origin as lock_housing (its plate centre); the wheels sit on the +Y side."""
    y0, y1, hz = 1.5, 9.6, 6.4
    depth, yc = y1 - y0, (y0 + y1) / 2
    win_w, win_h, pitch = 6.6, 4.6, 10.5
    parts = [box("top", (46.8, depth, 0.7), (0, yc, hz - 0.35), M["Brass"], bevel=0.25),
             box("bottom", (46.8, depth, 0.7), (0, yc, -hz + 0.35), M["Brass"], bevel=0.25),
             box("side_l", (0.7, depth, 2 * hz), (-23.05, yc, 0), M["Brass"], bevel=0.25),
             box("side_r", (0.7, depth, 2 * hz), (23.05, yc, 0), M["Brass"], bevel=0.25)]
    strip = hz - win_h / 2
    for sign in (-1, 1):                                    # front plate above and below the windows
        parts.append(box(f"front_{sign}", (46.8, 0.6, strip), (0, y1 - 0.3, sign * (win_h / 2 + strip / 2)), M["Brass"], bevel=0.2))
    edges = [-23.4] + [c + s * win_w / 2 for c in ((i - 1.5) * pitch for i in range(4)) for s in (-1, 1)] + [23.4]
    for i in range(0, len(edges), 2):                       # front plate between the windows
        w = edges[i + 1] - edges[i]
        parts.append(box(f"pillar_{i}", (w, 0.6, win_h), ((edges[i] + edges[i + 1]) / 2, y1 - 0.3, 0), M["Brass"], bevel=0.1))
    for i in range(4):                                      # raised rim around each window, and a pointer above it
        cx = (i - 1.5) * pitch
        for sz in (-1, 1):
            parts.append(box(f"rim_h_{i}_{sz}", (win_w + 1.0, 0.35, 0.5), (cx, y1 + 0.1, sz * (win_h / 2 + 0.25)), M["Brass"], bevel=0.1))
            parts.append(box(f"rim_v_{i}_{sz}", (0.5, 0.35, win_h + 1.0), (cx + sz * (win_w / 2 + 0.25), y1 + 0.1, 0), M["Brass"], bevel=0.1))
        parts.append(cyl(f"pointer_{i}", 0.55, 0.3, (cx, y1 + 0.1, win_h / 2 + 1.25), M["Iron"], axis="Y", verts=3, bevel=0))
    for x in (-21.6, 21.6):
        for z in (-5.2, 5.2):
            parts.append(cyl(f"screw_{x}_{z}", 0.55, 0.5, (x, y1 + 0.1, z), M["Iron"], axis="Y", verts=10, bevel=0))
    return join("lock_cover", parts)


def lock_wheel(M):
    """One number wheel, 8 cm wide, 4.6 cm radius, turning on the X axis. Origin: centre."""
    parts = [cyl("wheel", 4.6, 8.0, (0, 0, 0), M["Brass"], axis="X", verts=10, bevel=0.3),
             cyl("rim_l", 4.9, 0.8, (-3.9, 0, 0), M["Brass"], axis="X", verts=20, bevel=0),
             cyl("rim_r", 4.9, 0.8, (3.9, 0, 0), M["Brass"], axis="X", verts=20, bevel=0)]
    return join("lock_wheel", parts)


def key(M):
    """Old warded key, 11 cm long, lying flat along +X. Origin: centre of the bow."""
    parts = [
        torus("bow", 1.7, 0.42, (0, 0, 0.45), M["Brass"], axis="Z"),
        cyl("collar", 0.75, 0.9, (2.3, 0, 0.45), M["Brass"], axis="X", verts=12),
        cyl("shank", 0.42, 7.0, (6.0, 0, 0.45), M["Brass"], axis="X", verts=12, bevel=0),
        box("bit_a", (2.2, 2.0, 0.5), (8.3, -1.2, 0.45), M["Brass"], bevel=0.1),
        box("bit_b", (0.8, 1.0, 0.5), (7.6, -2.4, 0.45), M["Brass"], bevel=0.1),
    ]
    return join("key", parts)


def fuse(M):
    """Porcelain screw fuse, 4.4 cm across, 6 cm long, standing on its thread. Origin: bottom centre."""
    parts = [
        cyl("thread", 1.7, 2.4, (0, 0, 1.2), M["Brass"], verts=16),
        cyl("body", 2.2, 2.6, (0, 0, 3.6), M["Porcelain"], verts=16, bevel=0.4),
        cyl("cap", 1.9, 1.2, (0, 0, 5.4), M["Brass"], verts=16),
        cyl("window", 0.9, 0.3, (0, 0, 6.1), M["Glass"], verts=12, bevel=0),
    ]
    return join("fuse", parts)


def battery(M):
    """AA zinc-carbon cell, 1.4 x 5 cm, lying along +X. Origin: centre."""
    red = mat("BatteryJacket", (0.45, 0.06, 0.05), rough=0.45)
    parts = [
        cyl("jacket", 0.7, 4.4, (0, 0, 0), red, axis="X", verts=14, bevel=0),
        cyl("band", 0.72, 0.9, (-1.2, 0, 0), M["Bakelite"], axis="X", verts=14, bevel=0),
        cyl("base", 0.66, 0.25, (-2.3, 0, 0), M["Steel"], axis="X", verts=14, bevel=0),
        cyl("pole", 0.27, 0.5, (2.4, 0, 0), M["Brass"], axis="X", verts=10, bevel=0),
    ]
    return join("battery", parts)


def torch(M):
    """1980s hand lamp for checking banknotes with UV, 17 cm long, lying along +X. Origin: centre."""
    lens = mat("UVLens", (0.12, 0.05, 0.3), rough=0.1, emission=(0.25, 0.08, 0.7), strength=0.4)
    parts = [
        cyl("body", 1.8, 11.0, (-2.0, 0, 0), M["Steel"], axis="X", verts=16, bevel=0.2),
        cyl("grip", 1.9, 5.0, (-3.5, 0, 0), M["Bakelite"], axis="X", verts=12, bevel=0),
        cyl("head", 2.9, 4.0, (5.5, 0, 0), M["Steel"], axis="X", verts=16, bevel=0.2, radius2=1.8),
        cyl("lens", 2.6, 0.4, (7.6, 0, 0), lens, axis="X", verts=16, bevel=0),
        cyl("tail", 1.5, 1.0, (-8.0, 0, 0), M["Steel"], axis="X", verts=16, bevel=0.2),
        box("switch", (2.2, 0.9, 0.7), (0.5, 0, 1.9), M["Bakelite"], bevel=0.2),
    ]
    return join("torch", parts)


def letter(M):
    """Folio sheet 21.5 x 33 cm, folded in three once and laid flat. Origin: centre, on the surface."""
    parts = [box("a", (21.5, 11.0, 0.12), (0, -11.0, 0.25), M["Paper"], bevel=0, rot=(-2.0, 0.0, 0.0)),
             box("b", (21.5, 11.0, 0.12), (0, 0, 0.1), M["Paper"], bevel=0),
             box("c", (21.5, 11.0, 0.12), (0, 11.0, 0.3), M["Paper"], bevel=0, rot=(3.0, 0.0, 0.0))]
    return join("letter", parts)


def diary(M):
    """Pocket diary 12 x 17 x 2.2 cm with a leather cover. Origin: centre, on the surface."""
    leather = mat("Leather", (0.09, 0.045, 0.03), rough=0.7)
    parts = [box("cover", (12.4, 17.4, 2.2), (0, 0, 1.1), leather, bevel=0.3),
             box("pages", (11.6, 16.8, 1.7), (0.3, 0, 1.1), M["Paper"], bevel=0),
             box("ribbon", (0.5, 5.0, 0.1), (2.0, -9.5, 1.0), mat("Ribbon", (0.3, 0.03, 0.03), rough=0.9), bevel=0)]
    return join("diary", parts)


def baseboard(M):
    """Skirting board 120 x 3.5 x 20 cm with a moulded top. Origin: bottom centre on the wall face; it sticks out along -Y."""
    parts = [box("board", (120.0, 2.4, 15.0), (0, -1.2, 7.5), M["Wood"], bevel=0.3),
             box("mould", (120.0, 3.4, 3.2), (0, -1.7, 16.4), M["Wood"], bevel=1.0),
             box("cap", (120.0, 2.0, 1.6), (0, -1.0, 18.9), M["Wood"], bevel=0.5)]
    return join("baseboard", parts)


BUILDERS = {"door": door, "door_frame": door_frame, "window": window, "desk": desk, "desk_drawer": desk_drawer,
            "safe_body": safe_body, "safe_door": safe_door, "fuse_box": fuse_box, "radio": radio,
            "lock_housing": lock_housing, "lock_cover": lock_cover, "lock_wheel": lock_wheel, "key": key, "fuse": fuse, "battery": battery,
            "torch": torch, "letter": letter, "diary": diary, "baseboard": baseboard}


def build(name, x=0.0):
    M = materials()
    obj = BUILDERS[name](M)
    obj.location.x += x * CM
    lo, hi = size_cm(obj)
    print(f"{name}: min {lo} max {hi} cm, {len(obj.data.polygons)} faces, materials {[m.name for m in obj.data.materials]}")
    return obj


def build_all(do_export=True):
    reset()
    x = 0.0
    for name in BUILDERS:
        obj = build(name, x)
        if do_export:
            print("  ->", export(obj))
        x += max(200.0, (size_cm(obj)[1][0] - size_cm(obj)[0][0]) + 40.0)
