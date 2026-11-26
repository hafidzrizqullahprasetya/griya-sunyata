"""Build the scene behind the main menu. Run inside the Unreal editor (PIE stopped):

    import runpy; runpy.run_path(".../Scripts/build_menu_level.py", run_name="__main__")

The menu is not a painted backdrop: it is the same house, forest, moon and lightning as the game, built by the
functions of build_graybox.py into Lvl_MainMenu, seen from the trees west of the bedroom window. The lamp inside
is lit, and the woman in white stands at the window. Afterwards the editor returns to the game level.
"""
import os
import runpy

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
MENU_LEVEL = "/Game/GriyaSunyata/Maps/Lvl_MainMenu"
MENU_MODE = "/Game/GriyaSunyata/Blueprints/Core/BP_MenuGameMode"
# where the menu camera stands (the default pawn spawns here and cannot move: the menu takes all input)
VIEW_LOCATION = (-640.0, 610.0, 150.0)
VIEW_YAW, VIEW_PITCH = -14.0, 5.0
NOT_IN_MENU = ("PlayerStart_KamarTidur", "SAVE_RuangKerja", "SAVE_Lorong", "FX_Bayangan", "FX_Insanity",
               "KT_Light_Bulan")       # from outside, the fake moonbeam would show as a white disc on the wall

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def fixed_camera(root, folder):
    """The menu view comes from this camera, not from the pawn.

    In the packaged game the pawn turned with the mouse before the menu took the input, so every launch
    showed a different part of the forest.
    """
    for actor in eas.get_all_level_actors():
        if actor.get_actor_label() == "MN_KameraTetap":
            eas.destroy_actor(actor)
    camera = eas.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(*VIEW_LOCATION),
                                        unreal.Rotator(roll=0.0, pitch=VIEW_PITCH, yaw=VIEW_YAW))
    camera.set_actor_label("MN_KameraTetap")
    camera.set_folder_path(f"{root}/{folder}")
    camera.set_editor_property("auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0)
    camera.camera_component.set_editor_property("constrain_aspect_ratio", False)
    camera.camera_component.set_editor_property("field_of_view", 90.0)
    return camera


def main():
    game = runpy.run_path(os.path.join(HERE, "build_graybox.py"), run_name="griya_level")
    g = game["main"].__globals__              # the builder's own globals, which its functions read
    les.load_level(MENU_LEVEL)

    g["CUBE_MESH"] = unreal.load_asset(g["CUBE"])
    g["MATS"] = {name: g["get_material"](name) for name in g["PALETTE"]}
    g["MATS"].update({name: g["get_surface"](name) for name in g["SURFACES"]})
    g["LOCAL_MATS"] = {name: g["get_surface_local"](name) for name in g["LOCAL_SURFACES"]}
    g["SLOT_MATS"] = {name: unreal.load_asset(path) for name, path in g["SLOT_MATERIALS"].items()}
    g["EXPOSURE_EV"] = 1.6
    g["POWERED"], g["FUSE"] = [], None
    g["ACTORS"].clear()

    root = g["ROOT_FOLDER"]
    for actor in [a for a in eas.get_all_level_actors() if str(a.get_folder_path()).startswith(root)]:
        eas.destroy_actor(actor)

    for step in ("build_bedroom", "build_study", "build_corridor", "build_yard", "build_forest", "build_gameplay", "build_rain", "build_shots"):
        g[step]()
    for lamp in g["POWERED"]:
        lamp.set_actor_hidden_in_game(True)
    for actor in eas.get_all_level_actors():                  # no player, no save point and no wandering ghost here
        if actor.get_actor_label() in NOT_IN_MENU:
            eas.destroy_actor(actor)

    folder = "00_Menu"
    figure = g["custom"]("MN_Sosok", "kuntilanak", 62, 478, 0, folder, yaw=90.0, collision=None)     # at the bedroom window, facing out
    figure.static_mesh_component.set_cast_shadow(False)
    for i, x in enumerate((-560, -430, -280, -120)):            # rain between the camera and the house
        g["rain_sheet"](f"MN_Hujan_{i}", x, 150, x, 1100, folder)
    # the camera stands far from the house, so the menu gets its own beds: the drone, the forest and the rain
    g["ambient"]("MN_Musik", "music_game", 0, 0, 200, folder, volume=0.35)
    g["ambient"]("MN_Dengung", "amb_menu", 0, 0, 200, folder, volume=0.4)
    g["ambient"]("MN_Hutan", "amb_forest", 0, 0, 200, folder, volume=0.4)
    g["ambient"]("MN_Hujan", "amb_rain", 0, 0, 200, folder, volume=0.35)
    start = eas.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(*VIEW_LOCATION), unreal.Rotator(roll=0.0, pitch=VIEW_PITCH, yaw=VIEW_YAW))
    start.set_actor_label("MN_Kamera")
    start.set_folder_path(f"{root}/{folder}")
    fixed_camera(root, folder)

    world = ues.get_editor_world()
    world.get_world_settings().set_editor_property("default_game_mode", unreal.load_asset(MENU_MODE).generated_class())
    les.save_current_level()
    count = len([a for a in eas.get_all_level_actors() if str(a.get_folder_path()).startswith(root)])
    del world
    les.load_level(g["LEVEL_PATH"])
    print(f"MENU LEVEL OK: {count} actors, back in {ues.get_editor_world().get_name()}")


if __name__ == "__main__":
    main()
