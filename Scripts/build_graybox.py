"""Build the Griya Sunyata graybox level (Milestone 1 of the GDD).

Run inside the Unreal Editor (Python). Rebuilds everything it owns: every actor it
spawns lives under the "Graybox" outliner folder and is deleted on the next run.

Units are centimetres. X = east, Y = south, Z = up.
Rooms: Kamar Tidur (bedroom) -> Ruang Kerja (study) -> Lorong Gerbang (gate corridor) -> yard.
"""
import math
import random

import unreal

LEVEL_PATH = "/Game/GriyaSunyata/Maps/Lvl_GriyaSunyata"
MAT_DIR = "/Game/GriyaSunyata/Materials/Graybox"
ROOT_FOLDER = "Graybox"
CUBE = "/Game/LevelPrototyping/Meshes/SM_Cube"          # 100 cm cube, pivot at min corner
FLAT_PARENT = "/Game/LevelPrototyping/Materials/M_FlatCol"
GAME_MODE = "/Game/GriyaSunyata/Blueprints/Player/BP_GriyaGameMode"
INTERACTABLE = "/Game/GriyaSunyata/Blueprints/Interaction/BP_InteractableBase"
OPENABLE = "/Game/GriyaSunyata/Blueprints/Interaction/BP_Openable"
COMBO_LOCK = "/Game/GriyaSunyata/Blueprints/Puzzles/BP_CombinationLock"
LOCK_DIAL = "/Game/GriyaSunyata/Blueprints/Puzzles/BP_LockDial"
PICKUP = "/Game/GriyaSunyata/Blueprints/Inventory/BP_Pickup"
UV_CLUE = "/Game/GriyaSunyata/Blueprints/Puzzles/BP_UVClue"
FUSE_BOX = "/Game/GriyaSunyata/Blueprints/Puzzles/BP_FuseBox"
RADIO = "/Game/GriyaSunyata/Blueprints/Puzzles/BP_Radio"
ESCAPE = "/Game/GriyaSunyata/Blueprints/Puzzles/BP_EscapeTrigger"
CHECKPOINT = "/Game/GriyaSunyata/Blueprints/Puzzles/BP_Checkpoint"
ACTORS = {}     # label -> actor, for the pieces other actors need to point at (filled as the level is built)

T = 20      # wall thickness
H = 320     # room height (colonial high ceiling)
HC = 260    # corridor height
LID_OPEN_ROT = (-100.0, 0.0, 0.0)   # (roll, pitch, yaw) of the open suitcase lid
CHAIR_YAW_FACING_SOUTH = 0.0     # set after looking at the model
FRAME_YAW_FACING_SOUTH = 0.0
MOON_LUX = 1.3    # moonlight over the forest; the whole game is one night, under rain clouds
MOON_YAW = 28.0   # direction the moonlight travels: from the north-west into both windows
MOON_PITCH = -20.0
SKY_MOON_U = 0.5989     # where the moon sits in SourceAssets/Sky/night_sky.exr (printed by Scripts/blender/convert_sky.py)
SKY_BRIGHTNESS = 0.45
NIGHT_SKY = 0.02  # sky light leaks through walls without GI, so it stays close to zero
FOREST_SEED = 1988
# floor points clear of furniture, in the corners and at the far ends: bedroom, study, gate passage
SHADOW_SPOTS = ((60, 400), (60, 540), (450, 200), (440, 570), (570, 70), (1150, 60), (1010, 560), (700, 530), (1000, 300),
                (880, 1570), (880, 700), (930, 1100))
LAMP_CD = 2.2     # oil lamp: a small warm pool, not a room light. The player's torch is the light of the game
BULB_CD = 5.0     # hanging bulb once the fuse is in: an old 25 W bulb on a tired supply
MOON_CD = 16.0    # moonlight through the bedroom window
# How far each light is computed, cm. A deferred light is paid for on every pixel inside its radius, so the old
# 650 to 1100 had five dim lamps each covering most of the screen: 7 ms on integrated graphics, 5.5 at these.
# 2.2 cd at 4.2 m is 0.12 lux, far below what shows next to the torch.
LAMP_REACH = 420.0
BULB_REACH = 620.0
MOON_REACH = 720.0
FOG_DENSITY = 0.012

# (title, body, handwritten)
SURAT_1988 = ("Surat, 15 Oktober 1988",
              "Siapa pun yang membaca ini, jangan pernah matikan lentera. "
              "Carilah empat anak kunci sebelum lonceng tengah malam berdentang. "
              "Kunci laci kusembunyikan di balik lis dinding dekat jendela.", False)
CATATAN_HARIAN = ("Catatan Harian R.M. Purbasari",
                  "Griya ini selesai dibangun tahun 1928. Angka itu pula yang kupasang pada gembok koperku.", True)
CORETAN_UV = ("Coretan Fosfor", "Angka 104.2, dengan gambar gelombang radio di sampingnya.", True)
DOOR_H = 220

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

# Flat graybox colours: name -> (r, g, b, roughness, metallic)
PALETTE = {
    "Fabric":  (0.45, 0.42, 0.38, 1.0, 0.0),
    "Paper":   (0.80, 0.74, 0.58, 0.9, 0.0),
    "Brass":   (0.75, 0.55, 0.15, 0.35, 1.0),
    "Glass":   (0.25, 0.40, 0.50, 0.1, 0.0),
    "Clue":    (0.10, 0.75, 0.55, 0.5, 0.0),
}
# Textured surfaces: name -> (Poly Haven set in /Game/GriyaSunyata/Textures, world size of one tile in cm, tint)
SURFACES = {
    "Wall":       ("painted_plaster_wall", 250.0, (1.0, 1.0, 1.0)),
    "FloorWood":  ("weathered_brown_planks", 200.0, (1.0, 1.0, 1.0)),
    "FloorTile":  ("floor_tiles_06", 160.0, (1.0, 1.0, 1.0)),
    "Ceiling":    ("weathered_brown_planks", 260.0, (0.55, 0.52, 0.5)),   # plank ceiling, darker than the floor
    "Brick":      ("castle_brick_02_red", 200.0, (1.0, 1.0, 1.0)),
    "FloorStone": ("stone_tiles_02", 200.0, (1.0, 1.0, 1.0)),
    "Wood":       ("dark_wood", 140.0, (0.50, 0.42, 0.36)),               # pulled from red mahogany toward old teak
    "Iron":       ("rusty_metal_02", 150.0, (0.75, 0.72, 0.7)),
    "Ground":     ("brown_mud_leaves_01", 430.0, (0.82, 0.84, 0.78)),
    "GroundFar":  ("brown_mud_leaves_01", 2600.0, (0.42, 0.46, 0.38)),    # the ridge: one tile per 26 m, so no pattern shows at a distance
}
SURFACE_PARENT = "/Game/GriyaSunyata/Materials/M_Griya_Surface"
TEX_DIR = "/Game/GriyaSunyata/Textures"


def get_material(name):
    path = f"{MAT_DIR}/MI_GB_{name}"
    mi = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
    if mi is None:
        factory = unreal.MaterialInstanceConstantFactoryNew()
        mi = tools.create_asset(f"MI_GB_{name}", MAT_DIR, unreal.MaterialInstanceConstant, factory)
        mel.set_material_instance_parent(mi, unreal.load_asset(FLAT_PARENT))
    r, g, b, rough, metal = PALETTE[name]
    mel.set_material_instance_vector_parameter_value(mi, "Base Color", unreal.LinearColor(r, g, b, 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
    mel.set_material_instance_scalar_parameter_value(mi, "Metallic", metal)
    unreal.EditorAssetLibrary.save_loaded_asset(mi, only_if_is_dirty=False)
    return mi


def get_surface(name):
    """Material instance of M_Griya_Surface with one texture set, mapped in world space."""
    tex_set, size, tint = SURFACES[name]
    path = f"{MAT_DIR}/MI_Griya_{name}"
    mi = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
    if mi is None:
        mi = tools.create_asset(f"MI_Griya_{name}", MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, unreal.load_asset(SURFACE_PARENT))
    for param, suffix in (("BaseColorMap", "diff"), ("NormalMap", "nor_dx"), ("ARMMap", "arm")):
        mel.set_material_instance_texture_parameter_value(mi, param, unreal.load_asset(f"{TEX_DIR}/T_{tex_set}_{suffix}"))
    mel.set_material_instance_scalar_parameter_value(mi, "TextureSize", size)
    mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
    unreal.EditorAssetLibrary.save_loaded_asset(mi, only_if_is_dirty=False)
    return mi


def box(label, x0, y0, z0, x1, y1, z1, mat, folder, collide=True):
    """Spawn an axis-aligned box from min/max corners."""
    actor = eas.spawn_actor_from_object(CUBE_MESH, unreal.Vector(x0, y0, z0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    actor.set_actor_scale3d(unreal.Vector((x1 - x0) / 100.0, (y1 - y0) / 100.0, (z1 - z0) / 100.0))
    actor.set_actor_label(label)
    actor.set_folder_path(f"{ROOT_FOLDER}/{folder}")
    comp = actor.static_mesh_component
    comp.set_material(0, MATS[mat])
    if not collide:
        comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return actor


def _spawn_filling_box(path, label, x0, y0, z0, x1, y1, z1, mat, folder):
    cls = unreal.load_asset(path).generated_class()
    centre = unreal.Vector((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0)
    actor = eas.spawn_actor_from_class(cls, centre, unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    actor.set_actor_scale3d(unreal.Vector((x1 - x0) / 100.0, (y1 - y0) / 100.0, (z1 - z0) / 100.0))
    actor.set_actor_label(label)
    actor.set_folder_path(f"{ROOT_FOLDER}/{folder}")
    actor.get_component_by_class(unreal.StaticMeshComponent).set_material(0, MATS[mat])
    return actor


AUDIO = "/Game/GriyaSunyata/Audio"
# what an openable sounds like: (opening or closing, tried while locked, being unlocked)
OPEN_SOUNDS = {
    "door": ("door_creak", "door_locked", "key_turn"),
    "drawer": ("drawer_open", "door_locked", "key_turn"),
    "clock": ("drawer_open", "door_locked", "lock_open"),
    "lid": ("suitcase_open", "door_locked", "lock_open"),
    "safe": ("safe_open", "door_locked", "key_turn"),
    "gate": ("gate_creak", "door_locked", "key_turn"),
    "trim": ("wall_slide", None, None),
}


def sound(name):
    """A sound imported by import_audio.py (None stays None: no sound)."""
    if name is None:
        return None
    wave = unreal.load_asset(f"{AUDIO}/Music/M_{name}" if name.startswith("music_") else f"{AUDIO}/SFX/S_{name}")
    if wave is None:
        raise RuntimeError(f"run Scripts/import_audio.py first, missing sound: {name}")
    return wave


def ambient(label, name, x, y, z, folder, volume=1.0, falloff=None):
    """A looping sound in the world. falloff names a distance preset (ATT_Griya_<falloff>); without one it is
    heard at the same level everywhere."""
    actor = eas.spawn_actor_from_class(unreal.AmbientSound, unreal.Vector(x, y, z))
    actor.set_actor_label(label)
    actor.set_folder_path(f"{ROOT_FOLDER}/{folder}")
    comp = actor.get_component_by_class(unreal.AudioComponent)
    comp.set_editor_property("sound", sound(name))
    comp.set_editor_property("volume_multiplier", volume)
    if falloff:
        comp.set_editor_property("attenuation_settings", unreal.load_asset(f"{AUDIO}/ATT_Griya_{falloff}"))
    else:
        comp.set_editor_property("allow_spatialization", False)
    return actor


def set_note(actor, title, body, handwritten=False):
    """Text shown in the note reader: typewriter face by default, handwriting when `handwritten`."""
    actor.set_editor_property("UseSound", sound("paper"))
    actor.set_editor_property("NoteTitle", title)
    actor.set_editor_property("InteractMessage", body)
    actor.set_editor_property("Handwritten", handwritten)
    actor.set_editor_property("HandAction", "")     # reading does not use the hand


def interactable(label, x0, y0, z0, x1, y1, z1, mat, folder, prompt, note=None):
    """Readable / examinable object. note = (title, body, handwritten)."""
    actor = _spawn_filling_box(INTERACTABLE, label, x0, y0, z0, x1, y1, z1, mat, folder)
    actor.set_editor_property("PromptText", prompt)
    if note:
        set_note(actor, *note)
    return actor


def pickup(label, x0, y0, z0, x1, y1, z1, mat, folder, item_id):
    """Item that goes into the inventory when used."""
    actor = _spawn_filling_box(PICKUP, label, x0, y0, z0, x1, y1, z1, mat, folder)
    actor.set_editor_property("PromptText", f"Ambil {item_id}")
    actor.set_editor_property("ItemID", item_id)
    return actor


def attach(child, parent):
    """Make `child` follow `parent` (e.g. the contents of a drawer)."""
    root = child.get_editor_property("root_component")
    root.set_mobility(unreal.ComponentMobility.MOVABLE)
    keep = unreal.AttachmentRule.KEEP_WORLD
    child.attach_to_actor(parent, "", keep, keep, keep, False)


def _spawn_bp(path, label, folder, x, y, z, yaw=0.0):
    cls = unreal.load_asset(path).generated_class()
    actor = eas.spawn_actor_from_class(cls, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    actor.set_actor_label(label)
    actor.set_folder_path(f"{ROOT_FOLDER}/{folder}")
    return actor


def _shape_mesh(actor, size, offset, mat):
    """Size and offset the actor's cube mesh relative to the actor origin (the hinge)."""
    mesh = actor.get_component_by_class(unreal.StaticMeshComponent)
    mesh.set_relative_scale3d(unreal.Vector(size[0] / 100.0, size[1] / 100.0, size[2] / 100.0))
    mesh.set_relative_location(unreal.Vector(*offset), False, False)
    mesh.set_material(0, MATS[mat])
    return mesh


def openable(label, hinge, size, offset, mat, folder, prompt, open_rot=(0.0, 0.0, 0.0), open_offset=(0.0, 0.0, 0.0),
             locked=False, locked_prompt="Terkunci", required_item="", kind="door"):
    """Door / lid / gate leaf. hinge = actor origin, offset = mesh centre relative to it,
    open_rot = (roll, pitch, yaw) added when open, kind picks its sounds from OPEN_SOUNDS."""
    actor = _spawn_bp(OPENABLE, label, folder, *hinge)
    for prop_name, sound_name in zip(("OpenSound", "LockedSound", "UnlockSound"), OPEN_SOUNDS[kind]):
        actor.set_editor_property(prop_name, sound(sound_name))
    _shape_mesh(actor, size, offset, mat)
    actor.set_editor_property("PromptText", prompt)
    actor.set_editor_property("LockedPrompt", locked_prompt)
    actor.set_editor_property("Locked", locked)
    actor.set_editor_property("RequiredItem", required_item)
    if required_item:
        actor.set_editor_property("HandItemMesh", custom_mesh("key"))   # shown in the hand while unlocking
    actor.set_editor_property("OpenRotation", unreal.Rotator(roll=open_rot[0], pitch=open_rot[1], yaw=open_rot[2]))
    actor.set_editor_property("OpenOffset", unreal.Vector(*open_offset))
    ACTORS[label] = actor
    return actor


def set_text(actor, text, rel_loc, yaw, size=None):
    """Place the actor's TextRender label (yaw 90 faces +Y, -90 faces -Y)."""
    t = actor.get_component_by_class(unreal.TextRenderComponent)
    t.set_editor_property("text", text)
    t.set_relative_location(unreal.Vector(*rel_loc), False, False)
    t.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False, False)
    if size:
        t.set_editor_property("world_size", size)


def combination_lock(label, centre, plate_size, code, target, folder, dial_pitch=10.5, dial_size=(9.0, 4.0, 10.0), facing=1, view_angle=0.0):
    """Brass housing with four number wheels, thousands on the viewer's left. facing=1 faces +Y, -1 faces -Y.
    view_angle tilts the windows and the digit shown in them upward (degrees), for locks the player looks down on."""
    yaw = 0.0 if facing > 0 else 180.0
    zero = unreal.Vector(0.0, 0.0, 0.0)
    lock = _spawn_bp(COMBO_LOCK, label, folder, *centre, yaw=yaw)
    housing = custom_mesh("lock_housing")
    ensure_box_collision(housing)
    # the model's wheel side is its -Y, so it is turned to the actor's +Y
    use_mesh(lock, housing, zero, unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0), (plate_size[0] / 46.0, 1.0, plate_size[2] / 12.0))
    lock.set_editor_property("Code", code)
    lock.set_editor_property("Target", target)
    # brass case with one window per wheel; not solid, so the interaction trace still reaches the wheels inside
    axis = plate_size[1] / 2.0 + dial_size[1] / 2.0       # the wheels' axle sits this far in front of the plate centre
    tilt = math.radians(view_angle)
    cover = custom(f"{label}_Tutup", "lock_cover", centre[0], centre[1] + facing * axis * (1.0 - math.cos(tilt)), centre[2] - axis * math.sin(tilt),
                   folder, yaw=yaw + 180.0, scale=(plate_size[0] / 46.0, 1.0, plate_size[2] / 12.0), collision=None)
    cover.set_actor_rotation(unreal.Rotator(roll=view_angle, pitch=0.0, yaw=yaw + 180.0), False)   # turned about the axle
    wheel = custom_mesh("lock_wheel")
    ensure_box_collision(wheel)
    y = centre[1] + facing * (plate_size[1] / 2.0 + dial_size[1] / 2.0)
    for i, place in enumerate((1000, 100, 10, 1)):
        x = centre[0] + facing * (i - 1.5) * dial_pitch
        dial = _spawn_bp(LOCK_DIAL, f"{label}_Dial{i + 1}", folder, x, y, centre[2], yaw=yaw)
        use_mesh(dial, wheel, zero, None, (dial_size[0] / 8.6, 1.0, 1.0))
        dial.set_editor_property("ParentLock", lock)
        dial.set_editor_property("Place", place)
        dial.set_editor_property("ViewAngle", -view_angle)      # a negative roll turns the wheel's front upward
        dial.set_editor_property("UseSound", sound("lock_click"))
    return lock


# ---------------------------------------------------------------- imported models (Poly Haven, CC0)
MODELS = "/Game/GriyaSunyata/Models"
smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)


def model_parts(model):
    """All static meshes imported for one Poly Haven model, keyed by asset name."""
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    return {str(a.asset_name): a.get_asset() for a in reg.get_assets_by_path(f"{MODELS}/{model}", recursive=True)
            if str(a.asset_class_path.asset_name) == "StaticMesh"}


def ensure_box_collision(mesh):
    """Imported glTF meshes have no collision: give them one box so the player and the interaction trace hit them."""
    if smes.get_simple_collision_count(mesh) == 0:
        smes.add_simple_collisions(mesh, unreal.ScriptCollisionShapeType.BOX)
        unreal.EditorAssetLibrary.save_loaded_asset(mesh, only_if_is_dirty=False)


def use_triangle_collision(mesh):
    """Trace against the real triangles (needed for hollow shapes such as the open suitcase)."""
    body = mesh.get_editor_property("body_setup")
    if body.get_editor_property("collision_trace_flag") != unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE:
        body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        unreal.EditorAssetLibrary.save_loaded_asset(mesh, only_if_is_dirty=False)


def rotate(vec, rot):
    return unreal.MathLibrary.greater_greater_vector_rotator(vec, rot)


def prop(label, model, cx, cy, z0, folder, yaw=0.0, scale=1.0, main=None, collide_parts=None):
    """Place a model so its main part's bounding box is centred on (cx, cy) and stands on z0.
    scale is a number or (sx, sy, sz). All parts share one transform, so multi-part models stay assembled."""
    parts = model_parts(model)
    main_name = main or max(parts, key=lambda n: (lambda b: (b.max.x - b.min.x) * (b.max.y - b.min.y) * (b.max.z - b.min.z))(parts[n].get_bounding_box()))
    sx, sy, sz = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
    b = parts[main_name].get_bounding_box()
    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw)
    centre = rotate(unreal.Vector((b.min.x + b.max.x) / 2.0 * sx, (b.min.y + b.max.y) / 2.0 * sy, 0.0), rot)
    loc = unreal.Vector(cx - centre.x, cy - centre.y, z0 - b.min.z * sz)
    actors = []
    for name, mesh in parts.items():
        if collide_parts is None and name == main_name or collide_parts and name in collide_parts:
            ensure_box_collision(mesh)
        actor = eas.spawn_actor_from_object(mesh, loc, rot)
        actor.set_actor_scale3d(unreal.Vector(sx, sy, sz))
        actor.set_actor_label(label if name == main_name else f"{label}_{name.split('_')[-1]}")
        actor.set_folder_path(f"{ROOT_FOLDER}/{folder}")
        if name.endswith("_flame"):       # the flame itself glows, so the light visibly comes from the lamp
            actor.static_mesh_component.set_material(0, get_glow("Flame", (1.0, 0.52, 0.16), 45.0))
            actor.static_mesh_component.set_cast_shadow(False)
        actors.append(actor)
    return actors


def use_mesh(actor, mesh, rel_loc, rel_rot=None, rel_scale=(1.0, 1.0, 1.0)):
    """Swap the cube of an interactable Blueprint actor for a real mesh, keeping its own materials."""
    comp = actor.get_component_by_class(unreal.StaticMeshComponent)
    comp.set_static_mesh(mesh)
    for i in range(len(mesh.static_materials)):
        comp.set_material(i, mesh.get_material(i))
    dress(comp)
    comp.set_relative_scale3d(unreal.Vector(*rel_scale))
    comp.set_relative_rotation(rel_rot or unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, False)
    comp.set_relative_location(rel_loc, False, False)


CUSTOM = "/Game/GriyaSunyata/Models/custom"
LOCAL_PARENT = "/Game/GriyaSunyata/Materials/M_Griya_SurfaceLocal"
# slot name on a Blender-made mesh -> (texture set, tile size cm, tint). Mapped in the mesh's own space, so it moves with it.
LOCAL_SURFACES = {
    "Wood":        ("dark_wood", 140.0, (0.50, 0.42, 0.36)),
    "PaintedWood": ("wood_peeling_paint_weathered", 90.0, (0.70, 0.80, 0.72)),
    "Steel":       ("rusty_metal_02", 110.0, (0.42, 0.46, 0.42)),
    "Bark":        ("bark_brown_02", 170.0, (0.60, 0.55, 0.50)),
    "Brick":       ("castle_brick_02_red", 200.0, (0.85, 0.80, 0.78)),
    "Plaster":     ("painted_plaster_wall", 250.0, (0.80, 0.80, 0.76)),
    "Rock":        ("mossy_rock", 130.0, (0.62, 0.66, 0.58)),
}
# slot name -> ready-made material (built by Scripts/import_outdoor.py); these use the mesh UVs
SLOT_MATERIALS = {
    "RoofTile":    "/Game/GriyaSunyata/Materials/Graybox/MI_Griya_RoofTile",
    "LeafBroad":   "/Game/GriyaSunyata/Materials/Graybox/MI_Griya_LeafBroad",
    "LeafBamboo":  "/Game/GriyaSunyata/Materials/Graybox/MI_Griya_LeafBamboo",
    "Fern":        "/Game/GriyaSunyata/Materials/Graybox/MI_Griya_Fern",
    "Taro":        "/Game/GriyaSunyata/Materials/Graybox/MI_Griya_Taro",
    "Grass":       "/Game/GriyaSunyata/Materials/Graybox/MI_Griya_Grass",
    "LeafDry":     "/Game/GriyaSunyata/Materials/Graybox/MI_Griya_LeafDry",
    "ClockFace":   "/Game/GriyaSunyata/Materials/Graybox/MI_Griya_ClockFace",
    "BookCover":   "/Game/GriyaSunyata/Models/book_encyclopedia_set_01/book_encyclopedia_set_01_1k/Materials/book_encyclopedia_set_01_cover",          # the Poly Haven encyclopedia set, merged into rows by build_books.py
    "BookPaper":   "/Game/GriyaSunyata/Models/book_encyclopedia_set_01/book_encyclopedia_set_01_1k/Materials/book_encyclopedia_set_01_paper",
    "WindowGlass": "/Game/GriyaSunyata/Materials/M_Griya_Glass",
}


def get_surface_local(name):
    tex_set, size, tint = LOCAL_SURFACES[name]
    path = f"{MAT_DIR}/MI_GriyaLocal_{name}"
    mi = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
    if mi is None:
        mi = tools.create_asset(f"MI_GriyaLocal_{name}", MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, unreal.load_asset(LOCAL_PARENT))
    for param, suffix in (("BaseColorMap", "diff"), ("NormalMap", "nor_dx"), ("ARMMap", "arm")):
        mel.set_material_instance_texture_parameter_value(mi, param, unreal.load_asset(f"{TEX_DIR}/T_{tex_set}_{suffix}"))
    mel.set_material_instance_scalar_parameter_value(mi, "TextureSize", size)
    mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
    unreal.EditorAssetLibrary.save_loaded_asset(mi, only_if_is_dirty=False)
    return mi


def custom_mesh(name):
    mesh = unreal.load_asset(f"{CUSTOM}/{name}/StaticMeshes/{name}")     # layout the glb importer produces
    if mesh is None:
        raise RuntimeError(f"custom mesh not imported: {name}")
    return mesh


def dress(comp):
    """Swap the flat wood / paint / steel of a Blender-made mesh for the textured versions."""
    mesh = comp.static_mesh
    for i, slot in enumerate(mesh.static_materials):
        name = str(slot.material_slot_name)
        if name in LOCAL_MATS:
            comp.set_material(i, LOCAL_MATS[name])
        elif name in SLOT_MATS:
            comp.set_material(i, SLOT_MATS[name])


def custom(label, name, x, y, z, folder, yaw=0.0, scale=(1.0, 1.0, 1.0), collision="box"):
    """Static Blender-made prop, placed by its own origin. collision: "box", "triangles" or None."""
    mesh = custom_mesh(name)
    if collision == "box":
        ensure_box_collision(mesh)
    elif collision == "triangles":
        use_triangle_collision(mesh)
    actor = eas.spawn_actor_from_object(mesh, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    actor.set_actor_scale3d(unreal.Vector(*scale))
    actor.set_actor_label(label)
    actor.set_folder_path(f"{ROOT_FOLDER}/{folder}")
    dress(actor.static_mesh_component)
    if collision is None:
        actor.static_mesh_component.set_collision_profile_name("NoCollision")
    return actor


def pickup_mesh(label, name, x, y, z, folder, item_id, scale=1.0, rot=None):
    """Item with a real mesh that goes into the inventory when used."""
    actor = _spawn_bp(PICKUP, label, folder, x, y, z)
    mesh = custom_mesh(name)
    ensure_box_collision(mesh)
    use_mesh(actor, mesh, unreal.Vector(0.0, 0.0, 0.0), rot, (scale, scale, scale))
    actor.set_editor_property("PromptText", f"Ambil {item_id}")
    actor.set_editor_property("HandItemMesh", mesh)     # shown in the hand while it is picked up
    actor.set_editor_property("UseSound", sound("pickup"))
    ACTORS[label] = actor
    actor.set_editor_property("ItemID", item_id)
    return actor


def note_mesh(label, name, x, y, z, folder, prompt, note, yaw=0.0, scale=1.0):
    """Readable paper or book with a real mesh."""
    actor = _spawn_bp(INTERACTABLE, label, folder, x, y, z, yaw=yaw)
    mesh = custom_mesh(name)
    ensure_box_collision(mesh)
    use_mesh(actor, mesh, unreal.Vector(0.0, 0.0, 0.0), None, (scale, scale, scale))
    actor.set_editor_property("PromptText", prompt)
    set_note(actor, *note)
    return actor


def baseboard(label, x0, y0, x1, y1, folder, face):
    """Skirting board along a wall from (x0, y0) to (x1, y1). face = side it sticks out to: "+x", "-x", "+y" or "-y"."""
    yaw = {"+y": 0.0, "-y": 180.0, "+x": -90.0, "-x": 90.0}[face]
    length = max(abs(x1 - x0), abs(y1 - y0))
    return custom(label, "baseboard", (x0 + x1) / 2.0, (y0 + y1) / 2.0, 0.0, folder, yaw=yaw, scale=(length / 120.0, 1.0, 1.0), collision=None)


def find_rotation(pairs):
    """Right-angle rotation that maps each source axis onto its target axis."""
    for roll in (0.0, 90.0, -90.0, 180.0):
        for pitch in (0.0, 90.0, -90.0, 180.0):
            for yaw in (0.0, 90.0, -90.0, 180.0):
                rot = unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)
                if all((rotate(unreal.Vector(*a), rot) - unreal.Vector(*b)).length() < 0.01 for a, b in pairs):
                    return rot
    raise RuntimeError("no right-angle rotation matches")


def suitcase(folder, x, y_back, z, lock_code):
    """Vintage suitcase lying flat, hinge at the back, clasp side facing +Y. Returns the lid actor."""
    parts = model_parts("vintage_suitcase")
    s = 1.073                                   # body depth 55.9 cm -> 60 cm
    rot = find_rotation([((0, 1, 0), (0, 0, 1)), ((0, 0, 1), (0, 1, 0))])   # shell thickness up, handle to the front
    back_bottom = unreal.Vector(45.8, -12.9, 0.0) * s      # model point that sits on (x, y_back, z)
    hinge = unreal.Vector(45.8, 0.55, 0.0) * s             # seam between the shells, on the hinge edge
    origin = unreal.Vector(x, y_back, z) - rotate(back_bottom, rot)
    for name in ("vintage_suitcase_01_bottom", "vintage_suitcase_01_clasp", "vintage_suitcase_01_handle"):
        mesh = parts[name]
        if name.endswith("bottom"):
            use_triangle_collision(mesh)
        actor = eas.spawn_actor_from_object(mesh, origin, rot)
        actor.set_actor_scale3d(unreal.Vector(s, s, s))
        actor.set_actor_label("KT_Puzzle2_Koper" if name.endswith("bottom") else f"KT_Puzzle2_Koper_{name.split('_')[-1]}")
        actor.set_folder_path(f"{ROOT_FOLDER}/{folder}")
    hinge_world = origin + rotate(hinge, rot)
    lid = openable("KT_Puzzle2_Koper_Tutup", (hinge_world.x, hinge_world.y, hinge_world.z), (10, 10, 10), (0, 0, 0), "Fabric", folder,
                   "Buka / tutup koper", open_rot=LID_OPEN_ROT, locked=True, locked_prompt="Koper terkunci gembok kombinasi", kind="lid")
    top = parts["vintage_suitcase_01_top"]
    ensure_box_collision(top)
    use_mesh(lid, top, rotate(hinge, rot) * -1.0, rot, (s, s, s))
    front_y = y_back + 55.9 * s
    combination_lock("KT_Puzzle2_GembokKombinasi", (x, front_y + 1.5, z + 7.5), (46, 3, 12), lock_code, lid, folder, dial_size=(9.0, 4.0, 9.0), view_angle=42.0)
    return lid


FLICKER = "/Game/Variant_Horror/Blueprints/Light/Assets/Materials/LF_Flicker"
DUST = "/Game/Variant_Horror/Blueprints/Light/Assets/NS_DustMote"
GLOW_PARENT = "/Game/GriyaSunyata/Materials/M_Griya_Glow"
LAMP_COLOR = (255, 152, 66)       # oil flame
BULB_COLOR = (255, 196, 140)      # old incandescent bulb
MOON_COLOR = (150, 180, 255)


def _setup_light(comp, intensity, radius, color, shadows, flicker, scatter):
    comp.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    comp.set_intensity(intensity)
    comp.set_light_color(unreal.LinearColor(color[0] / 255.0, color[1] / 255.0, color[2] / 255.0, 1.0))
    comp.set_mobility(unreal.ComponentMobility.MOVABLE)
    # as a property, and after the mobility change: set_attenuation_radius() before it left every light of the
    # saved level at the default 1000
    comp.set_editor_property("attenuation_radius", radius)
    comp.set_cast_shadows(shadows)
    comp.set_editor_property("volumetric_scattering_intensity", scatter)
    if flicker:
        comp.set_light_function_material(unreal.load_asset(FLICKER))


def light(label, x, y, z, folder, intensity=8.0, radius=650.0, color=LAMP_COLOR, shadows=True, flicker=False, scatter=1.0):
    """Point light. The sanity meter counts the player as 'in light' near any visible one."""
    actor = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z))
    actor.set_actor_label(label)
    actor.set_folder_path(f"{ROOT_FOLDER}/{folder}")
    c = actor.point_light_component
    _setup_light(c, intensity, radius, color, shadows, flicker, scatter)
    c.set_editor_property("source_radius", 3.0)
    return actor


def spot(label, x, y, z, folder, pitch, yaw, intensity, radius, color, outer=40.0, inner=18.0, scatter=3.0):
    actor = eas.spawn_actor_from_class(unreal.SpotLight, unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
    actor.set_actor_label(label)
    actor.set_folder_path(f"{ROOT_FOLDER}/{folder}")
    c = actor.spot_light_component
    _setup_light(c, intensity, radius, color, True, False, scatter)
    c.set_outer_cone_angle(outer)
    c.set_inner_cone_angle(inner)
    return actor


def dust(label, x, y, z, folder):
    actor = eas.spawn_actor_from_object(unreal.load_asset(DUST), unreal.Vector(x, y, z), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    actor.set_actor_label(label)
    actor.set_folder_path(f"{ROOT_FOLDER}/{folder}")
    return actor


def get_glow(name, color, strength):
    path = f"{MAT_DIR}/MI_Glow_{name}"
    mi = unreal.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
    if mi is None:
        mi = tools.create_asset(f"MI_Glow_{name}", MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, unreal.load_asset(GLOW_PARENT))
    mel.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(color[0], color[1], color[2], 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, "Strength", strength)
    unreal.EditorAssetLibrary.save_loaded_asset(mi, only_if_is_dirty=False)
    return mi


def post_process(settings, **values):
    """Set post-process fields together with their override flags."""
    for name, value in values.items():
        try:
            settings.set_editor_property(f"override_{name}", True)
            settings.set_editor_property(name, value)
        except Exception as exc:
            print(f"post-process field skipped: {name} ({exc})")
    return settings


def room_shell(folder, x0, y0, x1, y1, height, floor="FloorWood", wall="Wall"):
    """Floor and ceiling slabs for an interior of x0..x1, y0..y1."""
    box(f"{folder}_Floor", x0 - T, y0 - T, -T, x1 + T, y1 + T, 0, floor, folder)
    box(f"{folder}_Ceiling", x0 - T, y0 - T, height, x1 + T, y1 + T, height + T, "Ceiling", folder)


def wall_x(label, x, y0, y1, height, folder, mat="Wall", door=None, door_h=DOOR_H, window=None):
    """Wall running along Y at x..x+T. door = (ya, yb) cuts an opening; window = (ya, yb, z0, z1) cuts one above a sill."""
    if window:
        ya, yb, z0, z1 = window
        box(f"{label}_A", x, y0, 0, x + T, ya, height, mat, folder)
        box(f"{label}_B", x, yb, 0, x + T, y1, height, mat, folder)
        box(f"{label}_Sill", x, ya, 0, x + T, yb, z0, mat, folder)
        box(f"{label}_Lintel", x, ya, z1, x + T, yb, height, mat, folder)
        return
    if door is None:
        box(label, x, y0, 0, x + T, y1, height, mat, folder)
        return
    ya, yb = door
    box(f"{label}_A", x, y0, 0, x + T, ya, height, mat, folder)
    box(f"{label}_B", x, yb, 0, x + T, y1, height, mat, folder)
    box(f"{label}_Lintel", x, ya, door_h, x + T, yb, height, mat, folder)


def wall_y(label, y, x0, x1, height, folder, mat="Wall", door=None, door_h=DOOR_H, window=None):
    """Wall running along X at y..y+T. door = (xa, xb) cuts an opening; window = (xa, xb, z0, z1) cuts one above a sill."""
    if window:
        xa, xb, z0, z1 = window
        box(f"{label}_A", x0, y, 0, xa, y + T, height, mat, folder)
        box(f"{label}_B", xb, y, 0, x1, y + T, height, mat, folder)
        box(f"{label}_Sill", xa, y, 0, xb, y + T, z0, mat, folder)
        box(f"{label}_Lintel", xa, y, z1, xb, y + T, height, mat, folder)
        return
    if door is None:
        box(label, x0, y, 0, x1, y + T, height, mat, folder)
        return
    xa, xb = door
    box(f"{label}_A", x0, y, 0, xa, y + T, height, mat, folder)
    box(f"{label}_B", xb, y, 0, x1, y + T, height, mat, folder)
    box(f"{label}_Lintel", xa, y, door_h, xb, y + T, height, mat, folder)


SHELF_LEVELS = (11, 39, 67, 96, 128, 166)       # top of each board of wooden_bookshelf_worn, cm above its foot
BOOK_LENGTH = {"books_row_a": 54.0, "books_row_b": 44.5, "books_stack": 26.6}


def fill_shelf(label, cx, cy, folder, rng):
    """Books for a bookshelf standing at (cx, cy) with its open side toward -X: every board gets a different
    mix of rows and piles, and some of each board is left bare, as in a library nobody has tidied since 1988."""
    mixes = (("books_row_a", "books_row_b"), ("books_row_a",), ("books_row_b", "books_stack"), ("books_stack", "books_row_a"),
             ("books_row_b",), ("books_row_a", "books_stack"), ())
    for level, z in enumerate(SHELF_LEVELS):
        y = cy - 61.0 + rng.uniform(0.0, 6.0)
        for n, name in enumerate(rng.choice(mixes)):
            y += rng.uniform(0.0, 14.0) if n else 0.0
            if y + BOOK_LENGTH[name] > cy + 62.0:
                break
            # spines 4 cm back from the front edge; yaw 90 turns the row along +Y with the spines to -X
            custom(f"{label}_Buku_{level}_{n}", name, cx - 13.0, y, z + 0.2, folder, yaw=90.0, collision=None).static_mesh_component.set_cast_shadow(False)
            y += BOOK_LENGTH[name] + 1.0


def portrait(actors, picture):
    """Hang a photograph in a frame placed by prop(): its canvas part gets the picture."""
    for actor in actors:
        if actor.get_actor_label().endswith("_canvas"):
            actor.static_mesh_component.set_material(0, unreal.load_asset(f"/Game/GriyaSunyata/Materials/Graybox/MI_Griya_{picture}"))


def build_bedroom():
    f = "01_KamarTidur"
    R = unreal.Rotator
    zero = unreal.Vector(0.0, 0.0, 0.0)
    room_shell(f, 0, 0, 500, 600, H)
    wall_x("KT_Wall_West", -T, -T, 600 + T, H, f, window=(420, 540, 95, 235))
    wall_y("KT_Wall_North", -T, 0, 500, H, f)
    wall_y("KT_Wall_South", 600, 0, 500, H, f)
    wall_x("KT_Wall_East", 500, -T, 600 + T, H, f, door=(250, 360))
    # panelled door to the study: hinged on the study side, swings into the study
    door = openable("KT_Door_Bedroom", (520, 252, 0), (6, 108, 216), (-3, 54, 108), "Wood", f, "Buka / tutup pintu",
                    open_rot=(0.0, 0.0, -90.0), locked=True, locked_prompt="Pintu terkunci", required_item="Kunci Kamar")
    ensure_box_collision(custom_mesh("door"))
    use_mesh(door, custom_mesh("door"), unreal.Vector(-3.0, 1.0, 0.0), R(roll=0.0, pitch=0.0, yaw=90.0), (108.0 / 110.0, 1.0, 1.0))
    custom("KT_Door_Bedroom_Kusen", "door_frame", 510, 305, 0, f, yaw=90.0, collision=None)
    baseboard("KT_Plint_Barat_A", 0, 0, 0, 300, f, "+x")
    baseboard("KT_Plint_Barat_B", 0, 420, 0, 600, f, "+x")
    baseboard("KT_Plint_Utara", 0, 0, 500, 0, f, "+y")
    baseboard("KT_Plint_Selatan", 0, 600, 500, 600, f, "-y")
    baseboard("KT_Plint_Timur_A", 500, 0, 500, 238, f, "-x")
    baseboard("KT_Plint_Timur_B", 500, 372, 500, 600, f, "-x")

    # carved bed, head against the north wall, and the nightstand with the 1988 letter
    prop("KT_Bed", "GothicBed_01", 110, 124, 0, f)
    prop("KT_Nakas", "ClassicNightstand_01", 230, 42, 0, f)
    note_mesh("KT_Clue_Surat1988", "letter", 217, 42, 70.2, f, "Baca surat", SURAT_1988, yaw=8.0, scale=0.75)
    prop("KT_LampuMinyak_Nakas", "vintage_oil_lamp", 246, 44, 70, f, collide_parts=[])
    light("KT_Light_LampuNakas", 246, 44, 121, f, intensity=LAMP_CD, radius=LAMP_REACH, flicker=True)

    # writing desk against the south wall; Puzzle 1 is its locked drawer, the tray and contents ride along
    custom("KT_Meja", "desk", 230, 563, 0, f, yaw=180.0, collision="triangles")
    drawer = openable("KT_Puzzle1_Laci", (285.5, 536.5, 49), (41, 3, 24), (0, 0, 12), "Wood", f, "Buka / tutup laci",
                      open_offset=(0.0, -45.0, 0.0), locked=True, locked_prompt="Laci terkunci", required_item="Kunci Laci", kind="drawer")
    use_triangle_collision(custom_mesh("desk_drawer"))
    use_mesh(drawer, custom_mesh("desk_drawer"), zero, R(roll=0.0, pitch=0.0, yaw=180.0), (1.0, 0.9, 1.0))
    attach(pickup_mesh("KT_Item_BateraiAA", "battery", 277, 552, 52.6, f, "Baterai AA", scale=2.2, rot=R(roll=0.0, pitch=0.0, yaw=25.0)), drawer)
    attach(note_mesh("KT_Clue_CatatanHarian", "diary", 292, 562, 51.1, f, "Baca catatan harian", CATATAN_HARIAN, yaw=-10.0), drawer)
    prop("KT_Chair", "WoodenChair_01", 230, 480, 0, f, yaw=CHAIR_YAW_FACING_SOUTH, scale=0.55)
    prop("KT_LampuMinyak", "vintage_oil_lamp", 185, 565, 78, f, collide_parts=[])
    light("KT_Light_LampuMeja", 185, 565, 129, f, intensity=LAMP_CD * 0.7, radius=LAMP_REACH, flicker=True)

    # suitcase with the 4-digit lock (Puzzle 2, code 1928) on a low table in the north-east corner
    prop("KT_Bangku_Koper", "WoodenTable_01", 425, 50, 0, f, scale=(0.6, 1.1, 0.82))      # 108 x 72 x 45 cm
    suitcase(f, 425, 20, 45, 1928)
    # contents lie in the suitcase tray, covered by the closed lid
    pickup_mesh("KT_Item_SenterUV", "torch", 408, 44, 51.6, f, "Senter UV (tanpa baterai)", scale=1.15, rot=R(roll=0.0, pitch=0.0, yaw=10.0))
    pickup_mesh("KT_Item_KunciKamar", "key", 436, 46, 49.0, f, "Kunci Kamar", scale=1.3, rot=R(roll=0.0, pitch=0.0, yaw=-30.0))

    # wardrobe on the east wall
    prop("KT_Lemari", "vintage_cabinet_01", 465, 486, 0, f, yaw=-90.0, main="vintage_cabinet_01_body")

    # loose skirting board on the west wall: slide it aside and the drawer key hangs on a nail behind it
    trim = openable("KT_Clue_LisDinding", (0, 360, 0), (4, 120, 20), (2, 0, 10), "Wood", f, "Geser lis dinding",
                    open_offset=(0.0, -125.0, 0.0), kind="trim")
    ensure_box_collision(custom_mesh("baseboard"))
    use_mesh(trim, custom_mesh("baseboard"), zero, R(roll=0.0, pitch=0.0, yaw=-90.0))
    pickup_mesh("KT_Item_KunciLaci", "key", 1.3, 360, 4.5, f, "Kunci Laci", scale=1.3, rot=R(roll=0.0, pitch=90.0, yaw=0.0))

    # phosphor scribble on the north wall (Puzzle 3), only there while the UV torch is carried
    uv = _spawn_bp(UV_CLUE, "KT_Puzzle3_CoretanUV", f, 330, 0.8, 160)
    _shape_mesh(uv, (100, 1.5, 70), (0.0, 0.0, 0.0), "Wall")
    set_text(uv, "104.2", (0.0, 1.2, 0.0), 90.0, 30.0)
    uv.set_editor_property("PromptText", "Periksa coretan fosfor")
    set_note(uv, *CORETAN_UV)
    uv.set_editor_property("UseSound", None)        # writing on the wall: nothing to rustle
    uv.set_actor_hidden_in_game(True)

    # barred window in the west wall, shutters open to the forest; the moon comes in through the panes
    custom("KT_Jendela", "window_open", 0, 480, 95, f, yaw=-90.0)
    spot("KT_Light_Bulan", -190, 480, 290, f, pitch=-33.0, yaw=0.0, intensity=MOON_CD * 2.2, radius=MOON_REACH, color=MOON_COLOR, outer=30.0, inner=14.0)
    dust("KT_Debu_Jendela", 150, 480, 120, f)


def build_study():
    f = "02_RuangKerja"
    room_shell(f, 520, 0, 1220, 600, H, floor="FloorTile")
    wall_y("RK_Wall_North", -T, 520, 1220 + T, H, f, window=(820, 940, 95, 235))
    custom("RK_Jendela", "window_open", 880, 0, 95, f, yaw=0.0)      # behind the desk chair, looking north into the trees
    wall_x("RK_Wall_East", 1220, 0, 600 + T, H, f)
    wall_y("RK_Wall_South", 600, 520, 1220, H, f, door=(820, 940))
    R = unreal.Rotator
    zero = unreal.Vector(0.0, 0.0, 0.0)
    door = openable("RK_Door_Corridor", (822, 620, 0), (116, 6, 216), (58, -3, 108), "Wood", f, "Buka / tutup pintu",
                    open_rot=(0.0, 0.0, 90.0))
    use_mesh(door, custom_mesh("door"), unreal.Vector(0.0, -3.0, 0.0), None, (116.0 / 110.0, 1.0, 1.0))
    custom("RK_Door_Corridor_Kusen", "door_frame", 880, 610, 0, f, scale=(120.0 / 110.0, 1.0, 1.0), collision=None)
    baseboard("RK_Plint_Barat_A", 520, 0, 520, 238, f, "+x")
    baseboard("RK_Plint_Barat_B", 520, 372, 520, 600, f, "+x")
    baseboard("RK_Plint_Utara", 520, 0, 1220, 0, f, "+y")
    baseboard("RK_Plint_Timur", 1220, 0, 1220, 600, f, "-x")
    baseboard("RK_Plint_Selatan_A", 520, 600, 806, 600, f, "-y")
    baseboard("RK_Plint_Selatan_B", 954, 600, 1220, 600, f, "-y")

    # five-drawer bureau desk, facing the door
    prop("RK_Desk", "WoodenTable_01", 880, 155, 0, f, scale=(1.1, 1.35, 1.42))     # 198 x 89 x 78 cm
    prop("RK_Chair", "WoodenChair_01", 880, 62, 0, f, yaw=CHAIR_YAW_FACING_SOUTH, scale=0.55)
    prop("RK_LampuMinyak", "vintage_oil_lamp", 950, 150, 78, f, collide_parts=[])

    # sliding bookshelves on the east wall (the first hides the library later)
    prop("RK_RakBuku_Geser", "wooden_bookshelf_worn", 1190, 170, 0, f, yaw=-90.0)
    prop("RK_RakBuku_2", "wooden_bookshelf_worn", 1190, 420, 0, f, yaw=-90.0)
    shelf_rng = random.Random(1988)
    fill_shelf("RK_RakBuku_Geser", 1190, 170, f, shelf_rng)
    fill_shelf("RK_RakBuku_2", 1190, 420, f, shelf_rng)

    # wall safe (Puzzle 5) and the family portraits on the north wall
    custom("RK_Puzzle5_Brankas", "safe_body", 1075, 0, 110, f, collision="triangles")
    safe_door = openable("RK_Puzzle5_Brankas_Pintu", (1044, 28, 114), (62, 4, 52), (31, 2, 26), "Iron", f, "Buka / tutup brankas",
                         open_rot=(0.0, 0.0, 90.0), locked=True, locked_prompt="Brankas terkunci", required_item="Kunci Brankas", kind="safe")
    ensure_box_collision(custom_mesh("safe_door"))
    use_mesh(safe_door, custom_mesh("safe_door"), zero)
    pickup_mesh("RK_Item_KunciGerbang", "key", 1069, 20.5, 114.6, f, "Kunci Gerbang", scale=1.4, rot=R(roll=0.0, pitch=0.0, yaw=15.0))
    portrait(prop("RK_Lukisan_Silsilah_1", "fancy_picture_frame_02", 630, 4.5, 140, f, yaw=FRAME_YAW_FACING_SOUTH, main="fancy_picture_frame_02", collide_parts=[]),
             "PortraitIbu")
    portrait(prop("RK_Lukisan_Silsilah_2", "fancy_picture_frame_01", 735, 1.5, 160, f, yaw=FRAME_YAW_FACING_SOUTH, main="fancy_picture_frame_01", collide_parts=[]),
             "PortraitKeluarga")

    # fuse box on the west wall, south of the bedroom door
    global FUSE
    FUSE = _spawn_bp(FUSE_BOX, "RK_Puzzle_KotakSekring", f, 520, 475, 120, yaw=-90.0)
    ensure_box_collision(custom_mesh("fuse_box"))
    use_mesh(FUSE, custom_mesh("fuse_box"), zero)
    pickup_mesh("RK_Item_Sekring", "fuse", 868, 156, 78.3, f, "Sekring", scale=1.6)

    # grandfather clock (Puzzle 4, 07:35) in the south-west corner
    # the model's dial is on its +Y side, so it is turned to face the room (north)
    clock = prop("RK_Puzzle4_JamBandul", "vintage_grandfather_clock_01", 567.5, 566.3, 0, f, yaw=180.0, main="vintage_grandfather_clock_01_Body")
    # the model's dial is blank: its two loose hands go, and a painted dial with its own hands sits just behind the glass
    for part in clock:
        if part.get_actor_label().endswith("Hand"):
            eas.destroy_actor(part)
            continue
        comp = part.static_mesh_component            # the hood's pane was imported as a black sheet: make it glass
        for i, slot in enumerate(comp.static_mesh.static_materials):
            if str(slot.material_slot_name).endswith("_glass"):
                comp.set_material(i, SLOT_MATS["WindowGlass"])
    custom("RK_Puzzle4_JamBandul_Muka", "clock_face", 567.5, 556.4, 173.5, f, yaw=180.0, collision=None).static_mesh_component.set_cast_shadow(False)
    # setting the time to 07:35 pops the base drawer open
    clock_drawer = openable("RK_Puzzle4_LaciJam", (567.5, 543, 20), (45, 4, 26), (0, 0, 13), "Wood", f, "Buka / tutup laci jam",
                            open_offset=(0.0, -32.0, 0.0), locked=True, locked_prompt="Laci jam terkunci rapat", kind="clock")
    # low front and the key well back in the tray, so it can be reached without standing right over the drawer
    use_mesh(clock_drawer, custom_mesh("desk_drawer"), zero, R(roll=0.0, pitch=0.0, yaw=180.0), (1.08, 0.48, 0.85))
    attach(pickup_mesh("RK_Item_KunciBrankas", "key", 562, 563, 22.4, f, "Kunci Brankas", scale=1.3, rot=R(roll=0.0, pitch=0.0, yaw=40.0)), clock_drawer)
    combination_lock("RK_Puzzle4_PenyetelWaktu", (567.5, 543.5, 120), (46, 3, 14), 735, clock_drawer, f, facing=-1, view_angle=18.0)

    # tube radio on a side table in the south-east corner
    prop("RK_Meja_Radio", "side_table_01", 1127.5, 572, 0, f)
    radio = _spawn_bp(RADIO, "RK_Puzzle4_RadioTabung", f, 1127.5, 572, 72.4)
    ensure_box_collision(custom_mesh("radio"))
    use_mesh(radio, custom_mesh("radio"), zero, R(roll=0.0, pitch=0.0, yaw=180.0))
    set_text(radio, "100.0", (0.0, -16.1, -8.5), -90.0, 4.2)
    radio.set_editor_property("UseSound", sound("radio_knob"))
    radio.set_editor_property("PowerSource", FUSE)

    light("RK_Light_LampuMeja", 950, 150, 129, f, intensity=LAMP_CD, radius=LAMP_REACH, flicker=True)
    dust("RK_Debu_Meja", 900, 200, 150, f)
    POWERED.append(light("RK_Light_Gantung", 870, 330, 268, f, intensity=BULB_CD, radius=BULB_REACH, color=BULB_COLOR))


def build_corridor():
    f = "03_LorongGerbang"
    room_shell(f, 780, 640, 980, 1620, HC, floor="FloorStone")   # starts behind the study wall, so its slabs do not poke through
    wall_x("LG_Wall_West", 760, 620, 1620 + T, HC, f, mat="Brick")
    wall_x("LG_Wall_East", 980, 620, 1620 + T, HC, f, mat="Brick")
    wall_y("LG_Wall_Gate", 1620, 780, 980, HC, f, mat="Brick", door=(810, 950), door_h=240)
    # iron gate, swings out into the yard; needs the key from the wall safe
    gate = openable("LG_Gate", (811, 1640, 0), (138, 6, 236), (69, -3, 118), "Iron", f, "Buka gerbang",
                    open_rot=(0.0, 0.0, 90.0), locked=True, locked_prompt="Gerbang terkunci", required_item="Kunci Gerbang", kind="gate")
    leaf = model_parts("large_iron_gate")["large_iron_gate_left_door"]     # x -143.4..-0.1, z -0.8..292.1
    ensure_box_collision(leaf)
    gx, gz = 138.0 / 143.3, 236.0 / 292.9
    use_mesh(gate, leaf, unreal.Vector(143.4 * gx, -3.0, 0.8 * gz), rel_scale=(gx, 1.0, gz))
    POWERED.append(light("LG_Light_1", 880, 900, 225, f, intensity=BULB_CD * 0.45, radius=LAMP_REACH + 60.0, color=BULB_COLOR, flicker=True))
    POWERED.append(light("LG_Light_2", 880, 1350, 225, f, intensity=BULB_CD * 0.45, radius=LAMP_REACH + 60.0, color=BULB_COLOR, shadows=False))


def fence_run(label, x0, y0, x1, y1, folder):
    """Brick-and-iron fence in a straight line: pillars at both ends and between bays of about 3 m."""
    length = math.hypot(x1 - x0, y1 - y0)
    bays = max(1, round(length / 344.0))
    step = length / bays
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    yaw = 0.0 if abs(uy) < 0.5 else 90.0
    for i in range(bays + 1):
        custom(f"{label}_Pilar{i}", "fence_pillar", x0 + ux * step * i, y0 + uy * step * i, GROUND_Z, folder)
    for i in range(bays):
        custom(f"{label}_Bay{i}", "fence_section", x0 + ux * step * (i + 0.5), y0 + uy * step * (i + 0.5), GROUND_Z, folder,
               yaw=yaw, scale=((step - 44.0) / 300.0, 1.0, 1.0))


GROUND_Z = -4.0     # the forest floor sits just under the house floors, so the two never fight for the same plane
# (x0, y0, x1, y1) where nothing may grow: the house, the passage to the gate, the yard, the path out
KEEP_OUT = ((-20, -20, 1240, 620), (760, 620, 1000, 1640), (380, 1640, 1380, 2540), (790, 2540, 970, 3000))    # the path runs 5 m, then the forest closes over it


def _blocked(x, y, margin):
    return any(x0 - margin < x < x1 + margin and y0 - margin < y < y1 + margin for x0, y0, x1, y1 in KEEP_OUT)


def plant(label, name, x, y, folder, rng, scale=(0.85, 1.25), shadows=True):
    """One plant, turned and sized at random, never solid."""
    s = rng.uniform(*scale)
    actor = custom(label, name, x, y, GROUND_Z, folder, yaw=rng.uniform(0.0, 360.0), scale=(s, s, s * rng.uniform(0.92, 1.1)), collision=None)
    actor.static_mesh_component.set_cast_shadow(shadows)
    return actor


RIDGE_PROFILE = ((7000.0, -120.0), (8200.0, 380.0), (9800.0, 1100.0), (11800.0, 1750.0), (14000.0, 1900.0))   # as in hill_ring (build_outdoor.py)


def ridge_height(dist):
    """Height of the ridge at a distance from its centre, before the crest's own unevenness."""
    for (d0, h0), (d1, h1) in zip(RIDGE_PROFILE, RIDGE_PROFILE[1:]):
        if dist <= d1:
            return h0 + (h1 - h0) * max(dist - d0, 0.0) / (d1 - d0)
    return RIDGE_PROFILE[-1][1]


def build_forest():
    """Lowland forest all around the house: big trees and bamboo first, then undergrowth close to the walls."""
    f = "05_Hutan"
    rng = random.Random(FOREST_SEED)
    box("PK_Ground", -9000, -9000, GROUND_Z - T, 10500, 11000, GROUND_Z, "Ground", f)
    # a wooded ridge closes the view on every side, so the ground never ends in an edge
    ridge = custom("HT_Bukit", "hill_ring", 750, 1000, GROUND_Z, f, collision=None)
    ridge.static_mesh_component.set_material(0, MATS["GroundFar"])
    ridge.static_mesh_component.set_cast_shadow(False)

    # what the two windows look out on is placed by hand
    placed = []
    views = (("tree_b", -640, 330), ("tree_c", -980, 640), ("bamboo", -500, 800), ("tree_a", -1350, 250),
             ("tree_a", 1010, -660), ("tree_c", 1330, -500), ("bamboo", 540, -540), ("tree_b", 300, -900))
    for n, (name, x, y) in enumerate(views):
        plant(f"HT_View_{name}_{n}", name, x, y, f, rng)
        placed.append((x, y))
    # undergrowth under the windows; kept 2 m off the walls so no frond pokes through into a room
    close = (("taro", -230, 400), ("fern", -260, 560), ("fern", -215, 480), ("shrub", -330, 250), ("taro", -300, 660), ("fern", -400, 470),
             ("taro", 960, -230), ("fern", 800, -250), ("fern", 885, -215), ("shrub", 730, -330), ("taro", 1050, -310), ("fern", 990, -420))
    for n, (name, x, y) in enumerate(close):
        plant(f"HT_Dekat_{name}_{n}", name, x, y, f, rng, scale=(0.8, 1.0), shadows=False)

    kinds = ("tree_a", "tree_a", "tree_a", "tree_b", "tree_b", "tree_b", "tree_c", "tree_c", "bamboo")
    count = tries = 0
    while count < 95 and tries < 4000:
        tries += 1
        x, y = rng.uniform(-3000.0, 4200.0), rng.uniform(-3000.0, 5200.0)
        if _blocked(x, y, 330.0) or any((x - px) ** 2 + (y - py) ** 2 < 430.0 ** 2 for px, py in placed):
            continue
        near = math.hypot(x - 610.0, y - 900.0) < 2200.0
        plant(f"HT_Pohon_{count}", rng.choice(kinds), x, y, f, rng, shadows=near)
        placed.append((x, y))
        count += 1

    # trees up the ridge: far enough that their lowest detail level is drawn, close enough to break the skyline
    for n in range(70):
        ang = rng.uniform(0.0, math.tau)
        dist = rng.uniform(7400.0, 11500.0)
        x, y = 750.0 + math.cos(ang) * dist, 1000.0 + math.sin(ang) * dist
        tree = plant(f"HT_Jauh_{n}", rng.choice(("tree_a", "tree_b", "tree_c")), x, y, f, rng, scale=(1.1, 1.7), shadows=False)
        tree.set_actor_location(unreal.Vector(x, y, GROUND_Z + ridge_height(dist) - 150.0), False, False)   # rooted a little into the slope

    # wild grass over the clearing: thick near the house and in the yard, none on the path or inside
    count = tries = 0
    while count < 260 and tries < 6000:
        tries += 1
        x, y = rng.uniform(-1500.0, 2800.0), rng.uniform(-1400.0, 3700.0)
        indoors = any(x0 - 250 < x < x1 + 250 and y0 - 250 < y < y1 + 250 for x0, y0, x1, y1 in KEEP_OUT[:2])     # a patch reaches 2.3 m from its centre
        on_path = 700 < x < 1060 and 1640 < y < 3000
        if indoors or on_path:
            continue
        plant(f"HT_Rumput_{count}", "grass_patch", x, y, f, rng, scale=(0.9, 1.3), shadows=False)
        count += 1

    small = ("fern", "fern", "fern", "taro", "taro", "shrub", "shrub")
    count = tries = 0
    while count < 170 and tries < 6000:
        tries += 1
        x, y = rng.uniform(-1700.0, 2950.0), rng.uniform(-1700.0, 4300.0)
        if _blocked(x, y, 240.0):
            continue
        plant(f"HT_Semak_{count}", rng.choice(small), x, y, f, rng, scale=(0.8, 1.4), shadows=False)
        count += 1

    # the forest floor itself. Roots at the feet of the trees nearest the house:
    for n, (x, y) in enumerate(p for p in placed if math.hypot(p[0] - 610.0, p[1] - 900.0) < 2000.0):
        plant(f"HT_Akar_{n}", "root_a", x, y, f, rng, scale=(0.9, 1.35), shadows=False)
    # boulders in the corners of the yard (solid, clear of the path) and out among the trees
    for n, (x, y) in enumerate(((455, 1745), (1315, 1760), (1300, 2455), (460, 2430))):
        rock = custom(f"HT_Batu_Halaman_{n}", ("rock_a", "rock_b")[n % 2], x, y, GROUND_Z, f, yaw=rng.uniform(0.0, 360.0))
        rock.static_mesh_component.set_cast_shadow(False)
    count = tries = 0
    while count < 16 and tries < 2000:
        tries += 1
        x, y = rng.uniform(-1300.0, 2600.0), rng.uniform(-1200.0, 3600.0)
        if _blocked(x, y, 200.0):
            continue
        plant(f"HT_Batu_{count}", rng.choice(("rock_a", "rock_b")), x, y, f, rng, scale=(0.7, 1.5), shadows=False)
        count += 1
    # loose stones and fallen leaves, also in the yard and on the path; nothing indoors
    for name, label, total, scale in (("rock_small", "Kerikil", 46, (0.8, 1.5)), ("leaf_litter", "DaunGugur", 70, (0.8, 1.3))):
        count = tries = 0
        while count < total and tries < 4000:
            tries += 1
            x, y = rng.uniform(-900.0, 2300.0), rng.uniform(-800.0, 3300.0)
            if any(x0 - 190 < x < x1 + 190 and y0 - 190 < y < y1 + 190 for x0, y0, x1, y1 in KEEP_OUT[:2]):
                continue
            plant(f"HT_{label}_{count}", name, x, y, f, rng, scale=scale, shadows=False)
            count += 1


def build_yard():
    f = "04_Pekarangan"
    custom("PK_Atap_Rumah", "roof_main", 610, 300, H + T, f, collision=None)
    custom("PK_Atap_Lorong", "roof_corridor", 880, 1130, HC + T, f, collision=None)
    # fenced yard in front of the gate, with one gap in the far fence where the path leaves for the forest
    fence_run("PK_Pagar_Barat", 380, 1660, 380, 2540, f)
    fence_run("PK_Pagar_Timur", 1380, 1660, 1380, 2540, f)
    fence_run("PK_Pagar_Selatan_A", 380, 2540, 790, 2540, f)
    fence_run("PK_Pagar_Selatan_B", 970, 2540, 1380, 2540, f)
    fence_run("PK_Pagar_Utara_A", 380, 1660, 740, 1660, f)
    fence_run("PK_Pagar_Utara_B", 1020, 1660, 1380, 1660, f)

    trigger = _spawn_bp(ESCAPE, "PK_EscapeTrigger", f, 880, 1900, 100)
    trigger.set_actor_scale3d(unreal.Vector(10.4, 4.0, 3.0))     # fence to fence, so nobody slips past it into the forest
    trigger.set_editor_property("WinMessage", "Gerbang berderit di belakangmu. Hutan menelan Griya Sunyata, dan lonceng tengah malam tidak berdentang untukmu.")

    # the moon, high in the north-west: it reaches into both windows and lays tree shadows over the yard
    moon = eas.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(880, 2000, 900), unreal.Rotator(roll=0.0, pitch=MOON_PITCH, yaw=MOON_YAW))
    moon.set_actor_label("PK_Bulan")
    moon.set_folder_path(f"{ROOT_FOLDER}/{f}")
    c = moon.light_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_intensity(MOON_LUX)
    c.set_light_color(unreal.LinearColor(MOON_COLOR[0] / 255.0, MOON_COLOR[1] / 255.0, MOON_COLOR[2] / 255.0, 1.0))
    for name, value in (("dynamic_shadow_distance_movable_light", 5000.0), ("dynamic_shadow_cascades", 2),
                        ("volumetric_scattering_intensity", 1.5), ("atmosphere_sun_light", False)):
        try:
            c.set_editor_property(name, value)
        except Exception as exc:
            print(f"moon field skipped: {name} ({exc})")

    # distant lightning: every 9-24 s the moonlight jumps for a few frames, so the windows and the forest flash
    storm = _spawn_bp("/Game/GriyaSunyata/Blueprints/Puzzles/BP_Lightning", "PK_Petir", f, 880, 2000, 1200)
    storm.set_editor_property("Moon", moon)
    storm.set_editor_property("Base", MOON_LUX)

    sky = eas.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(880, 2000, 700))
    sky.set_actor_label("PK_SkyLight")
    sky.set_folder_path(f"{ROOT_FOLDER}/{f}")
    sc = sky.light_component
    sc.set_mobility(unreal.ComponentMobility.MOVABLE)
    sc.set_editor_property("real_time_capture", True)
    sc.set_intensity(NIGHT_SKY)

    # night sky: a photographed starfield with the moon, on a dome, turned so its moon stands where the moonlight comes from
    dome = eas.spawn_actor_from_object(unreal.load_asset("/Engine/EngineSky/SM_SkySphere"), unreal.Vector(880, 1000, 0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    dome.set_actor_label("PK_Langit")
    dome.set_folder_path(f"{ROOT_FOLDER}/{f}")
    dome.set_actor_scale3d(unreal.Vector(100.0, 100.0, 100.0))     # 4 km radius, well past the fog cutoff
    sky_mi = unreal.load_asset(f"{MAT_DIR}/MI_Griya_Sky")
    if sky_mi is None:
        sky_mi = tools.create_asset("MI_Griya_Sky", MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(sky_mi, unreal.load_asset("/Game/GriyaSunyata/Materials/M_Griya_Sky"))
    moon_azimuth = MOON_YAW + 180.0                                   # the moon is opposite to where its light travels
    mel.set_material_instance_scalar_parameter_value(sky_mi, "Yaw", ((SKY_MOON_U - 0.5) * 360.0 - moon_azimuth) % 360.0)
    mel.set_material_instance_scalar_parameter_value(sky_mi, "Brightness", SKY_BRIGHTNESS)
    unreal.EditorAssetLibrary.save_loaded_asset(sky_mi, only_if_is_dirty=False)
    comp = dome.static_mesh_component
    comp.set_material(0, sky_mi)
    comp.set_collision_profile_name("NoCollision")
    comp.set_cast_shadow(False)

    # thin cold haze everywhere, so lamp light and the moon beam hang in the air and far trees fade out
    fog = eas.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(880, 2000, 0))
    fog.set_actor_label("PK_Fog")
    fog.set_folder_path(f"{ROOT_FOLDER}/{f}")
    fc = fog.component
    for name, value in (("fog_density", FOG_DENSITY), ("fog_height_falloff", 0.02), ("enable_volumetric_fog", True),
                        ("volumetric_fog_scattering_distribution", 0.55), ("volumetric_fog_extinction_scale", 1.0),
                        ("volumetric_fog_distance", 3000.0), ("fog_inscattering_luminance", unreal.LinearColor(0.03, 0.04, 0.06, 1.0)),
                        ("fog_cutoff_distance", 20000.0)):      # the fog stops before the sky dome, so the stars stay clear
        try:
            fc.set_editor_property(name, value)
        except Exception as exc:
            print(f"fog field skipped: {name} ({exc})")


def build_gameplay():
    f = "00_Gameplay"
    start = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(290, 300, 100), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    start.set_actor_label("PlayerStart_KamarTidur")
    start.set_folder_path(f"{ROOT_FOLDER}/{f}")

    # look of the whole game: fixed exposure, cold shadows, grain, heavy vignette
    ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(600, 800, 100))
    ppv.set_actor_label("PP_Global")
    ppv.set_folder_path(f"{ROOT_FOLDER}/{f}")
    ppv.set_editor_property("unbound", True)
    ppv.set_editor_property("settings", post_process(
        ppv.get_editor_property("settings"),
        auto_exposure_min_brightness=EXPOSURE_EV, auto_exposure_max_brightness=EXPOSURE_EV,
        vignette_intensity=0.6, film_grain_intensity=0.35, bloom_intensity=0.8, scene_fringe_intensity=0.35,
        ambient_occlusion_intensity=0.9, ambient_occlusion_radius=90.0,
        color_saturation=unreal.Vector4(0.86, 0.86, 0.86, 1.0), color_contrast=unreal.Vector4(1.08, 1.08, 1.08, 1.0),
        color_gain_shadows=unreal.Vector4(0.92, 0.98, 1.08, 1.0), white_temp=6100.0))

    # what the screen turns into as sanity drains: the settings live in the BP_InsanityFX defaults,
    # the weight starts at 0 and BPC_Sanity raises it below EffectStart
    _spawn_bp("/Game/GriyaSunyata/Blueprints/Player/BP_InsanityFX", "FX_Insanity", f, 600, 800, 100)

    # autosave: stepping into the study writes the save. Loading it puts the bedroom in its solved state:
    # these pickups are gone, these doors and lids stand open, and the player carries what the bedroom gives.
    save = _spawn_bp(CHECKPOINT, "SAVE_RuangKerja", f, 590, 305, 100)
    save.set_editor_property("Index", 1)
    save.set_editor_property("GiveItems", ["Senter", "Kunci Laci", "Senter UV", "Kunci Kamar"])     # the inventory is replaced: the torch too
    save.set_editor_property("Remove", [ACTORS[n] for n in ("KT_Item_KunciLaci", "KT_Item_BateraiAA", "KT_Item_SenterUV", "KT_Item_KunciKamar")])
    save.set_editor_property("Open", [ACTORS[n] for n in ("KT_Clue_LisDinding", "KT_Puzzle1_Laci", "KT_Puzzle2_Koper_Tutup", "KT_Door_Bedroom")])

    # the second save: through the corridor door, with the whole study behind the player. The bedroom state of the
    # first save is repeated (a load restores one checkpoint), plus the study: power on, clock and safe open, its keys taken.
    lorong = _spawn_bp(CHECKPOINT, "SAVE_Lorong", f, 880, 770, 100)
    lorong.set_editor_property("Index", 2)
    lorong.set_editor_property("GiveItems", ["Senter", "Kunci Laci", "Senter UV", "Kunci Kamar", "Kunci Brankas", "Kunci Gerbang"])
    lorong.set_editor_property("Remove", [ACTORS[n] for n in ("KT_Item_KunciLaci", "KT_Item_BateraiAA", "KT_Item_SenterUV", "KT_Item_KunciKamar",
                                                              "RK_Item_Sekring", "RK_Item_KunciBrankas", "RK_Item_KunciGerbang")])
    lorong.set_editor_property("Open", [ACTORS[n] for n in ("KT_Clue_LisDinding", "KT_Puzzle1_Laci", "KT_Puzzle2_Koper_Tutup", "KT_Door_Bedroom",
                                                            "RK_Puzzle4_LaciJam", "RK_Puzzle5_Brankas_Pintu", "RK_Door_Corridor")])
    lorong.set_editor_property("Show", POWERED)
    lorong.set_editor_property("Power", [FUSE])

    # the woman in white: every 15-30 s she stands at one of these spots, where the player has a clear line to her.
    # Looking at her makes her go; ignoring her for 7 s costs sanity.
    shadow = _spawn_bp("/Game/GriyaSunyata/Blueprints/Puzzles/BP_Shadow", "FX_Bayangan", f, 60, 400, 0)
    shadow.set_editor_property("Spots", [unreal.Vector(x, y, 0.0) for x, y in SHADOW_SPOTS])


def rain_sheet(label, x0, y0, x1, y1, folder, z0=GROUND_Z, z1=560.0):
    """One upright sheet of falling rain from (x0, y0) to (x1, y1)."""
    length = math.hypot(x1 - x0, y1 - y0)
    actor = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0),
                                       unreal.Rotator(roll=90.0, pitch=0.0, yaw=math.degrees(math.atan2(y1 - y0, x1 - x0))))
    actor.set_actor_label(label)
    actor.set_folder_path(f"{ROOT_FOLDER}/{folder}")
    comp = actor.static_mesh_component
    comp.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
    comp.set_material(0, unreal.load_asset("/Game/GriyaSunyata/Materials/Graybox/MI_Griya_Rain"))
    comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    comp.set_cast_shadow(False)
    actor.set_actor_scale3d(unreal.Vector(length / 100.0, (z1 - z0) / 100.0, 1.0))
    return actor


def build_rain():
    """Rain falls everywhere outside, but only where the player can look does it need to be drawn: in front of
    the two windows, across the open yard and a little way down the path beyond the fence."""
    f = "07_Hujan"
    for i, x in enumerate((-70, -190, -340)):                       # west of the bedroom window
        rain_sheet(f"HJ_KamarTidur_{i}", x, 240, x, 720, f)
    for i, y in enumerate((-70, -190, -340)):                       # north of the study window
        rain_sheet(f"HJ_RuangKerja_{i}", 640, y, 1120, y, f)
    for i, y in enumerate(range(1730, 2960, 150)):                  # the yard and the path, seen from the gate
        rain_sheet(f"HJ_Halaman_X{i}", 330, y, 1430, y, f)
    for i, x in enumerate(range(430, 1400, 160)):
        rain_sheet(f"HJ_Halaman_Y{i}", x, 1690, x, 2620, f)


# the loading film: (start of the move, end of the move, what the camera looks at, torch-like light on the subject)
SHOTS = (
    ((-720, 668, 146), (-596, 606, 158), (60, 480, 172), False),        # the house in the rain, from the trees west of the bedroom window
    ((335, 215, 136), (296, 150, 118), (228, 45, 86), True),            # the oil lamp and the 1988 letter on the nightstand
    ((478, 232, 122), (446, 178, 100), (425, 52, 58), True),            # the suitcase and its number lock
    ((630, 250, 168), (700, 178, 172), (688, 0, 178), True),            # the family portraits
    ((604, 372, 150), (577, 452, 167), (567, 556, 173), True),          # the grandfather clock, stopped at 23:57
)


def build_shots():
    """Cameras for the film the menu plays while the game loads (WBP_Menu, tags Shot<n>a / Shot<n>b), and for the
    interiors a warm spot that lights the subject only while its shot is on screen (tag Shot<n>L)."""
    f = "00_Sinematik"
    for n, (start, end, target, lit) in enumerate(SHOTS, 1):
        for tag, at in (("a", start), ("b", end)):
            look = unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*at), unreal.Vector(*target))
            cam = eas.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(*at), look)
            cam.set_actor_label(f"SHOT_{n}{tag}")
            cam.set_folder_path(f"{ROOT_FOLDER}/{f}")
            cam.tags = [f"Shot{n}{tag}"]
            comp = cam.camera_component
            comp.set_editor_property("field_of_view", 52.0)
            comp.set_editor_property("constrain_aspect_ratio", False)
        if lit:
            beam = spot(f"SHOT_{n}_Lampu", *start, f, pitch=0.0, yaw=0.0, intensity=38.0, radius=700.0, color=(255, 214, 170), outer=34.0, inner=6.0, scatter=1.5)
            beam.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*start), unreal.Vector(*target)), False)
            beam.tags = [f"Shot{n}L"]
            beam.set_actor_hidden_in_game(True)


def build_audio():
    """The beds under the whole game. Indoors the forest and the rain come from the two windows and, faintly,
    from the roof; in the yard they are all around."""
    f = "00_Suara"
    ambient("SND_Musik", "music_game", 600, 300, 400, f, volume=0.4)            # the score, under everything
    ambient("SND_Ruang", "amb_room", 600, 300, 150, f, volume=0.5)
    ambient("SND_Hujan_Atap", "amb_rain", 600, 300, 320, f, volume=0.2)
    for tag, x, y in (("KT", -25, 480), ("RK", 880, -25)):                      # just outside the two windows
        ambient(f"SND_Hutan_Jendela{tag}", "amb_forest", x, y, 165, f, volume=0.55, falloff="Jendela")
        ambient(f"SND_Hujan_Jendela{tag}", "amb_rain", x, y, 165, f, volume=0.6, falloff="Jendela")
    ambient("SND_Hutan_Halaman", "amb_forest", 880, 2150, 160, f, volume=0.8, falloff="Halaman")
    ambient("SND_Hujan_Halaman", "amb_rain", 880, 2150, 220, f, volume=0.9, falloff="Halaman")
    ambient("SND_Jam", "loop_clock", 567.5, 556, 150, f, volume=0.6, falloff="Benda")


def main():
    global CUBE_MESH, MATS, LOCAL_MATS, SLOT_MATS, EXPOSURE_EV, POWERED, FUSE
    EXPOSURE_EV = 1.6
    POWERED, FUSE = [], None
    ACTORS.clear()
    current = ues.get_editor_world().get_path_name().split(".")[0]
    if current != LEVEL_PATH:
        if unreal.EditorAssetLibrary.does_asset_exist(LEVEL_PATH):
            les.load_level(LEVEL_PATH)
        else:
            les.new_level(LEVEL_PATH, False)

    CUBE_MESH = unreal.load_asset(CUBE)
    MATS = {name: get_material(name) for name in PALETTE}
    MATS.update({name: get_surface(name) for name in SURFACES})
    LOCAL_MATS = {name: get_surface_local(name) for name in LOCAL_SURFACES}
    SLOT_MATS = {name: unreal.load_asset(path) for name, path in SLOT_MATERIALS.items()}
    missing = [name for name, asset in SLOT_MATS.items() if asset is None]
    if missing:
        raise RuntimeError(f"run Scripts/import_outdoor.py first, missing materials: {missing}")

    old = [a for a in eas.get_all_level_actors() if str(a.get_folder_path()).startswith(ROOT_FOLDER)]
    for a in old:
        eas.destroy_actor(a)

    build_bedroom()
    build_study()
    build_corridor()
    build_yard()
    build_forest()
    build_gameplay()
    build_rain()
    build_shots()
    build_audio()

    # electric lights stay off until the fuse is fitted
    for lamp in POWERED:
        lamp.set_actor_hidden_in_game(True)
    FUSE.set_editor_property("PoweredLights", POWERED)

    world = ues.get_editor_world()
    gm = unreal.load_asset(GAME_MODE)
    world.get_world_settings().set_editor_property("default_game_mode", gm.generated_class())

    les.save_current_level()
    n = len([a for a in eas.get_all_level_actors() if str(a.get_folder_path()).startswith(ROOT_FOLDER)])
    print(f"GRAYBOX OK: level={LEVEL_PATH} removed={len(old)} spawned={n}")


if __name__ == "__main__":
    main()
