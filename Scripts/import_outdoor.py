"""Import the outdoor models and textures and build their materials. Run inside the Unreal editor (PIE stopped):

    import runpy; runpy.run_path(".../Scripts/import_outdoor.py", run_name="__main__")

Sources: SourceAssets/Models/custom/*.glb (Scripts/blender/build_outdoor.py), SourceAssets/Textures
(Poly Haven sets and the leaf textures in foliage/). Safe to run again: existing assets are re-imported.
"""
import os

import unreal

ROOT = "/home/hafidzprasetya/UnrealProjects/GriyaSunyata/SourceAssets"
MODELS = ("kuntilanak", "grass_patch", "hill_ring", "window_open", "roof_main", "roof_corridor", "fence_section", "fence_pillar",
          "tree_a", "tree_b", "tree_c", "shrub", "bamboo", "fern", "taro", "rock_a", "rock_b", "rock_small", "root_a", "leaf_litter",
          "clock_face", "books_row_a", "books_row_b", "books_stack")
SETS = ("clay_roof_tiles_02", "bark_brown_02", "mossy_rock")
# instance: (leaf texture it borrows, tint, wind) - dead leaves on the ground lie still
LEAF_EXTRA = {"LeafDry": ("LeafBroad", (1.5, 0.6, 0.15), (0.0, 100.0, 0.0))}      # the texture is green: red above 1 turns it brown
LEAVES = {"LeafBroad": "leaf_broad", "LeafBamboo": "leaf_bamboo", "Fern": "fern_frond", "Taro": "leaf_taro", "Grass": "grass_tuft"}
# the leaf textures are drawn bright; these bring them down to night-forest greens
LEAF_TINT = {"LeafBroad": (0.30, 0.36, 0.26), "LeafBamboo": (0.36, 0.42, 0.26), "Fern": (0.28, 0.36, 0.24), "Taro": (0.22, 0.32, 0.22), "Grass": (0.17, 0.21, 0.11)}
LODS = {"tree_a": (1.0, 0.45, 0.2), "tree_b": (1.0, 0.45, 0.2), "tree_c": (1.0, 0.45, 0.2), "bamboo": (1.0, 0.4, 0.15)}

MODEL_DIR = "/Game/GriyaSunyata/Models/custom"
TEX_DIR = "/Game/GriyaSunyata/Textures"
MAT_DIR = "/Game/GriyaSunyata/Materials"
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def _task(filename, folder, name=None):
    task = unreal.AssetImportTask()
    task.filename = filename
    task.destination_path = folder
    if name:
        task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = True
    return task


def import_models():
    tools.import_asset_tasks([_task(f"{ROOT}/Models/custom/{name}.glb", MODEL_DIR) for name in MODELS])
    smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for name in MODELS:
        mesh = unreal.load_asset(f"{MODEL_DIR}/{name}/StaticMeshes/{name}")
        if mesh is None:
            raise RuntimeError(f"model did not import: {name}")
        nanite = mesh.get_editor_property("nanite_settings")
        if nanite.enabled:
            nanite.enabled = False
            smes.set_nanite_settings(mesh, nanite, True)
            EAL.save_loaded_asset(mesh, only_if_is_dirty=False)
        if name in LODS:
            options = unreal.StaticMeshReductionOptions()
            options.reduction_settings = [unreal.StaticMeshReductionSettings(percent_triangles=p, screen_size=s)
                                          for p, s in zip(LODS[name], (1.0, 0.35, 0.12))]
            options.auto_compute_lod_screen_size = False
            smes.set_lods(mesh, options)
            EAL.save_loaded_asset(mesh, only_if_is_dirty=False)
        print(name, "tris", mesh.get_num_triangles(0), "lods", mesh.get_num_lods())


def import_textures():
    tasks = []
    for s in SETS:
        for suffix in ("diff", "nor_dx", "arm"):
            tasks.append(_task(f"{ROOT}/Textures/{s}_{suffix}_1k.jpg", TEX_DIR, f"T_{s}_{suffix}"))
    for slot, src in LEAVES.items():
        tasks.append(_task(f"{ROOT}/Textures/foliage/{src}.png", TEX_DIR, f"T_Foliage_{slot}"))
    tools.import_asset_tasks(tasks)
    for s in SETS:
        nor = unreal.load_asset(f"{TEX_DIR}/T_{s}_nor_dx")
        nor.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        nor.set_editor_property("srgb", False)
        arm = unreal.load_asset(f"{TEX_DIR}/T_{s}_arm")
        arm.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        arm.set_editor_property("srgb", False)
        for suffix in ("diff", "nor_dx", "arm"):
            EAL.save_asset(f"{TEX_DIR}/T_{s}_{suffix}", only_if_is_dirty=False)


def _new_material(name):
    path = f"{MAT_DIR}/{name}"
    if EAL.does_asset_exist(path):
        return unreal.load_asset(path), False
    return tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew()), True


def _instance(name, parent):
    path = f"{MAT_DIR}/Graybox/{name}"
    mi = unreal.load_asset(path) if EAL.does_asset_exist(path) else tools.create_asset(
        name, f"{MAT_DIR}/Graybox", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, parent)
    return mi


def _tex(mat, name, default, sampler, x, y):
    node = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("texture", unreal.load_asset(default))
    node.set_editor_property("sampler_type", sampler)
    return node


def _vec(mat, name, rgb, x, y):
    node = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, x, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("default_value", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    return node


# slot: (sway at the top in cm, height in cm at which the sway is full, share of the sway that even the lowest
# vertex gets). Leaves on a tree hang free, so they all move a little; grass, ferns and taro stay rooted.
WIND = {"LeafBroad": (20.0, 650.0, 0.35), "LeafBamboo": (30.0, 600.0, 0.3), "Fern": (10.0, 70.0, 0.0), "Taro": (8.0, 95.0, 0.0), "Grass": (11.0, 42.0, 0.0)}
WIND_CODE = """
float h = saturate((WorldPos.z - ObjectPos.z) / max(Height, 1.0));
float w = max(h * h, Base);
float phase = dot(WorldPos.xy, float2(0.011, 0.007));
float gust = 0.55 + 0.45 * sin(Time * 0.31 + phase * 0.35);
float sway = sin(Time * 1.3 + phase) + 0.45 * sin(Time * 2.9 + phase * 2.3 + WorldPos.z * 0.02);
float flutter = 0.2 * sin(Time * 6.5 + WorldPos.x * 0.21 + WorldPos.y * 0.17 + WorldPos.z * 0.13);
float push = (sway * gust + flutter) * Strength * w;
return float3(0.8 * push, 0.6 * push, -0.15 * abs(sway) * gust * Strength * w);
"""


def _scalar(mat, name, value, x, y):
    node = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, x, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("default_value", value)
    return node


def add_wind(mat):
    """Sway in the wind: slow gusts bend everything one way, a faster flutter shakes single leaves. Does nothing
    if the material already moves its vertices."""
    if MEL.get_material_property_input_node(mat, unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
        return False
    sources = {
        "WorldPos": MEL.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -1000, 700),
        "ObjectPos": MEL.create_material_expression(mat, unreal.MaterialExpressionObjectPositionWS, -1000, 800),
        "Time": MEL.create_material_expression(mat, unreal.MaterialExpressionTime, -1000, 900),
        "Strength": _scalar(mat, "WindStrength", 6.0, -1000, 1000),
        "Height": _scalar(mat, "WindHeight", 300.0, -1000, 1100),
        "Base": _scalar(mat, "WindBase", 0.0, -1000, 1200),
    }
    sources["WorldPos"].set_editor_property("world_position_shader_offset", unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    code = MEL.create_material_expression(mat, unreal.MaterialExpressionCustom, -600, 900)
    code.set_editor_property("code", WIND_CODE)
    code.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    inputs = []
    for name in sources:
        entry = unreal.CustomInput()
        entry.set_editor_property("input_name", name)
        inputs.append(entry)
    code.set_editor_property("inputs", inputs)
    for name, node in sources.items():
        MEL.connect_material_expressions(node, "", code, name)
    MEL.connect_material_property(code, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, only_if_is_dirty=False)
    return True


def leaf_material():
    """Masked, two-sided leaf card: colour and cut-out from one texture, light passing through the blade."""
    mat, fresh = _new_material("M_Griya_Leaf")
    if fresh:
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        mat.set_editor_property("two_sided", True)
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
        mat.set_editor_property("opacity_mask_clip_value", 0.4)
        tex = _tex(mat, "LeafMap", f"{TEX_DIR}/T_Foliage_LeafBroad", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -700, 0)
        tint = _vec(mat, "Tint", (0.55, 0.6, 0.5), -700, 300)
        colour = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -400, 100)
        MEL.connect_material_expressions(tex, "RGB", colour, "A")
        MEL.connect_material_expressions(tint, "", colour, "B")
        through = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -400, 350)
        through.set_editor_property("const_b", 0.6)
        MEL.connect_material_expressions(colour, "", through, "A")
        rough = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -400, 500)
        rough.set_editor_property("r", 0.65)
        MEL.connect_material_property(colour, "", unreal.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(through, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
        MEL.connect_material_property(tex, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
        MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(mat)
        EAL.save_loaded_asset(mat, only_if_is_dirty=False)
    add_wind(mat)
    for slot in LEAVES:
        mi = _instance(f"MI_Griya_{slot}", mat)
        for name, value in zip(("WindStrength", "WindHeight", "WindBase"), WIND[slot]):
            MEL.set_material_instance_scalar_parameter_value(mi, name, value)
        MEL.set_material_instance_texture_parameter_value(mi, "LeafMap", unreal.load_asset(f"{TEX_DIR}/T_Foliage_{slot}"))
        MEL.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(*LEAF_TINT[slot], 1.0))
        EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    for slot, (source, tint, wind) in LEAF_EXTRA.items():
        mi = _instance(f"MI_Griya_{slot}", mat)
        MEL.set_material_instance_texture_parameter_value(mi, "LeafMap", unreal.load_asset(f"{TEX_DIR}/T_Foliage_{source}"))
        MEL.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(*tint, 1.0))
        for name, value in zip(("WindStrength", "WindHeight", "WindBase"), wind):
            MEL.set_material_instance_scalar_parameter_value(mi, name, value)
        EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    return mat


def uv_material():
    """Textured surface mapped by the mesh UVs (the roof slopes), unlike the triplanar wall material."""
    mat, fresh = _new_material("M_Griya_UVSurface")
    if fresh:
        s = "clay_roof_tiles_02"
        base = _tex(mat, "BaseColorMap", f"{TEX_DIR}/T_{s}_diff", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -700, 0)
        nor = _tex(mat, "NormalMap", f"{TEX_DIR}/T_{s}_nor_dx", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, -700, 300)
        arm = _tex(mat, "ARMMap", f"{TEX_DIR}/T_{s}_arm", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, -700, 600)
        tint = _vec(mat, "Tint", (1.0, 1.0, 1.0), -700, -250)
        colour = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -350, -100)
        MEL.connect_material_expressions(base, "RGB", colour, "A")
        MEL.connect_material_expressions(tint, "", colour, "B")
        MEL.connect_material_property(colour, "", unreal.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(nor, "RGB", unreal.MaterialProperty.MP_NORMAL)
        MEL.connect_material_property(arm, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
        MEL.connect_material_property(arm, "G", unreal.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(mat)
        EAL.save_loaded_asset(mat, only_if_is_dirty=False)
    mi = _instance("MI_Griya_RoofTile", mat)
    MEL.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(0.75, 0.62, 0.55, 1.0))   # weathered, mossy
    EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    return mat


RAIN_LOOK = {"Brightness": 4.0, "Opacity": 1.0}
RAIN_UV = """
float u = (WorldPos.x + WorldPos.y + WorldPos.z * 0.12) / 260.0 + frac(dot(ObjectPos.xy, float2(0.0137, 0.0271)));
float v = -WorldPos.z / 520.0;
return float4(u, v - Time * 1.5, u * 1.7 + 0.37, v * 1.5 - Time * 1.1);
"""


def rain_material():
    """Rain as sheets: two layers of streaks sliding down a see-through plane. The streaks are placed by world
    position, so every sheet shows a different part of the pattern, and they fade out close to the eye so that
    walking through a sheet does not show its edge."""
    tools.import_asset_tasks([_task(f"{ROOT}/Textures/fx/rain_streaks.png", TEX_DIR, "T_Rain_Streaks")])
    mat, fresh = _new_material("M_Griya_Rain")
    if fresh:
        _rain_graph(mat)
    mi = _instance("MI_Griya_Rain", mat)            # what the level uses: the look is tuned here, not in the graph
    for name, value in RAIN_LOOK.items():
        MEL.set_material_instance_scalar_parameter_value(mi, name, value)
    EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    return mat


def _rain_graph(mat):
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    sources = {
        "WorldPos": MEL.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -1300, 0),
        "ObjectPos": MEL.create_material_expression(mat, unreal.MaterialExpressionObjectPositionWS, -1300, 100),
        "Time": MEL.create_material_expression(mat, unreal.MaterialExpressionTime, -1300, 200),
    }
    uv = MEL.create_material_expression(mat, unreal.MaterialExpressionCustom, -1000, 100)
    uv.set_editor_property("code", RAIN_UV)
    uv.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    inputs = []
    for name in sources:
        entry = unreal.CustomInput()
        entry.set_editor_property("input_name", name)
        inputs.append(entry)
    uv.set_editor_property("inputs", inputs)
    for name, node in sources.items():
        MEL.connect_material_expressions(node, "", uv, name)
    layers = []
    for index, (r, g, b, a) in enumerate(((True, True, False, False), (False, False, True, True))):
        mask = MEL.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -750, index * 250)
        for prop, on in zip("rgba", (r, g, b, a)):
            mask.set_editor_property(prop, on)
        MEL.connect_material_expressions(uv, "", mask, "")
        tex = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -550, index * 250)
        tex.set_editor_property("texture", unreal.load_asset(f"{TEX_DIR}/T_Rain_Streaks"))
        MEL.connect_material_expressions(mask, "", tex, "UVs")
        layers.append(tex)
    far = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -300, 250)
    far.set_editor_property("const_b", 0.55)
    MEL.connect_material_expressions(layers[1], "R", far, "A")
    streaks = MEL.create_material_expression(mat, unreal.MaterialExpressionAdd, -150, 100)
    MEL.connect_material_expressions(layers[0], "R", streaks, "A")
    MEL.connect_material_expressions(far, "", streaks, "B")
    colour = _vec(mat, "Colour", (0.55, 0.62, 0.75), -300, -200)
    glow = _scalar(mat, "Brightness", 0.5, -300, -50)
    lit = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, 0, -150)
    MEL.connect_material_expressions(colour, "", lit, "A")
    MEL.connect_material_expressions(glow, "", lit, "B")
    emissive = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, 150, -50)
    MEL.connect_material_expressions(lit, "", emissive, "A")
    MEL.connect_material_expressions(streaks, "", emissive, "B")
    # nothing within 40 cm of the eye, full strength from 2 m on
    depth = MEL.create_material_expression(mat, unreal.MaterialExpressionPixelDepth, -300, 450)
    near = MEL.create_material_expression(mat, unreal.MaterialExpressionCustom, -100, 450)
    near.set_editor_property("code", "return saturate((Depth - 40.0) / 160.0);")
    near.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    entry = unreal.CustomInput()
    entry.set_editor_property("input_name", "Depth")
    near.set_editor_property("inputs", [entry])
    MEL.connect_material_expressions(depth, "", near, "Depth")
    strength = _scalar(mat, "Opacity", 0.55, -100, 600)
    faded = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, 100, 500)
    MEL.connect_material_expressions(near, "", faded, "A")
    MEL.connect_material_expressions(strength, "", faded, "B")
    opacity = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, 250, 300)
    MEL.connect_material_expressions(streaks, "", opacity, "A")
    MEL.connect_material_expressions(faded, "", opacity, "B")
    MEL.connect_material_property(emissive, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat, only_if_is_dirty=False)


# instance: (picture, roughness). The pictures come from Scripts/make_pictures.py.
PICTURES = {"ClockFace": ("clock_face", 0.45), "PortraitIbu": ("portrait_ibu", 0.7), "PortraitKeluarga": ("portrait_keluarga", 0.7)}


def picture_material():
    """A flat picture on the mesh's own UVs: the clock dial and the photographs in the frames."""
    tools.import_asset_tasks([_task(f"{ROOT}/Textures/pictures/{source}.png", TEX_DIR, f"T_Pic_{source}") for source, _ in PICTURES.values()])
    mat, fresh = _new_material("M_Griya_Picture")
    if fresh:
        tex = _tex(mat, "Picture", f"{TEX_DIR}/T_Pic_clock_face", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -500, 0)
        rough = _scalar(mat, "Roughness", 0.6, -500, 300)
        MEL.connect_material_property(tex, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(mat)
        EAL.save_loaded_asset(mat, only_if_is_dirty=False)
    for name, (source, roughness) in PICTURES.items():
        mi = _instance(f"MI_Griya_{name}", mat)
        MEL.set_material_instance_texture_parameter_value(mi, "Picture", unreal.load_asset(f"{TEX_DIR}/T_Pic_{source}"))
        MEL.set_material_instance_scalar_parameter_value(mi, "Roughness", roughness)
        EAL.save_loaded_asset(mi, only_if_is_dirty=False)
    return mat


def glass_material():
    """Old window glass: mostly clear, faintly green, with a dull reflection."""
    mat, fresh = _new_material("M_Griya_Glass")
    if fresh:
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        mat.set_editor_property("two_sided", True)
        mat.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
        colour = _vec(mat, "Tint", (0.10, 0.14, 0.12), -500, 0)
        opacity = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -500, 250)
        opacity.set_editor_property("parameter_name", "Opacity")
        opacity.set_editor_property("default_value", 0.16)
        rough = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -500, 400)
        rough.set_editor_property("r", 0.12)
        MEL.connect_material_property(colour, "", unreal.MaterialProperty.MP_BASE_COLOR)
        MEL.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)
        MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
        MEL.recompile_material(mat)
        EAL.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


SKY_SHADER = """
float3 d = normalize(Dir);
float yaw = radians(Yaw);
float az = atan2(d.y, d.x) + yaw;
float u = frac(az / 6.2831853 + 0.5);
float v = acos(clamp(d.z, -1.0, 1.0)) / 3.14159265;
return float2(u, v);
"""


def sky_material():
    """Night sky dome: a lat-long photograph of the stars and the moon, unlit, turned by Yaw (degrees)."""
    tools.import_asset_tasks([_task(f"{ROOT}/Sky/night_sky.exr", TEX_DIR, "T_Sky_Night")])
    tex = unreal.load_asset(f"{TEX_DIR}/T_Sky_Night")
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)   # no seam where u wraps
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("max_texture_size", 2048)
    EAL.save_asset(f"{TEX_DIR}/T_Sky_Night", only_if_is_dirty=False)
    mat, fresh = _new_material("M_Griya_Sky")
    if fresh:
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        mat.set_editor_property("two_sided", True)
        mat.set_editor_property("is_sky", True)
        cam = MEL.create_material_expression(mat, unreal.MaterialExpressionCameraVectorWS, -1300, 0)
        flip = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -1100, 0)
        flip.set_editor_property("const_b", -1.0)
        MEL.connect_material_expressions(cam, "", flip, "A")
        yaw = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -1100, 200)
        yaw.set_editor_property("parameter_name", "Yaw")
        yaw.set_editor_property("default_value", 0.0)
        uv = MEL.create_material_expression(mat, unreal.MaterialExpressionCustom, -850, 50)
        uv.set_editor_property("code", SKY_SHADER.strip())
        uv.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
        pins = []
        for name in ("Dir", "Yaw"):
            pin = unreal.CustomInput()
            pin.set_editor_property("input_name", name)
            pins.append(pin)
        uv.set_editor_property("inputs", pins)
        MEL.connect_material_expressions(flip, "", uv, "Dir")
        MEL.connect_material_expressions(yaw, "", uv, "Yaw")
        sample = _tex(mat, "SkyMap", f"{TEX_DIR}/T_Sky_Night", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR, -600, 0)
        MEL.connect_material_expressions(uv, "", sample, "UVs")
        bright = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -600, 300)
        bright.set_editor_property("parameter_name", "Brightness")
        bright.set_editor_property("default_value", 0.5)
        scaled = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -350, 100)
        MEL.connect_material_expressions(sample, "RGB", scaled, "A")
        MEL.connect_material_expressions(bright, "", scaled, "B")
        cap = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -350, 300)   # keeps the moon from blowing out
        cap.set_editor_property("parameter_name", "MaxBrightness")
        cap.set_editor_property("default_value", 8.0)
        limited = MEL.create_material_expression(mat, unreal.MaterialExpressionMin, -150, 150)
        MEL.connect_material_expressions(scaled, "", limited, "A")
        MEL.connect_material_expressions(cap, "", limited, "B")
        MEL.connect_material_property(limited, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.recompile_material(mat)
        EAL.save_loaded_asset(mat, only_if_is_dirty=False)
    return mat


def text_material():
    """Unlit copy of the engine's text material, so lock digits stay readable inside the dark lock case."""
    path = f"{MAT_DIR}/M_Griya_TextUnlit"
    if not EAL.does_asset_exist(path):
        EAL.duplicate_asset("/Engine/EngineMaterials/DefaultTextMaterialOpaque", path)
        mat = unreal.load_asset(path)
        colour = MEL.get_material_property_input_node(mat, unreal.MaterialProperty.MP_BASE_COLOR)
        output = MEL.get_material_property_input_node_output_name(mat, unreal.MaterialProperty.MP_BASE_COLOR)
        mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        if colour:
            MEL.connect_material_property(colour, output, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        MEL.recompile_material(mat)
        EAL.save_loaded_asset(mat, only_if_is_dirty=False)
    return unreal.load_asset(path)


def main():
    import_textures()
    import_models()
    tools.import_asset_tasks([_task(f"{ROOT}/Models/custom/lock_cover.glb", MODEL_DIR)])
    for build in (leaf_material, uv_material, glass_material, sky_material, text_material, rain_material, picture_material):
        mat = build()
        text = unreal.MaterialNodeService.get_material_diagnostics(mat.get_path_name().split(".")[0]).export_text()
        print(mat.get_name(), "bIsCompiledOk=True" in text)


if __name__ == "__main__":
    main()
