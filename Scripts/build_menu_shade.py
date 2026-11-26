"""A shade behind the menu column so its text stays readable when lightning lights the scene behind it.
Run inside the Unreal editor (PIE stopped):

    import runpy; runpy.run_path(".../Scripts/build_menu_shade.py", run_name="__main__")

Measured with contrast-check.py at the lightning peak (moon held at 110 lux): the brass title fell to 1.55:1 and
the button text to 2.83:1 over the lit taro leaves. The shade is ink, full under the column and fading out across
the next 45% of its width, so the house on the right stays in view. The loading film hides it with the column.
"""
import os

import unreal

BS = unreal.BlueprintService
WS = unreal.WidgetService
MENU = "/Game/GriyaSunyata/UI/WBP_Menu"
SOURCE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "SourceAssets", "UI", "Menu", "menu_shade.png")
TEXTURE = "/Game/GriyaSunyata/UI/Menu/T_Menu_Shade"
WIDTH = 980.0
STRENGTH = 0.78          # opacity of the ink at the column


def texture():
    task = unreal.AssetImportTask()
    task.filename, task.destination_path, task.destination_name = SOURCE, TEXTURE.rsplit("/", 1)[0], TEXTURE.rsplit("/", 1)[1]
    task.automated, task.replace_existing, task.save = True, True, True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = unreal.load_asset(TEXTURE)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
    return tex


def widget(tex):
    if not WS.widget_exists(MENU, "Shade"):
        WS.add_component(MENU, "Image", "Shade", "MenuRoot", True, 1)        # above the full-screen scrim, under the column
        BS.compile_blueprint(MENU)
    unreal.load_asset(MENU)
    shade = unreal.find_object(None, f"{MENU}.WBP_Menu:WidgetTree.Shade")
    brush = shade.get_editor_property("brush")
    brush.set_editor_property("resource_object", tex)
    brush.set_editor_property("draw_as", unreal.SlateBrushDrawType.IMAGE)
    shade.set_editor_property("brush", brush)
    shade.set_editor_property("color_and_opacity", unreal.LinearColor(0.012, 0.007, 0.004, STRENGTH))   # ink #2B1D12
    shade.set_editor_property("visibility", unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    slot = shade.slot
    anchors = unreal.Anchors()
    anchors.import_text("(Minimum=(X=0,Y=0),Maximum=(X=0,Y=1))")
    slot.set_anchors(anchors)
    slot.set_offsets(unreal.Margin(0.0, 0.0, WIDTH, 0.0))
    BS.compile_blueprint(MENU)


def film_hides_it():
    """StartFilm collapses the column widgets one by one; the shade joins them."""
    nodes = {n.node_id: n.node_title.split("\n")[0] for n in BS.get_nodes_in_graph(MENU, "EventGraph")}
    links = BS.get_connections(MENU, "EventGraph")
    if any(c.source_pin_name == "Shade" for c in links):
        return
    back = [c.target_node_id for c in links if c.source_pin_name == "Back" and c.target_pin_name == "self" and nodes.get(c.target_node_id) == "Set Visibility"][0]
    after = [c.target_node_id for c in links if c.source_node_id == back and c.source_pin_name == "then"][0]
    BS.disconnect_pin(MENU, "EventGraph", back, "then")
    r = BS.build_graph(MENU, "EventGraph",
                       [{"ref": "S", "type": "variable_get", "params": {"variable": "Shade"}}, {"ref": "V", "type": "function_call", "params": {"class": "Widget", "function": "SetVisibility"}}],
                       [{"from_": f"{back}.then", "to": "V.execute"}, {"from_": "S.Shade", "to": "V.self"}, {"from_": "V.then", "to": f"{after}.execute"}],
                       [{"node_ref": "V", "pin_name": "InVisibility", "value": "Collapsed"}], True, False)
    print("film hides the shade:", r.errors, r.warnings)


def main():
    widget(texture())
    film_hides_it()
    result = BS.compile_blueprint(MENU)
    unreal.EditorAssetLibrary.save_asset(MENU, only_if_is_dirty=False)
    print("menu shade:", result.success, result.errors)


if __name__ == "__main__":
    main()
