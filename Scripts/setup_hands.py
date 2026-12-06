"""Put the posed "FPS Arms" hands (Scripts/blender/pose_fps_arms.py) on the player. Run inside the Unreal editor
with PIE stopped, after the two .glb files are exported:

    import runpy; runpy.run_path(".../Scripts/setup_hands.py", run_name="__main__")

  - imports hand_torch and hand_right, Nanite off (this PC renders SM5, where Nanite meshes fall back to a
    rough proxy), skin tinted toward sawo matang, the torch lens given a material that can be switched off;
  - TorchHand: the left hand with the torch, fixed in front of the camera, lower left. The beam (SpotLight1 of
    the template character) moves to its lens;
  - HandR: the right hand on the mannequin arm's hand_r bone, shown and hidden together with the arm by
    BPC_Hands, while M_Griya_Arm (HandsOff = 1) cuts the mannequin's own hand away past the cuff;
  - F (IA_Torch) now also darkens the lens.
Re-runnable: components and nodes are only added when missing.
"""
import math
import os
import runpy

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
BS = unreal.BlueprintService
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
CHARACTER = "/Game/GriyaSunyata/Blueprints/Player/BP_GriyaCharacter"
TEMPLATE = "/Game/Variant_Horror/Blueprints/BP_HorrorCharacter"
HANDS = "/Game/GriyaSunyata/Blueprints/Player/BPC_Hands"
MODEL_DIR = "/Game/GriyaSunyata/Models/custom"
LENS_MAT = "/Game/GriyaSunyata/Materials/M_Griya_TorchLens"
SKIN_TINT = (0.80, 0.60, 0.47)            # the scan's pale skin, warmed toward sawo matang
SLEEVE_TINT = (0.62, 0.58, 0.48)          # the green knit toward the dusty khaki of the rest of the shirt
# where the lens sits in front of the eye (camera space: x forward, y right, z up)
TORCH_AT = (46.0, -12.0, -9.5)
# First-person meshes are drawn pulled toward the eye by the camera's FirstPersonScale, so the lens the player
# sees is at TORCH_AT * FP_SCALE. The lights go there, or the beam would start somewhere the torch is not.
FP_SCALE = 0.6
LENS_SEEN = (TORCH_AT[0] * FP_SCALE + 1.2, TORCH_AT[1] * FP_SCALE, TORCH_AT[2] * FP_SCALE)
AIM_AT = 500.0                            # the beam meets the crosshair this far out (cm)
TORCH_AIM = (0.0, math.degrees(math.atan2(-LENS_SEEN[2], AIM_AT - LENS_SEEN[0])),       # (roll, pitch, yaw), up and right
             math.degrees(math.atan2(-LENS_SEEN[1], AIM_AT - LENS_SEEN[0])))
# light leaking round the reflector onto the fingers that hold the torch
SPILL_AT = (LENS_SEEN[0] - 2.5, LENS_SEEN[1] + 0.5, LENS_SEEN[2] + 1.5)
# A soft light on the player's own hands and sleeves only (lighting channel 1). Without it the wrist and the
# sleeve of the torch hand stayed black, and the hand looked cut off. It stands for the light the room throws back.
FILL_AT = (10.3, -9.7, 1.8)               # camera space, above the forearm on the viewer's side
FILL = {"Intensity": "4.0", "AttenuationRadius": "48.0", "LightFalloffExponent": "2.5"}
OWN_LIGHT = "(bChannel0=False,bChannel1=True,bChannel2=False)"
LIT_BY_BOTH = "(bChannel0=True,bChannel1=True,bChannel2=False)"


def mesh(name):
    return unreal.load_asset(f"{MODEL_DIR}/{name}/StaticMeshes/{name}")


def import_hands():
    lib = runpy.run_path(os.path.join(HERE, "import_outdoor.py"), run_name="lib")
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(
        [lib["_task"](f"{lib['ROOT']}/Models/custom/{n}.glb", MODEL_DIR) for n in ("hand_torch", "hand_right")])
    for name in ("hand_torch", "hand_right"):
        sm = mesh(name)
        nanite = sm.get_editor_property("nanite_settings")
        nanite.enabled = False
        # through the subsystem, which rebuilds the mesh: setting the property alone left the coarse Nanite
        # fallback (2,300 triangles instead of 17,000) on a reimported hand
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_nanite_settings(sm, nanite, True)
        for slot in sm.static_materials:
            mi = slot.material_interface
            label = str(slot.material_slot_name)
            if label == "Material_017":
                MEL.set_material_instance_vector_parameter_value(mi, "BaseColorFactor", unreal.LinearColor(*SKIN_TINT, 1.0))
            elif label in ("Material_021", "Material_022"):
                MEL.set_material_instance_vector_parameter_value(mi, "BaseColorFactor", unreal.LinearColor(*SLEEVE_TINT, 1.0))
            else:
                continue
            EAL.save_loaded_asset(mi, only_if_is_dirty=False)
        EAL.save_loaded_asset(sm, only_if_is_dirty=False)
        print(name, "triangles", sm.get_num_triangles(0))
    # Share one set of 5 textures between hand_torch and hand_right (the glTF imports duplicate them 2-3x)
    tex_dir = f"{MODEL_DIR}/hand_torch/Textures"
    shared = {k: unreal.load_asset(f"{tex_dir}/{k}") for k in ("Image_0", "Image_1", "Image_2", "Image_3", "Image_4")}
    if all(shared.values()):
        for mat_path, params in (
            (f"{MODEL_DIR}/hand_torch/Materials/Material_022",
             {"NormalTexture": shared["Image_1"], "OcclusionTexture": shared["Image_0"], "MetallicRoughnessTexture": shared["Image_0"]}),
            (f"{MODEL_DIR}/hand_right/Materials/Material_017",
             {"BaseColorTexture": shared["Image_2"], "OcclusionTexture": shared["Image_3"], "MetallicRoughnessTexture": shared["Image_3"], "NormalTexture": shared["Image_4"]}),
            (f"{MODEL_DIR}/hand_right/Materials/Material_022",
             {"NormalTexture": shared["Image_1"], "OcclusionTexture": shared["Image_0"], "MetallicRoughnessTexture": shared["Image_0"]}),
        ):
            mi = unreal.load_asset(mat_path)
            if mi:
                for pname, tex in params.items():
                    MEL.set_material_instance_texture_parameter_value(mi, pname, tex)
                MEL.update_material_instance(mi)
                EAL.save_loaded_asset(mi, only_if_is_dirty=False)
        for dup in (f"{tex_dir}/Image_01", f"{tex_dir}/Image_11",
                    *(f"{MODEL_DIR}/hand_right/Textures/{k}" for k in ("Image_01", "Image_11", "Image_2", "Image_3", "Image_4"))):
            if EAL.does_asset_exist(dup):
                EAL.delete_asset(dup)
        for k, cap in (("Image_0", 1024), ("Image_1", 1024), ("Image_2", 2048), ("Image_3", 1024), ("Image_4", 1024)):
            shared[k].set_editor_property("max_texture_size", cap)
            EAL.save_loaded_asset(shared[k], only_if_is_dirty=False)


def lens_material():
    """The glass of the torch: warm light while the torch is on, dark glass when it is off (parameter Glow)."""
    if EAL.does_asset_exist(LENS_MAT):
        mat = unreal.load_asset(LENS_MAT)
    else:
        folder, name = LENS_MAT.rsplit("/", 1)
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
        glow = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -500, 100)
        glow.set_editor_property("parameter_name", "Glow")
        glow.set_editor_property("default_value", 1.0)
        colour = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -500, -100)
        colour.set_editor_property("constant", unreal.LinearColor(9.0, 7.0, 4.2, 1.0))
        lit = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -250, 0)
        MEL.connect_material_expressions(colour, "", lit, "A")
        MEL.connect_material_expressions(glow, "", lit, "B")
        glass = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -250, -200)
        glass.set_editor_property("constant", unreal.LinearColor(0.05, 0.045, 0.04, 1.0))
        MEL.connect_material_property(glass, "", unreal.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(lit, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        rough = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -250, 200)
        rough.set_editor_property("r", 0.08)
        MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(mat)
        EAL.save_loaded_asset(mat, only_if_is_dirty=False)
    sm = mesh("hand_torch")
    for i, slot in enumerate(sm.static_materials):
        if str(slot.material_slot_name) == "TorchLens":
            sm.set_material(i, mat)
    EAL.save_loaded_asset(sm, only_if_is_dirty=False)


def _vec(v):
    return f"(X={v[0]},Y={v[1]},Z={v[2]})"


def _rot(r):
    return f"(Pitch={r[1]},Yaw={r[2]},Roll={r[0]})"


def components():
    names = [c.component_name for c in BS.list_components(CHARACTER)]
    if "TorchHand" not in names:
        BS.add_component(CHARACTER, "StaticMeshComponent", "TorchHand", "FirstPersonCamera")
    if "HandR" not in names:
        BS.add_component(CHARACTER, "StaticMeshComponent", "HandR", "Arms")
    torch_path = mesh("hand_torch").get_path_name()
    right_path = mesh("hand_right").get_path_name()
    for comp, values in (
        ("TorchHand", {"StaticMesh": torch_path, "RelativeLocation": _vec(TORCH_AT), "RelativeRotation": _rot(TORCH_AIM),
                       "CastShadow": "false", "CollisionEnabled": "NoCollision", "FirstPersonPrimitiveType": "FirstPerson"}),
        ("HandR", {"StaticMesh": right_path, "CastShadow": "false", "CollisionEnabled": "NoCollision", "bVisible": "false",
                   "FirstPersonPrimitiveType": "FirstPerson"}),
    ):
        for prop, value in values.items():
            if not BS.set_component_property(CHARACTER, comp, prop, value):
                print(f"  {comp}.{prop}: not set")
    if "Spill" not in names:
        BS.add_component(CHARACTER, "PointLightComponent", "Spill", "FirstPersonCamera")
    for prop, value in (("RelativeLocation", _vec(SPILL_AT)), ("IntensityUnits", "Candelas"), ("Intensity", "0.35"), ("AttenuationRadius", "40.0"),
                        ("LightColor", "(B=150,G=205,R=255,A=255)"), ("CastShadows", "false"), ("SourceRadius", "1.0")):
        if not BS.set_component_property(CHARACTER, "Spill", prop, value):
            print(f"  Spill.{prop}: not set")
    if "ArmFill" not in names:
        BS.add_component(CHARACTER, "PointLightComponent", "ArmFill", "Spill")     # rides with Spill on the camera
    fill_at = tuple(a - b for a, b in zip(FILL_AT, SPILL_AT))
    for prop, value in [("RelativeLocation", _vec(fill_at)), ("bUseInverseSquaredFalloff", "false"), ("CastShadows", "false"),
                        ("LightColor", "(B=158,G=209,R=255,A=255)"), ("LightingChannels", OWN_LIGHT)] + list(FILL.items()):
        if not BS.set_component_property(CHARACTER, "ArmFill", prop, value):
            print(f"  ArmFill.{prop}: not set")
    for comp in ("TorchHand", "HandR", "Arms"):
        if not BS.set_component_property(CHARACTER, comp, "LightingChannels", LIT_BY_BOTH):
            print(f"  {comp}.LightingChannels: not set")
    # the beam starts at the glass the player sees and points where the torch points
    for prop, value in (("RelativeLocation", _vec(LENS_SEEN)), ("RelativeRotation", _rot(TORCH_AIM))):
        if not BS.set_component_property(TEMPLATE, "SpotLight1", prop, value):
            print(f"  SpotLight1.{prop}: not set")
    print("components:", BS.compile_blueprint(TEMPLATE).success, BS.compile_blueprint(CHARACTER).success)


def wiring():
    """Spill rides on the camera (an inherited parent cannot be set from here, so BeginPlay attaches it), and F
    switches the spill and the glass together with the beam."""
    nodes = BS.get_nodes_in_graph(CHARACTER, "EventGraph")
    links = BS.get_connections(CHARACTER, "EventGraph")
    fc = lambda ref, cls, fn: {"ref": ref, "type": "function_call", "params": {"class": cls, "function": fn}}
    vg = lambda ref, v: {"ref": ref, "type": "variable_get", "params": {"variable": v}}
    if not any(c.target_node_title.split("\n")[0] == "Attach Component To Component" and c.target_pin_name == "self" and c.source_pin_name == "Spill" for c in links):
        torch_attach = [c.target_node_id for c in links if c.source_pin_name == "TorchHand" and c.target_pin_name == "self"
                        and c.target_node_title.split("\n")[0] == "Attach Component To Component"][0]
        after = [c.target_node_id for c in links if c.source_node_id == torch_attach and c.source_pin_name == "then"][0]
        BS.disconnect_pin(CHARACTER, "EventGraph", torch_attach, "then")
        r = BS.build_graph(CHARACTER, "EventGraph", [vg("S", "Spill"), vg("Cam", "FirstPersonCamera"), fc("A", "SceneComponent", "K2_AttachToComponent")],
                           [{"from_": f"{torch_attach}.then", "to": "A.execute"}, {"from_": "S.Spill", "to": "A.self"}, {"from_": "Cam.FirstPersonCamera", "to": "A.Parent"},
                            {"from_": "A.then", "to": f"{after}.execute"}],
                           [{"node_ref": "A", "pin_name": rule, "value": "KeepRelative"} for rule in ("LocationRule", "RotationRule", "ScaleRule")], True, False)
        print("spill attach:", r.errors, r.warnings)
    if not any(n.node_title.split("\n")[0] == "Set Scalar Parameter Value on Materials" for n in nodes):
        toggle = [n.node_id for n in nodes if n.node_title.split("\n")[0] == "Toggle Visibility"][0]
        after = [c.target_node_id for c in links if c.source_node_id == toggle and c.source_pin_name == "then"][0]
        BS.disconnect_pin(CHARACTER, "EventGraph", toggle, "then")
        r = BS.build_graph(CHARACTER, "EventGraph",
                           [vg("S", "Spill"), fc("T", "SceneComponent", "ToggleVisibility"), vg("B", "SpotLight1"), fc("On", "SceneComponent", "IsVisible"),
                            fc("Sel", "KismetMathLibrary", "SelectFloat"), vg("H", "TorchHand"), fc("G", "PrimitiveComponent", "SetScalarParameterValueOnMaterials")],
                           [{"from_": f"{toggle}.then", "to": "T.execute"}, {"from_": "S.Spill", "to": "T.self"}, {"from_": "T.then", "to": "G.execute"},
                            {"from_": "B.SpotLight1", "to": "On.self"}, {"from_": "On.ReturnValue", "to": "Sel.bPickA"}, {"from_": "Sel.ReturnValue", "to": "G.ParameterValue"},
                            {"from_": "H.TorchHand", "to": "G.self"}, {"from_": "G.then", "to": f"{after}.execute"}],
                           [{"node_ref": "Sel", "pin_name": "A", "value": "1.0"}, {"node_ref": "Sel", "pin_name": "B", "value": "0.0"},
                            {"node_ref": "G", "pin_name": "ParameterName", "value": "Glow"}], True, False)
        print("switch:", r.errors, r.warnings)
    # ArmFill hangs under Spill, so the torch switch has to carry down to it
    for c in BS.get_connections(CHARACTER, "EventGraph"):
        if c.source_pin_name == "Spill" and c.target_pin_name == "self" and c.target_node_title.split("\n")[0] == "Toggle Visibility":
            BS.set_node_pin_value(CHARACTER, "EventGraph", c.target_node_id, "bPropagateToChildren", "true")
    result = BS.compile_blueprint(CHARACTER)
    print("character compiles:", result.success, result.errors)


def right_hand():
    """BPC_Hands shows the mannequin arm for each action and hides it after; HandR follows it."""
    fc = lambda ref, cls, fn: {"ref": ref, "type": "function_call", "params": {"class": cls, "function": fn}}
    vg = lambda ref, v: {"ref": ref, "type": "variable_get", "params": {"variable": v}}
    if not any(v.variable_name == "Hand" for v in BS.list_variables(HANDS)):
        BS.add_member_variable(HANDS, "Hand", "StaticMeshComponent", "", False, "", True)
        BS.compile_blueprint(HANDS)
    links = BS.get_connections(HANDS, "EventGraph")
    if not any(c.source_pin_name == "Hand" for c in links):
        for node in BS.get_nodes_in_graph(HANDS, "EventGraph"):
            if node.node_title.split("\n")[0] != "Set Visibility":
                continue
            if not any(c.target_node_id == node.node_id and c.target_pin_name == "self" and c.source_pin_name == "Arms" for c in links):
                continue
            shown = [p.default_value for p in BS.get_node_pins(HANDS, "EventGraph", node.node_id) if p.pin_name == "bNewVisibility"][0]
            after = [c.target_node_id for c in links if c.source_node_id == node.node_id and c.source_pin_name == "then"]
            BS.disconnect_pin(HANDS, "EventGraph", node.node_id, "then")
            r = BS.build_graph(HANDS, "EventGraph", [vg("H", "Hand"), fc("V", "SceneComponent", "SetVisibility")],
                               [{"from_": f"{node.node_id}.then", "to": "V.execute"}, {"from_": "H.Hand", "to": "V.self"}]
                               + ([{"from_": "V.then", "to": f"{after[0]}.execute"}] if after else []),
                               [{"node_ref": "V", "pin_name": "bNewVisibility", "value": shown}], True, False)
            print("hand follows arm (shown =", shown, "):", r.errors, r.warnings)
    print("hands compile:", BS.compile_blueprint(HANDS).success)
    # the character hands HandR to the component, next to where it hands over Arms
    links = BS.get_connections(CHARACTER, "EventGraph")
    if not any(c.target_pin_name == "Hand" for c in links):
        set_arms = [n.node_id for n in BS.get_nodes_in_graph(CHARACTER, "EventGraph") if n.node_title.split("\n")[0] == "Set Arms"][0]
        after = [c.target_node_id for c in links if c.source_node_id == set_arms and c.source_pin_name == "then"][0]
        BS.disconnect_pin(CHARACTER, "EventGraph", set_arms, "then")
        hands_class = HANDS + ".BPC_Hands_C"
        r = BS.build_graph(CHARACTER, "EventGraph",
                           [vg("C", "Hands"), vg("R", "HandR"), {"ref": "S", "type": "member_set", "params": {"member": "Hand", "class": hands_class}}],
                           [{"from_": f"{set_arms}.then", "to": "S.execute"}, {"from_": "C.Hands", "to": "S.self"}, {"from_": "R.HandR", "to": "S.Hand"},
                            {"from_": "S.then", "to": f"{after}.execute"}], [], True, False)
        print("character gives HandR:", r.errors, r.warnings)
    print("character compiles:", BS.compile_blueprint(CHARACTER).success)


BOB = "/Game/GriyaSunyata/Blueprints/Player/BPC_TorchBob"
# the torch hand rides a spring arm, so it trails a turn or a step a little and catches up
ARM = {"TargetArmLength": "0.0", "bDoCollisionTest": "false", "bUsePawnControlRotation": "false",
       "bEnableCameraRotationLag": "true", "CameraRotationLagSpeed": "11.0",
       "bEnableCameraLag": "true", "CameraLagSpeed": "16.0", "CameraLagMaxDistance": "4.0"}
# the bob: (cycles per second, cm) side to side and up and down while walking, and the slow rise of breathing
STEP_HZ, STEP_SIDE, STEP_UP, BREATH_HZ, BREATH_UP = 0.85, 1.1, 0.9, 0.24, 0.3


def sway():
    names = [c.component_name for c in BS.list_components(CHARACTER)]
    if "TorchArm" not in names:
        BS.add_component(CHARACTER, "SpringArmComponent", "TorchArm", "FirstPersonCamera")
    for prop, value in ARM.items():
        if not BS.set_component_property(CHARACTER, "TorchArm", prop, value):
            print(f"  TorchArm.{prop}: not set")
    BS.compile_blueprint(CHARACTER)
    fc = lambda ref, cls, fn: {"ref": ref, "type": "function_call", "params": {"class": cls, "function": fn}}
    vg = lambda ref, v: {"ref": ref, "type": "variable_get", "params": {"variable": v}}
    links = BS.get_connections(CHARACTER, "EventGraph")
    if not any(c.source_pin_name == "TorchArm" for c in links):
        # TorchHand and Spill now hang from the arm's end instead of the camera, and the beam goes with them
        attach = {c.source_pin_name: c.target_node_id for c in links
                  if c.target_pin_name == "self" and c.target_node_title.split("\n")[0] == "Attach Component To Component" and c.source_pin_name in ("TorchHand", "Spill")}
        first = attach["TorchHand"]
        before = [c.source_node_id for c in links if c.target_node_id == first and c.target_pin_name == "execute"][0]
        BS.disconnect_pin(CHARACTER, "EventGraph", before, "then")
        for node in attach.values():
            BS.disconnect_pin(CHARACTER, "EventGraph", node, "Parent")
            BS.set_node_pin_value(CHARACTER, "EventGraph", node, "SocketName", "SpringEndpoint")
        r = BS.build_graph(CHARACTER, "EventGraph",
                           [vg("Arm", "TorchArm"), vg("Cam", "FirstPersonCamera"), fc("A1", "SceneComponent", "K2_AttachToComponent"),
                            vg("Beam", "SpotLight1"), fc("A2", "SceneComponent", "K2_AttachToComponent")],
                           [{"from_": f"{before}.then", "to": "A1.execute"}, {"from_": "Arm.TorchArm", "to": "A1.self"}, {"from_": "Cam.FirstPersonCamera", "to": "A1.Parent"},
                            {"from_": "A1.then", "to": "A2.execute"}, {"from_": "Beam.SpotLight1", "to": "A2.self"}, {"from_": "Arm.TorchArm", "to": "A2.Parent"},
                            {"from_": "A2.then", "to": f"{first}.execute"}]
                           + [{"from_": "Arm.TorchArm", "to": f"{node}.Parent"} for node in attach.values()],
                           [{"node_ref": n, "pin_name": rule, "value": "KeepRelative"} for n in ("A1", "A2") for rule in ("LocationRule", "RotationRule", "ScaleRule")]
                           + [{"node_ref": "A2", "pin_name": "SocketName", "value": "SpringEndpoint"}], True, False)
        print("torch on the spring arm:", r.errors, r.warnings)
    # the bob, a component of its own so the template's Tick is left alone
    if not EAL.does_asset_exist(BOB):
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("parent_class", unreal.ActorComponent)
        unreal.AssetToolsHelpers.get_asset_tools().create_asset("BPC_TorchBob", BOB.rsplit("/", 1)[0], unreal.Blueprint, factory)
        BS.add_member_variable(BOB, "Clock", "float", "0.0", False, "", False)
        BS.compile_blueprint(BOB)
        M = lambda ref, fn: fc(ref, "KismetMathLibrary", fn)
        tau = 6.2831853
        r = BS.build_graph(BOB, "EventGraph", [
            {"ref": "Tick", "type": "event", "params": {"event": "ReceiveTick"}},
            vg("C", "Clock"), M("Add", "Add_DoubleDouble"), {"ref": "Set", "type": "variable_set", "params": {"variable": "Clock"}},
            fc("Own", "ActorComponent", "GetOwner"), fc("Vel", "Actor", "GetVelocity"), M("Spd", "VSizeXY"), M("Walk", "MapRangeClamped"),
            fc("FindArm", "Actor", "GetComponentByClass"), {"ref": "Cast", "type": "cast", "params": {"target_class": "/Script/Engine.SpringArmComponent"}},
            M("Ps", "Multiply_DoubleDouble"), M("Side", "Sin"), M("SideA", "Multiply_DoubleDouble"), M("SideW", "Multiply_DoubleDouble"),
            M("Pu", "Multiply_DoubleDouble"), M("Up", "Sin"), M("UpA", "Multiply_DoubleDouble"), M("UpW", "Multiply_DoubleDouble"),
            M("Pb", "Multiply_DoubleDouble"), M("Br", "Sin"), M("BrA", "Multiply_DoubleDouble"), M("Z", "Add_DoubleDouble"),
            M("Vec", "MakeVector"), fc("Move", "SceneComponent", "K2_SetRelativeLocation")],
            [{"from_": "Tick.then", "to": "Set.execute"}, {"from_": "C.Clock", "to": "Add.A"}, {"from_": "Tick.DeltaSeconds", "to": "Add.B"},
             {"from_": "Add.ReturnValue", "to": "Set.Clock"}, {"from_": "Set.then", "to": "Cast.execute"},
             {"from_": "Own.ReturnValue", "to": "Vel.self"}, {"from_": "Vel.ReturnValue", "to": "Spd.A"}, {"from_": "Spd.ReturnValue", "to": "Walk.Value"},
             {"from_": "Own.ReturnValue", "to": "FindArm.self"}, {"from_": "FindArm.ReturnValue", "to": "Cast.Object"},
             {"from_": "Add.ReturnValue", "to": "Ps.A"}, {"from_": "Ps.ReturnValue", "to": "Side.A"}, {"from_": "Side.ReturnValue", "to": "SideA.A"},
             {"from_": "SideA.ReturnValue", "to": "SideW.A"}, {"from_": "Walk.ReturnValue", "to": "SideW.B"},
             {"from_": "Add.ReturnValue", "to": "Pu.A"}, {"from_": "Pu.ReturnValue", "to": "Up.A"}, {"from_": "Up.ReturnValue", "to": "UpA.A"},
             {"from_": "UpA.ReturnValue", "to": "UpW.A"}, {"from_": "Walk.ReturnValue", "to": "UpW.B"},
             {"from_": "Add.ReturnValue", "to": "Pb.A"}, {"from_": "Pb.ReturnValue", "to": "Br.A"}, {"from_": "Br.ReturnValue", "to": "BrA.A"},
             {"from_": "UpW.ReturnValue", "to": "Z.A"}, {"from_": "BrA.ReturnValue", "to": "Z.B"},
             {"from_": "SideW.ReturnValue", "to": "Vec.Y"}, {"from_": "Z.ReturnValue", "to": "Vec.Z"},
             {"from_": "Cast.then", "to": "Move.execute"}, {"from_": "Cast.AsSpring Arm Component", "to": "Move.self"}, {"from_": "Vec.ReturnValue", "to": "Move.NewLocation"}],
            [{"node_ref": "Walk", "pin_name": "InRangeA", "value": "30.0"}, {"node_ref": "Walk", "pin_name": "InRangeB", "value": "350.0"},
             {"node_ref": "Walk", "pin_name": "OutRangeA", "value": "0.0"}, {"node_ref": "Walk", "pin_name": "OutRangeB", "value": "1.0"},
             {"node_ref": "FindArm", "pin_name": "ComponentClass", "value": "/Script/Engine.SpringArmComponent"},
             {"node_ref": "Ps", "pin_name": "B", "value": str(tau * STEP_HZ)}, {"node_ref": "SideA", "pin_name": "B", "value": str(STEP_SIDE)},
             {"node_ref": "Pu", "pin_name": "B", "value": str(tau * STEP_HZ * 2.0)}, {"node_ref": "UpA", "pin_name": "B", "value": str(STEP_UP)},
             {"node_ref": "Pb", "pin_name": "B", "value": str(tau * BREATH_HZ)}, {"node_ref": "BrA", "pin_name": "B", "value": str(BREATH_UP)}], True, True)
        print("bob:", r.errors, r.warnings)
    if "TorchBob" not in [c.component_name for c in BS.list_components(CHARACTER)]:
        BS.add_component(CHARACTER, "BPC_TorchBob_C", "TorchBob")
    result = BS.compile_blueprint(CHARACTER)
    print("character compiles:", result.success, result.errors)


def main():
    import_hands()
    lens_material()
    components()
    wiring()
    right_hand()
    sway()
    EAL.save_directory("/Game/GriyaSunyata", only_if_is_dirty=True, recursive=True)
    EAL.save_directory("/Game/Variant_Horror", only_if_is_dirty=True, recursive=True)


if __name__ == "__main__":
    main()
