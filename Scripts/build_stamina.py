"""Make the template's sprint meter (UI_Horror) read like the rest of the HUD. Run inside the Unreal editor
with PIE stopped:

    import runpy; runpy.run_path(".../Scripts/build_stamina.py", run_name="__main__")

The template shows a thick framed bar at the bottom of the screen with no label, all the time. Players asked
what it was. Now it is a thin bar in the style of "Kewarasan" with the caption "Tenaga", and it is only on
screen while the meter is not full, which is when the player is running or catching breath.
Re-runnable: widgets and nodes are only added when missing.
"""
import unreal

BS = unreal.BlueprintService
WS = unreal.WidgetService
EAL = unreal.EditorAssetLibrary

METER = "/Game/Variant_Horror/UI/UI_Horror"
HUD = "/Game/GriyaSunyata/UI/WBP_InteractionHUD"
CAPTION = "Tenaga"
BAR_SIZE = (220.0, 8.0)             # the size of SanityBar in the HUD
FULL = 0.999                        # the meter counts as full from here, and the bar leaves the screen


def _set(widget, prop, value):
    if not WS.set_property(METER, widget, prop, value):
        print(f"  {widget}.{prop}: not set")


def widgets():
    if not WS.widget_exists(METER, "StaminaBox"):
        WS.add_component(METER, "VerticalBox", "StaminaBox", "Overlay_22", False, 0)
        WS.add_component(METER, "TextBlock", "StaminaCaption", "StaminaBox", False, 0)
        WS.reparent_widget(METER, "SizeBox_46", "StaminaBox")
    # the box takes the place the bar had in the overlay: bottom centre
    _set("StaminaBox", "Slot.HorizontalAlignment", "HAlign_Center")
    _set("StaminaBox", "Slot.VerticalAlignment", "VAlign_Bottom")
    _set("StaminaBox", "Slot.Padding", "(Left=50.0,Top=50.0,Right=50.0,Bottom=46.0)")
    _set("StaminaCaption", "Text", CAPTION)
    for prop in ("Font", "ColorAndOpacity", "ShadowColorAndOpacity"):          # copied as text from the HUD's caption
        _set("StaminaCaption", prop, WS.get_property(HUD, "SanityCaption", prop))
    _set("StaminaCaption", "Slot.HorizontalAlignment", "HAlign_Left")
    _set("StaminaCaption", "Slot.Padding", "(Left=0.0,Top=0.0,Right=0.0,Bottom=4.0)")
    _set("SizeBox_46", "Slot.HorizontalAlignment", "HAlign_Left")
    _set("SizeBox_46", "WidthOverride", str(BAR_SIZE[0]))
    _set("SizeBox_46", "HeightOverride", str(BAR_SIZE[1]))
    _set("Border_0", "Padding", "(Left=0.0,Top=0.0,Right=0.0,Bottom=0.0)")
    frame = WS.get_property(METER, "Border_0", "Background")
    _set("Border_0", "Background", frame.replace("A=0.750000", "A=0.000000"))        # the frame's outline
    # the style arrives as text, and a field the text does not name keeps its old value: the template's white
    # square stayed behind the bar until the texture was cleared by name
    style = WS.get_property(HUD, "SanityBar", "WidgetStyle").replace("ResourceName=", "ResourceObject=None,ResourceName=")
    _set("ProgressBar_21", "WidgetStyle", style)
    _set("ProgressBar_21", "FillColorAndOpacity", WS.get_property(HUD, "SanityBar", "FillColorAndOpacity"))
    _set("SafeZone_0", "RenderOpacity", "0.0")                                        # nothing to show until it drains


def graph():
    nodes = BS.get_nodes_in_graph(METER, "EventGraph")
    if any(str(n.node_title).split("\n")[0] == "Set Render Opacity" for n in nodes):
        return
    title = lambda n: str(n.node_title).split("\n")[0]
    set_percent = next(n.node_id for n in nodes if title(n) == "Set Percent")
    updated = next(n.node_id for n in nodes if title(n) == "On Sprint Meter Updated" and n.node_type == "K2Node_CustomEvent")
    fc = lambda ref, cls, fn: {"ref": ref, "type": "function_call", "params": {"class": cls, "function": fn}}
    result = BS.build_graph(
        METER, "EventGraph",
        [{"ref": "Zone", "type": "variable_get", "params": {"variable": "SafeZone_0"}}, fc("Show", "Widget", "SetRenderOpacity"),
         fc("Full", "KismetMathLibrary", "GreaterEqual_DoubleDouble"), fc("Pick", "KismetMathLibrary", "SelectFloat")],
        [{"from_": f"{set_percent}.then", "to": "Show.execute"}, {"from_": "Zone.SafeZone_0", "to": "Show.self"},
         {"from_": f"{updated}.Percent", "to": "Full.A"}, {"from_": "Full.ReturnValue", "to": "Pick.bPickA"},
         {"from_": "Pick.ReturnValue", "to": "Show.InOpacity"}],
        [{"node_ref": "Full", "pin_name": "B", "value": str(FULL)}, {"node_ref": "Pick", "pin_name": "A", "value": "0.0"},
         {"node_ref": "Pick", "pin_name": "B", "value": "1.0"}], True, False)
    print("graph:", result.errors, result.warnings)


def still():
    """The template flashes the bar white while the player runs (animation "Drain"). The bar already shows
    the meter going down, and the rest of the HUD does not move, so the animation is left unplayed."""
    for link in BS.get_connections(METER, "EventGraph"):
        if str(link.target_node_title).split("\n")[0] == "Play Animation" and link.target_pin_name == "execute":
            BS.disconnect_pin(METER, "EventGraph", link.source_node_id, link.source_pin_name)


def main():
    widgets()
    graph()
    still()
    result = BS.compile_blueprint(METER)
    print("UI_Horror compiles:", result.success, list(result.errors))
    EAL.save_asset(METER, only_if_is_dirty=False)


if __name__ == "__main__":
    main()
