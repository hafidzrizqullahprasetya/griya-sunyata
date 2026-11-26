"""Build M_Griya_Arm, the material of the first-person arm. Run inside the Unreal editor.

The arm is the mannequin mesh. The material works from the vertex position in the reference pose,
so it can do three things without a new model or textures:
  - cut away everything except the right arm (opacity mask), unless WholeBody is 1,
  - paint the arms as worn shirt sleeves with a cuff (GDD: "kemeja lusuh berdebu"),
  - paint the hands past the cuff as skin,
  - with HandsOff 1 (the default), cut the mannequin's hand away just past the wrist and paint what is left as
    sleeve: the player's real right hand is a separate mesh on the hand_r bone (Scripts/setup_hands.py),
  - with WholeBody 1 (instance MI_Griya_Body, used on the body the player sees when looking down):
    shirt on the torso, trousers below the belt, dark shoes.
"""
import unreal

PATH = "/Game/GriyaSunyata/Materials/M_Griya_Arm"
BODY = "/Game/GriyaSunyata/Materials/MI_Griya_Body"
MEL = unreal.MaterialEditingLibrary

# Reference-pose joints of the right arm in mesh space (cm), read from SK_Mannequin.
SHADE = """
float3 S = float3(-19.0, -2.6, 143.6);
float3 E = float3(-35.0, -1.9, 120.9);
float3 W = float3(-47.8, 15.7, 104.5);
float3 M = float3(-abs(P.x), P.y, P.z);
float3 fore = normalize(W - E);
float3 T = W + fore * 22.0;
float3 a = M - S; float3 ab = E - S;
float d1 = length(a - ab * saturate(dot(a, ab) / dot(ab, ab)));
float3 c = M - E; float3 cd = T - E;
float d2 = length(c - cd * saturate(dot(c, cd) / dot(cd, cd)));
float arm = (min(d1, d2) < 9.5 && M.x < -17.0) ? 1.0 : 0.0;
float t = dot(M - E, fore);
// HandsOff: a real hand (HandR) sits on hand_r, and its skin starts at the wrist (t 27.25). The sleeve runs on
// 0.8 cm past that, over the heel of the hand, as cloth. Cut where the mannequin's own skin starts (t 24.4), it
// left 3 cm of nothing between sleeve and hand, and the hand looked stuck on.
float keep = max(arm * step(P.x, 0.0) * (1.0 - HandsOff * step(28.05, t)), step(0.5, WholeBody));
float skin = max(arm * smoothstep(24.6, 25.0, t) * (1.0 - HandsOff), step(150.0, P.z) * (1.0 - arm));
float cuffFrom = lerp(20.6, 24.0, HandsOff);
float cuff = arm * step(cuffFrom, t) * (1.0 - skin);
float seam = 1.0 - 0.35 * arm * step(cuffFrom, t) * (1.0 - step(cuffFrom + 0.4, t));
float weave = 0.5 + 0.5 * sin(P.x * 38.0) * sin(P.z * 38.0 + P.y * 38.0);
float blotch = 0.5 + 0.5 * sin(P.x * 0.9 + sin(P.z * 0.7) * 2.0) * sin(P.y * 1.1 + P.z * 0.5);
float legs = (1.0 - arm) * (1.0 - step(97.0, P.z));
float belt = (1.0 - arm) * step(97.0, P.z) * (1.0 - step(100.5, P.z));
float shoes = (1.0 - arm) * (1.0 - step(9.0, P.z));
float3 cloth = Cloth * lerp(1.0, 0.8, cuff) * seam;
cloth = lerp(cloth, Trousers, legs);
cloth *= (0.84 + 0.16 * weave) * (0.72 + 0.28 * blotch);
cloth = lerp(cloth, float3(0.02, 0.014, 0.01), max(belt, shoes));
float3 flesh = Skin * (0.9 + 0.1 * blotch);
return float4(lerp(cloth, flesh, skin), keep);
"""
SKIN_MASK = """
float3 E = float3(-35.0, -1.9, 120.9);
float3 W = float3(-47.8, 15.7, 104.5);
float3 M = float3(-abs(P.x), P.y, P.z);
return smoothstep(24.6, 25.0, dot(M - E, normalize(W - E))) * step(M.x, -17.0) * (1.0 - HandsOff);
"""


def custom(mat, code, output_type, names, x, y):
    node = MEL.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    node.set_editor_property("code", code.strip())
    node.set_editor_property("output_type", output_type)
    inputs = []
    for name in names:
        pin = unreal.CustomInput()
        pin.set_editor_property("input_name", name)
        inputs.append(pin)
    node.set_editor_property("inputs", inputs)
    return node


def colour(mat, name, rgb, x, y):
    node = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, x, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("default_value", unreal.LinearColor(*rgb, 1.0))
    return node


def main():
    # Always start from a new asset: clearing an existing graph leaves stray parameter nodes behind.
    # Deleting drops the references to it: afterwards set BP_GriyaCharacter.Arms OverrideMaterials again, and the
    # Material pin of the two Set Material nodes (FirstPersonMesh, MI_Griya_Body) in its BeginPlay.
    for old in (BODY, PATH):
        if unreal.EditorAssetLibrary.does_asset_exist(old):
            unreal.EditorAssetLibrary.delete_asset(old)
    folder, name = PATH.rsplit("/", 1)
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    mat.set_editor_property("two_sided", False)
    # Without this flag a skeletal mesh silently falls back to the grey default material.
    MEL.set_base_material_usage(mat, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)

    # The pre-skinned position only exists in the vertex shader, so it is carried to the pixel shader.
    vertex_pos = MEL.create_material_expression(mat, unreal.MaterialExpressionPreSkinnedPosition, -1150, 0)
    pos = MEL.create_material_expression(mat, unreal.MaterialExpressionVertexInterpolator, -900, 0)
    MEL.connect_material_expressions(vertex_pos, "", pos, "")
    cloth = colour(mat, "Cloth", (0.21, 0.19, 0.13), -900, 150)   # dusty khaki
    skin = colour(mat, "Skin", (0.30, 0.15, 0.08), -900, 350)     # sawo matang
    trousers = colour(mat, "Trousers", (0.035, 0.028, 0.022), -900, 550)
    whole = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -900, 750)
    whole.set_editor_property("parameter_name", "WholeBody")
    whole.set_editor_property("default_value", 0.0)
    hands_off = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -900, 850)
    hands_off.set_editor_property("parameter_name", "HandsOff")
    hands_off.set_editor_property("default_value", 1.0)

    shade = custom(mat, SHADE, unreal.CustomMaterialOutputType.CMOT_FLOAT4, ["P", "Cloth", "Skin", "Trousers", "WholeBody", "HandsOff"], -550, 100)
    MEL.connect_material_expressions(pos, "", shade, "P")
    MEL.connect_material_expressions(cloth, "", shade, "Cloth")
    MEL.connect_material_expressions(skin, "", shade, "Skin")
    MEL.connect_material_expressions(trousers, "", shade, "Trousers")
    MEL.connect_material_expressions(whole, "", shade, "WholeBody")
    MEL.connect_material_expressions(hands_off, "", shade, "HandsOff")

    rgb = MEL.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -250, 50)
    rgb.set_editor_properties({"r": True, "g": True, "b": True, "a": False})
    alpha = MEL.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -250, 200)
    alpha.set_editor_properties({"r": False, "g": False, "b": False, "a": True})
    MEL.connect_material_expressions(shade, "", rgb, "")
    MEL.connect_material_expressions(shade, "", alpha, "")
    MEL.connect_material_property(rgb, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(alpha, "", unreal.MaterialProperty.MP_OPACITY_MASK)

    is_skin = custom(mat, SKIN_MASK, unreal.CustomMaterialOutputType.CMOT_FLOAT1, ["P", "HandsOff"], -550, 450)
    MEL.connect_material_expressions(pos, "", is_skin, "P")
    MEL.connect_material_expressions(hands_off, "", is_skin, "HandsOff")
    rough = MEL.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -250, 400)
    rough.set_editor_properties({"const_a": 0.9, "const_b": 0.55})
    MEL.connect_material_expressions(is_skin, "", rough, "Alpha")
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    MEL.recompile_material(mat)
    unreal.EditorAssetLibrary.save_asset(PATH, only_if_is_dirty=False)

    folder, name = BODY.rsplit("/", 1)
    body = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(body, mat)
    MEL.set_material_instance_scalar_parameter_value(body, "WholeBody", 1.0)
    MEL.update_material_instance(body)
    unreal.EditorAssetLibrary.save_asset(BODY, only_if_is_dirty=False)
    return mat


if __name__ == "__main__":
    main()
