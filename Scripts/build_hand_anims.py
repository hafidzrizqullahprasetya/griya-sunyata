"""Author the first-person right-hand animations. Run inside the Unreal editor (not during PIE):

    import runpy; runpy.run_path(".../Scripts/build_hand_anims.py")

The arm mesh hangs from the camera with the eye at EYE (mesh space), so every key below is written
in camera space: (forward, right, up) in cm from the eye. Each animation is a list of key poses
solved with two-bone IK; the frames between keys are eased.
"""
import unreal

ASS = unreal.AnimSequenceService
SKELETON = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"
FOLDER = "/Game/GriyaSunyata/Animations"
FPS = 30.0

# Mesh space: +Y forward, -X right, +Z up. The template puts the camera at (0, 6.6, 165.4) on the head;
# the arm mesh sits 8 cm further forward than that so a full reach still ends inside the view.
# BP_GriyaCharacter.Arms must use RelativeLocation (-EYE.y, 0, -EYE.z) and yaw -90.
EYE = unreal.Vector(0.0, -1.4, 165.4)
ARM = ("upperarm_r", "lowerarm_r", "hand_r")


def cam(forward, right, up):
    """Camera-space point (cm) to mesh space."""
    return unreal.Vector(EYE.x - right, EYE.y + forward, EYE.z + up)


def direction(forward, right, up):
    """Camera-space direction to mesh space."""
    v = unreal.Vector(-right, forward, up)
    v.normalize()
    return v


def hand_axes(fingers, palm):
    """Aim (+X) and up (+Z) vectors of hand_r for solve_limb_ik.

    On this skeleton hand_r's -X runs along the fingers, +Y leaves the palm and +Z points to the thumb side.
    """
    f = direction(*fingers)
    aim = unreal.Vector(-f.x, -f.y, -f.z)
    side = aim.cross(direction(*palm))  # Z = X cross Y
    side.normalize()
    return aim, side


# Elbow hangs low and outside, like an arm reaching from the hip.
ELBOW = cam(-4.0, 34.0, -48.0)

# name: (seconds, [(frame, wrist, fingers direction, palm direction, hand pose, pose strength), ...])
REST = ((16.0, 24.0, -40.0), (1.0, -0.1, -0.5), (0.0, -0.4, -1.0), "relax", 1.0)
ANIMS = {
    # Reach, close the fingers on the object, lift it into view, pocket it.
    "A_FP_Grab": (1.2, [
        (0, *REST),
        (9, (43.0, 7.0, -8.0), (1.0, -0.22, 0.12), (0.1, -0.5, -1.0), "open", 0.7),
        (13, (44.0, 7.0, -8.5), (1.0, -0.22, 0.12), (0.1, -0.5, -1.0), "fist", 0.62),
        (22, (38.0, 9.0, -12.0), (0.8, -0.6, 0.35), (-0.5, -0.5, 0.7), "fist", 0.62),
        (27, (38.0, 9.0, -12.0), (0.8, -0.6, 0.35), (-0.5, -0.5, 0.7), "fist", 0.62),
        (36, *REST),
    ]),
    # Flat push with the palm: doors, lids, drawers.
    "A_FP_Use": (0.8, [
        (0, *REST),
        (8, (40.0, 9.0, -10.0), (0.75, -0.3, 0.6), (1.0, -0.1, -0.5), "open", 0.5),
        (12, (45.0, 8.0, -9.0), (0.75, -0.3, 0.6), (1.0, -0.1, -0.5), "open", 0.5),
        (24, *REST),
    ]),
    # One finger: lock wheels, the radio dial.
    "A_FP_Press": (0.7, [
        (0, *REST),
        (7, (39.0, 7.0, -8.0), (1.0, -0.2, 0.15), (0.0, -0.3, -1.0), "point", 1.0),
        (10, (43.0, 6.5, -7.5), (1.0, -0.2, 0.15), (0.0, -0.3, -1.0), "point", 1.0),
        (21, *REST),
    ]),
    # Key held along the fingers (see HeldItem on BP_GriyaCharacter), aimed at the crosshair,
    # pushed in, turned a quarter, pulled back.
    "A_FP_Unlock": (1.3, [
        (0, *REST),
        (9, (38.0, 8.0, -9.0), (1.0, -0.27, 0.3), (0.2, -1.0, -0.2), "fist", 0.85),
        (13, (43.0, 6.7, -7.5), (1.0, -0.27, 0.3), (0.2, -1.0, -0.2), "fist", 0.85),
        (20, (43.0, 6.7, -7.5), (1.0, -0.27, 0.3), (0.3, -0.25, -1.0), "fist", 0.85),
        (25, (43.0, 6.7, -7.5), (1.0, -0.27, 0.3), (0.3, -0.25, -1.0), "fist", 0.85),
        (39, *REST),
    ]),
}


def build(name):
    seconds, keys = ANIMS[name]
    path = f"{FOLDER}/{name}"
    exists = unreal.EditorAssetLibrary.does_asset_exist(path)
    # Same length: rewrite the keys in place (every frame is overwritten below), which also works during PIE.
    if exists and abs(ASS.get_animation_length(path) - seconds) > 1e-3:
        unreal.EditorAssetLibrary.delete_asset(path)
        exists = False
    if not exists and not ASS.create_anim_sequence(SKELETON, name, FOLDER, seconds, FPS, []):
        raise RuntimeError(f"could not create {name}")
    for frame, wrist, fingers, palm, pose, strength in keys:
        aim, side = hand_axes(fingers, palm)
        result = ASS.solve_limb_ik(path, frame, *ARM, cam(*wrist), ELBOW, aim, side)
        if not result.success:
            raise RuntimeError(f"{name} frame {frame}: IK failed: {result.error_message}")
        result = ASS.apply_hand_pose(path, frame, "hand_r", pose, strength)
        if not result.success:
            raise RuntimeError(f"{name} frame {frame}: hand pose failed: {result.error_message}")
    for (start, *_), (end, *_) in zip(keys, keys[1:]):
        ASS.interpolate_bone_frames(path, [], start, end, "smooth")
    unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)
    return path


def main(names=None):
    import warnings

    with warnings.catch_warnings():
        # The service warns "track already exists" on every key after the first; that is expected here.
        warnings.simplefilter("ignore", RuntimeWarning)
        for name in names or ANIMS:
            print("built", build(name))


if __name__ == "__main__":
    main()
