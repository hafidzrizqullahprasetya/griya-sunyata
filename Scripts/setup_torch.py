"""The player's own flashlight: carried from the first second, the main light of the whole game.
Run inside the Unreal editor (PIE stopped), after import_audio.py:

    import runpy; runpy.run_path(".../Scripts/setup_torch.py", run_name="__main__")

What it sets, all re-runnable:
  - the beam: the template's SpotLight1 on the camera becomes a 1988 two-cell torch, warm, narrow and strong
    enough to read a page by, with a visible shaft in the dust;
  - "Senter" is in the inventory from the start, with its own line in the inventory wheel;
  - IA_Torch (F, gamepad Y) switches it on and off with a click.
The house lights are dimmed in build_graybox.py (LAMP_CD, BULB_CD, MOON_CD, NIGHT_SKY), not here.
"""
import unreal

BS = unreal.BlueprintService
IS = unreal.InputService
TEMPLATE = "/Game/Variant_Horror/Blueprints/BP_HorrorCharacter"
CHARACTER = "/Game/GriyaSunyata/Blueprints/Player/BP_GriyaCharacter"
INVENTORY = "/Game/GriyaSunyata/Blueprints/Inventory/BPC_Inventory"
WHEEL = "/Game/GriyaSunyata/UI/WBP_InventoryWheel"
INPUT_DIR = "/Game/GriyaSunyata/Input"
ACTION = f"{INPUT_DIR}/IA_Torch"
CONTEXT = "/Game/Variant_Horror/Input/IMC_Horror"
CLICK = "/Game/GriyaSunyata/Audio/SFX/S_torch_click.S_torch_click"

ITEM = "Senter"
ITEM_DESC = "Senter tanganmu sendiri, cahaya yang kamu bawa ke mana pun. Tekan [F] untuk menyalakan atau mematikannya."
ITEM_ICON = "/Game/GriyaSunyata/UI/Icons/T_Icon_Torch"
# the beam (SpotLight1, attached to the first-person camera)
BEAM = {
    "IntensityUnits": "Candelas",
    "Intensity": "70.0",
    "AttenuationRadius": "1500.0",
    "OuterConeAngle": "24.0",
    "InnerConeAngle": "3.0",           # a soft edge, as from a cheap reflector
    "SourceRadius": "1.5",
    "VolumetricScatteringIntensity": "2.5",
    "CastShadows": "true",
}


def beam():
    for prop, value in BEAM.items():
        if not BS.set_component_property(TEMPLATE, "SpotLight1", prop, value):
            print(f"beam: could not set {prop}")
    print("beam:", {p: BS.get_component_property(TEMPLATE, "SpotLight1", p) for p in ("Intensity", "OuterConeAngle", "AttenuationRadius")})
    BS.compile_blueprint(TEMPLATE)


def starting_item():
    BS.set_variable_default_value(INVENTORY, "Items", f'("{ITEM}")')
    BS.compile_blueprint(INVENTORY)
    wheel = unreal.get_default_object(unreal.load_asset(WHEEL).generated_class())
    names = list(wheel.get_editor_property("Names"))
    if ITEM not in names:
        icons = [i.get_path_name() for i in wheel.get_editor_property("Icons")]
        descs = list(wheel.get_editor_property("Descs"))
        names, icons, descs = [ITEM] + names, [unreal.load_asset(ITEM_ICON).get_path_name()] + icons, [ITEM_DESC] + descs
        quote = lambda s: '"' + s.replace('"', '\\"') + '"'
        BS.set_variable_default_value(WHEEL, "Names", "(" + ",".join(quote(n) for n in names) + ")")
        BS.set_variable_default_value(WHEEL, "Icons", "(" + ",".join(quote(f"/Script/Engine.Texture2D'{p}'") for p in icons) + ")")
        BS.set_variable_default_value(WHEEL, "Descs", "(" + ",".join(quote(d) for d in descs) + ")")
        BS.compile_blueprint(WHEEL)
    print("inventory starts with:", list(unreal.get_default_object(unreal.load_asset(INVENTORY).generated_class()).get_editor_property("Items")))


def switch():
    if not IS.input_action_exists(ACTION):
        IS.create_action("IA_Torch", INPUT_DIR, "Digital")
    if not IS.key_mapping_exists(CONTEXT, ACTION):
        IS.add_key_mapping(CONTEXT, ACTION, "F")
        IS.add_key_mapping(CONTEXT, ACTION, "Gamepad_FaceButton_Top")
    if any("IA_Torch" in n.node_title for n in BS.get_nodes_in_graph(CHARACTER, "EventGraph")):
        print("switch: already wired")
        return
    result = BS.build_graph(CHARACTER, "EventGraph", [
        {"ref": "In", "type": "input_action", "params": {"action": ACTION}},
        {"ref": "Beam", "type": "variable_get", "params": {"variable": "SpotLight1"}},
        {"ref": "Toggle", "type": "function_call", "params": {"class": "SceneComponent", "function": "ToggleVisibility"}},
        {"ref": "Click", "type": "function_call", "params": {"class": "GameplayStatics", "function": "PlaySound2D"}},
    ], [
        {"from_": "In.Started", "to": "Toggle.execute"}, {"from_": "Beam.SpotLight1", "to": "Toggle.self"},
        {"from_": "Toggle.then", "to": "Click.execute"},
    ], [{"node_ref": "Click", "pin_name": "Sound", "value": CLICK}], True, False)
    print("switch:", result.errors, result.warnings)
    compiled = BS.compile_blueprint(CHARACTER)
    print("character compiles:", compiled.success, compiled.errors)


def main():
    beam()
    starting_item()
    switch()
    unreal.EditorAssetLibrary.save_directory("/Game/GriyaSunyata", only_if_is_dirty=True, recursive=True)
    unreal.EditorAssetLibrary.save_directory("/Game/Variant_Horror", only_if_is_dirty=True, recursive=True)


if __name__ == "__main__":
    main()
