"""Settings in the main menu and the pause menu: four volume sliders and mouse sensitivity, kept between runs.
Run inside the Unreal editor (PIE stopped):

    import runpy; runpy.run_path(".../Scripts/build_settings.py", run_name="__main__")

  - Core/BP_GriyaSettings: a SaveGame in its own slot ("Pengaturan"), so starting a new game or reaching an
    ending, which delete the progress save, never resets the player's settings;
  - WBP_Menu: the menu buttons move into a box "Buttons", a "Pengaturan" button joins them, and a panel
    "SettingsPanel" takes their place in the same column when it is pressed;
  - every change is heard at once (sound mix MIX_Griya, one class override per slider), applied to the
    player's look speed (BP_FirstPersonCharacter.LookScale) and saved.
The widget tree is only built once; the graph steps check for their own nodes before adding them.
"""
import unreal

BS = unreal.BlueprintService
WS = unreal.WidgetService
eal = unreal.EditorAssetLibrary
MENU = "/Game/GriyaSunyata/UI/WBP_Menu"
SAVE = "/Game/GriyaSunyata/Blueprints/Core/BP_GriyaSettings"
SAVE_CLASS = f"{SAVE}.BP_GriyaSettings_C"
LOOK_CLASS = "/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter.BP_FirstPersonCharacter_C"
MIX = "/Game/GriyaSunyata/Audio/MIX_Griya.MIX_Griya"
SLOT = "Pengaturan"
BUTTONS = ("BtnContinue", "BtnPrimary", "BtnRestart", "BtnMenu", "BtnQuit")
# key: (label shown, sound class or None for the mouse, slider min, slider max, step)
SETTINGS = {
    "Musik": ("Musik", "SC_Griya_Musik", 0.0, 1.5, 0.05),
    "Suasana": ("Suasana: hujan, hutan, rumah", "SC_Griya_Suasana", 0.0, 1.5, 0.05),
    "Narasi": ("Narasi dan radio", "SC_Griya_Suara", 0.0, 1.5, 0.05),
    "Efek": ("Efek", "SC_Griya_Efek", 0.0, 1.5, 0.05),
    "Mouse": ("Kecepatan arah pandang", None, 0.3, 2.0, 0.05),
}
FOOT_SETTINGS = "[Panah atas/bawah] memilih, [Panah kiri/kanan] mengubah nilai"
SUB_SETTINGS = "Pengaturan. Setiap perubahan langsung tersimpan."


def save_game():
    if not eal.does_asset_exist(SAVE):
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("parent_class", unreal.SaveGame)
        unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_GriyaSettings", "/Game/GriyaSunyata/Blueprints/Core", unreal.Blueprint, factory)
        for key in SETTINGS:
            BS.add_member_variable(SAVE, key, "float", "1.0", False, "", True)
    print("settings save:", BS.compile_blueprint(SAVE).success)


def _tree(name):
    return unreal.find_object(None, f"{MENU}.WBP_Menu:WidgetTree.{name}")


def widgets():
    if WS.widget_exists(MENU, "SettingsPanel"):
        print("widgets: already built")
        return
    WS.add_component(MENU, "VerticalBox", "Buttons", "Box", True, 3)
    for name in BUTTONS:
        WS.reparent_widget(MENU, name, "Buttons")
    WS.add_component(MENU, "Button", "BtnSettings", "Buttons", True, 4)
    WS.add_component(MENU, "TextBlock", "LblSettings", "BtnSettings", True, -1)
    WS.add_component(MENU, "VerticalBox", "SettingsPanel", "Box", True, -1)
    for key in SETTINGS:
        WS.add_component(MENU, "TextBlock", f"Lbl{key}", "SettingsPanel", True, -1)
        WS.add_component(MENU, "Slider", f"Sld{key}", "SettingsPanel", True, -1)
    WS.add_component(MENU, "Button", "BtnBack", "SettingsPanel", True, -1)
    WS.add_component(MENU, "TextBlock", "LblBack", "BtnBack", True, -1)
    BS.compile_blueprint(MENU)
    print("widgets: built")


def _font(size, face):
    """A separate copy of the menu's serif. Changing a font struct read from a widget writes back into that
    widget (it turned "Keluar" bold once), so fonts are copied through text."""
    font = unreal.SlateFontInfo()
    font.import_text(_tree("LblMenu").get_editor_property("font").export_text())
    font.size, font.typeface_font_name = size, face
    return font


def style():
    """Dress the new widgets like the ones the gate reports already measured: the same button style and sounds,
    the same serif labels, a brass slider handle on an ink bar."""
    unreal.load_asset(MENU)
    quit_button, quit_label = _tree("BtnQuit"), _tree("LblQuit")
    quit_label.set_editor_property("font", _font(22, "Regular"))
    # moving the buttons into "Buttons" gave them fresh slots: put back the layout of the measured menu (gate 003)
    for name in BUTTONS + ("BtnSettings", "BtnBack"):
        _tree(name).slot.set_editor_property("padding", unreal.Margin(0.0, 0.0, 0.0, 10.0))
        _tree(name).slot.set_editor_property("horizontal_alignment", unreal.HorizontalAlignment.H_ALIGN_LEFT)
    for button, label, text in (("BtnSettings", "LblSettings", "Pengaturan"), ("BtnBack", "LblBack", "Kembali")):
        b, l = _tree(button), _tree(label)
        for prop in ("widget_style", "background_color", "color_and_opacity"):
            b.set_editor_property(prop, quit_button.get_editor_property(prop))
        l.set_editor_property("font", _font(22, "Regular"))
        l.set_editor_property("color_and_opacity", quit_label.get_editor_property("color_and_opacity"))
        l.set_editor_property("text", unreal.Text(text))
        l.slot.set_editor_property("padding", quit_label.slot.get_editor_property("padding"))
        l.slot.set_editor_property("horizontal_alignment", quit_label.slot.get_editor_property("horizontal_alignment"))
        l.set_editor_property("min_desired_width", quit_label.get_editor_property("min_desired_width"))
    # brass handle #C9A24B on a paper-coloured bar #D9C9A3 at 60%: at 40% the bar measured 2.8:1 against the scrim,
    # under the 3:1 a control's outline needs; the handle measured 6.8:1
    brass, paper = unreal.LinearColor(0.584, 0.356, 0.069, 1.0), unreal.LinearColor(0.693, 0.584, 0.366, 0.6)
    for key, (text, _, low, high, step) in SETTINGS.items():
        label, slider = _tree(f"Lbl{key}"), _tree(f"Sld{key}")
        label.set_editor_property("font", _font(18, "Regular"))      # the size of the subtitle: these rows are read, not pressed
        label.set_editor_property("color_and_opacity", quit_label.get_editor_property("color_and_opacity"))
        label.set_editor_property("text", unreal.Text(text))
        row, value = _tree(f"Row{key}"), _tree(f"Val{key}")
        if row:
            row.slot.set_editor_property("padding", unreal.Margin(0.0, 14.0, 0.0, 2.0))
            label.slot.set_editor_property("padding", unreal.Margin(0.0, 0.0, 12.0, 0.0))
            fill = unreal.SlateChildSize()
            fill.set_editor_property("size_rule", unreal.SlateSizeRule.FILL)
            label.slot.set_editor_property("size", fill)
            value.set_editor_property("font", _font(18, "Bold"))
            value.set_editor_property("color_and_opacity", quit_label.get_editor_property("color_and_opacity"))
            value.set_editor_property("justification", unreal.TextJustify.RIGHT)
            value.set_editor_property("min_desired_width", 56.0)
            value.slot.set_editor_property("horizontal_alignment", unreal.HorizontalAlignment.H_ALIGN_RIGHT)
        else:
            label.slot.set_editor_property("padding", unreal.Margin(0.0, 14.0, 0.0, 2.0))
        for prop, value in (("min_value", low), ("max_value", high), ("step_size", step), ("value", 1.0), ("is_focusable", True),
                            ("slider_bar_color", paper), ("slider_handle_color", brass), ("mouse_uses_step", True),
                            ("requires_controller_lock", False)):     # left/right move the value at once (tested with real keys)
            slider.set_editor_property(prop, value)
        look = slider.get_editor_property("widget_style")
        look.set_editor_property("bar_thickness", 3.0)
        for state in ("normal_thumb_image", "hovered_thumb_image"):
            thumb = look.get_editor_property(state)
            size = unreal.DeprecateSlateVector2D()
            size.import_text("(X=10.000000,Y=22.000000)")
            thumb.set_editor_property("image_size", size)
            look.set_editor_property(state, thumb)
        slider.set_editor_property("widget_style", look)
        slider.slot.set_editor_property("padding", unreal.Margin(0.0, 0.0, 0.0, 4.0))
    _tree("BtnBack").slot.set_editor_property("padding", unreal.Margin(0.0, 26.0, 0.0, 10.0))
    _tree("SettingsPanel").set_editor_property("visibility", unreal.SlateVisibility.COLLAPSED)
    BS.compile_blueprint(MENU)
    eal.save_asset(MENU, only_if_is_dirty=False)
    print("style: done")


# ------------------------------------------------------------------ graph
def _fc(ref, cls, fn):
    return {"ref": ref, "type": "function_call", "params": {"class": cls, "function": fn}}


def _vg(ref, var):
    return {"ref": ref, "type": "variable_get", "params": {"variable": var}}


def _vs(ref, var):
    return {"ref": ref, "type": "variable_set", "params": {"variable": var}}


def _mg(ref, member):
    return {"ref": ref, "type": "member_get", "params": {"member": member, "class": SAVE_CLASS}}


def _ms(ref, member):
    return {"ref": ref, "type": "member_set", "params": {"member": member, "class": SAVE_CLASS}}


def _br(ref):
    return {"ref": ref, "type": "branch", "params": {}}


def _c(a, b):
    return {"from_": a, "to": b}


def _d(node, pin, value):
    return {"node_ref": node, "pin_name": pin, "value": value}


def _build(graph_name, nodes, links, defaults):
    result = BS.build_graph(MENU, graph_name, nodes, links, defaults, True, False)
    if result.errors or result.warnings:
        print("  build:", result.errors, result.warnings)


def _event(name):
    """The custom event `name`, made if missing. Returns its node id."""
    for node in BS.get_nodes_in_graph(MENU, "EventGraph"):
        if node.node_title.split("\n")[0] == name and node.node_type == "K2Node_CustomEvent":
            return node.node_id, False
    return BS.add_custom_event_node(MENU, "EventGraph", name, 0.0, 0.0), True


def _call(name):
    return {"ref": f"Call{name}", "type": "spawner_key", "params": {"key": f"FUNC WBP_Menu_C::{name}"}}


def graph():
    if any(n.node_title.split("\n")[0] == "ApplySettings" for n in BS.get_nodes_in_graph(MENU, "EventGraph")):
        print("graph: already built")
        return
    BS.add_member_variable(MENU, "Settings", "BP_GriyaSettings_C", "", False, "", False)
    BS.add_member_variable(MENU, "MixOn", "bool", "false", False, "", False)
    BS.add_member_variable(MENU, "FootSaved", "Text", "", False, "", False)
    apply_id, _ = _event("ApplySettings")
    load_id, _ = _event("LoadSettings")
    sync_id, _ = _event("SyncSliders")
    print("events compile:", BS.compile_blueprint(MENU).success)

    # ApplySettings: the mix (pushed once), one override per sound class, the look speed, the labels
    nodes = [_vg("On", "MixOn"), _br("B"), _fc("Push", "GameplayStatics", "PushSoundMixModifier"), _vs("SetOn", "MixOn"), _vg("S", "Settings")]
    links = [_c(f"{apply_id}.then", "B.execute"), _c("On.MixOn", "B.Condition"), _c("B.else", "Push.execute"), _c("Push.then", "SetOn.execute")]
    defaults = [_d("Push", "InSoundMixModifier", MIX), _d("SetOn", "MixOn", "true")]
    previous = None
    for key, (_, sound_class, _, _, _) in SETTINGS.items():
        if sound_class is None:
            continue
        nodes += [_mg(f"G{key}", key), _fc(f"O{key}", "GameplayStatics", "SetSoundMixClassOverride")]
        links += [_c("S.Settings", f"G{key}.self"), _c(f"G{key}.{key}", f"O{key}.Volume")]
        defaults += [_d(f"O{key}", "InSoundMixModifier", MIX), _d(f"O{key}", "InSoundClass", f"/Game/GriyaSunyata/Audio/{sound_class}.{sound_class}"),
                     _d(f"O{key}", "FadeInTime", "0.1"), _d(f"O{key}", "bApplyToChildren", "true")]
        if previous is None:
            links += [_c("B.then", f"O{key}.execute"), _c("SetOn.then", f"O{key}.execute")]
        else:
            links.append(_c(f"O{previous}.then", f"O{key}.execute"))
        previous = key
    nodes += [_fc("Pc", "GameplayStatics", "GetPlayerCharacter"), {"ref": "Look", "type": "cast", "params": {"target_class": LOOK_CLASS}},
              {"ref": "SetLook", "type": "member_set", "params": {"member": "LookScale", "class": LOOK_CLASS}}, _mg("GMouse", "Mouse")]
    links += [_c(f"O{previous}.then", "Look.execute"), _c("Pc.ReturnValue", "Look.Object"), _c("Look.then", "SetLook.execute"),
              _c("Look.AsBP First Person Character", "SetLook.self"), _c("S.Settings", "GMouse.self"), _c("GMouse.Mouse", "SetLook.LookScale")]
    after = ["SetLook.then", "Look.CastFailed"]
    for key, (text, _, _, _, _) in SETTINGS.items():
        nodes += [_mg(f"V{key}", key), _fc(f"P{key}", "KismetMathLibrary", "Multiply_DoubleDouble"), _fc(f"R{key}", "KismetMathLibrary", "Round"),
                  _fc(f"I{key}", "KismetStringLibrary", "Conv_IntToString"), _fc(f"A{key}", "KismetStringLibrary", "Concat_StrStr"),
                  _fc(f"Z{key}", "KismetStringLibrary", "Concat_StrStr"), _fc(f"T{key}", "KismetTextLibrary", "Conv_StringToText"),
                  _vg(f"L{key}", f"Lbl{key}"), _fc(f"X{key}", "TextBlock", "SetText")]
        links += [_c("S.Settings", f"V{key}.self"), _c(f"V{key}.{key}", f"P{key}.A"), _c(f"P{key}.ReturnValue", f"R{key}.A"),
                  _c(f"R{key}.ReturnValue", f"I{key}.InInt"), _c(f"I{key}.ReturnValue", f"A{key}.B"), _c(f"A{key}.ReturnValue", f"Z{key}.A"),
                  _c(f"Z{key}.ReturnValue", f"T{key}.InString"), _c(f"T{key}.ReturnValue", f"X{key}.InText"), _c(f"L{key}.Lbl{key}", f"X{key}.self")]
        links += [_c(a, f"X{key}.execute") for a in after]
        defaults += [_d(f"P{key}", "B", "100.0"), _d(f"A{key}", "A", f"{text}   "), _d(f"Z{key}", "B", "%")]
        after = [f"X{key}.then"]
    _build("EventGraph", nodes, links, defaults)

    # SyncSliders: the sliders show what is saved, then it is applied
    nodes, links, defaults, after = [_vg("S", "Settings"), _call("ApplySettings")], [], [], [f"{sync_id}.then"]
    for key in SETTINGS:
        nodes += [_mg(f"G{key}", key), _vg(f"W{key}", f"Sld{key}"), _fc(f"V{key}", "Slider", "SetValue")]
        links += [_c("S.Settings", f"G{key}.self"), _c(f"G{key}.{key}", f"V{key}.InValue"), _c(f"W{key}.Sld{key}", f"V{key}.self")]
        links += [_c(a, f"V{key}.execute") for a in after]
        after = [f"V{key}.then"]
    links += [_c(a, "CallApplySettings.execute") for a in after]
    _build("EventGraph", nodes, links, defaults)

    # LoadSettings: the saved settings, or fresh ones at their defaults
    nodes = [_fc("Has", "GameplayStatics", "DoesSaveGameExist"), _br("B"), _fc("Load", "GameplayStatics", "LoadGameFromSlot"),
             _fc("New", "GameplayStatics", "CreateSaveGameObject"), {"ref": "C1", "type": "cast", "params": {"target_class": SAVE_CLASS}},
             {"ref": "C2", "type": "cast", "params": {"target_class": SAVE_CLASS}}, _vs("Set1", "Settings"), _vs("Set2", "Settings"), _call("SyncSliders")]
    links = [_c(f"{load_id}.then", "Has.execute"), _c("Has.then", "B.execute"), _c("Has.ReturnValue", "B.Condition"),
             _c("B.then", "Load.execute"), _c("Load.then", "C1.execute"), _c("Load.ReturnValue", "C1.Object"), _c("C1.then", "Set1.execute"),
             _c("C1.AsBP Griya Settings", "Set1.Settings"), _c("C1.CastFailed", "New.execute"), _c("B.else", "New.execute"),
             _c("New.then", "C2.execute"), _c("New.ReturnValue", "C2.Object"), _c("C2.then", "Set2.execute"), _c("C2.AsBP Griya Settings", "Set2.Settings"),
             _c("Set1.then", "CallSyncSliders.execute"), _c("Set2.then", "CallSyncSliders.execute")]
    defaults = [_d("Has", "SlotName", SLOT), _d("Load", "SlotName", SLOT), _d("New", "SaveGameClass", SAVE_CLASS)]
    _build("EventGraph", nodes, links, defaults)

    # the menu loads them as soon as it exists (main menu and, in the game, the pause menu made at the start)
    _build("EventGraph", [{"ref": "Con", "type": "event", "params": {"event": "Construct"}}, _call("LoadSettings")],
           [_c("Con.then", "CallLoadSettings.execute")], [])

    # each slider: store, hear it at once, save
    for key in SETTINGS:
        ev = BS.create_component_bound_event(MENU, "EventGraph", f"Sld{key}", "OnValueChanged", 0.0, 0.0)
        _build("EventGraph", [_vg("S", "Settings"), _ms("Put", key), _call("ApplySettings"), _fc("Save", "GameplayStatics", "SaveGameToSlot")],
               [_c(f"{ev}.then", "Put.execute"), _c("S.Settings", "Put.self"), _c(f"{ev}.Value", f"Put.{key}"),
                _c("Put.then", "CallApplySettings.execute"), _c("CallApplySettings.then", "Save.execute"), _c("S.Settings", "Save.SaveGameObject")],
               [_d("Save", "SlotName", SLOT)])

    # open and close the panel in place of the buttons
    ev = BS.create_component_bound_event(MENU, "EventGraph", "BtnSettings", "OnClicked", 0.0, 0.0)
    _build("EventGraph", [_vg("Bx", "Buttons"), _fc("Hide", "Widget", "SetVisibility"), _vg("Pn", "SettingsPanel"), _fc("Show", "Widget", "SetVisibility"),
                          _vg("Ft", "FootHint"), _fc("Get", "TextBlock", "GetText"), _vs("Keep", "FootSaved"), _fc("Say", "TextBlock", "SetText"),
                          _vg("First", "SldMusik"), _fc("Focus", "Widget", "SetKeyboardFocus")],
           [_c(f"{ev}.then", "Hide.execute"), _c("Bx.Buttons", "Hide.self"), _c("Hide.then", "Show.execute"), _c("Pn.SettingsPanel", "Show.self"),
            _c("Show.then", "Keep.execute"), _c("Ft.FootHint", "Get.self"), _c("Get.ReturnValue", "Keep.FootSaved"), _c("Keep.then", "Say.execute"),
            _c("Ft.FootHint", "Say.self"), _c("Say.then", "Focus.execute"), _c("First.SldMusik", "Focus.self")],
           [_d("Hide", "InVisibility", "Collapsed"), _d("Show", "InVisibility", "Visible"), _d("Say", "InText", FOOT_SETTINGS)])
    ev = BS.create_component_bound_event(MENU, "EventGraph", "BtnBack", "OnClicked", 0.0, 0.0)
    _build("EventGraph", [_vg("Pn", "SettingsPanel"), _fc("Hide", "Widget", "SetVisibility"), _vg("Bx", "Buttons"), _fc("Show", "Widget", "SetVisibility"),
                          _vg("Ft", "FootHint"), _vg("Old", "FootSaved"), _fc("Say", "TextBlock", "SetText"), _vg("Btn", "BtnSettings"),
                          _fc("Focus", "Widget", "SetKeyboardFocus")],
           [_c(f"{ev}.then", "Hide.execute"), _c("Pn.SettingsPanel", "Hide.self"), _c("Hide.then", "Show.execute"), _c("Bx.Buttons", "Show.self"),
            _c("Show.then", "Say.execute"), _c("Ft.FootHint", "Say.self"), _c("Old.FootSaved", "Say.InText"), _c("Say.then", "Focus.execute"),
            _c("Btn.BtnSettings", "Focus.self")],
           [_d("Hide", "InVisibility", "Collapsed"), _d("Show", "InVisibility", "Visible")])
    # whenever the menu is set up again, it opens on its buttons, not on a settings panel left open
    setup = [n for n in BS.get_nodes_in_graph(MENU, "EventGraph") if n.node_title.split("\n")[0] == "Setup" and n.node_type == "K2Node_CustomEvent"][0].node_id
    first = [c.target_node_id for c in BS.get_connections(MENU, "EventGraph") if c.source_node_id == setup and c.source_pin_name == "then"][0]
    BS.disconnect_pin(MENU, "EventGraph", setup, "then")
    _build("EventGraph", [_vg("Pn", "SettingsPanel"), _fc("Hide", "Widget", "SetVisibility"), _vg("Bx", "Buttons"), _fc("Show", "Widget", "SetVisibility")],
           [_c(f"{setup}.then", "Hide.execute"), _c("Pn.SettingsPanel", "Hide.self"), _c("Hide.then", "Show.execute"), _c("Bx.Buttons", "Show.self"),
            _c("Show.then", f"{first}.execute")],
           [_d("Hide", "InVisibility", "Collapsed"), _d("Show", "InVisibility", "Visible")])
    result = BS.compile_blueprint(MENU)
    print("graph:", result.success, result.errors, result.warnings)


def heading():
    """While the panel is open the subtitle names it and says that changes keep themselves; Back restores it."""
    if any(v.variable_name == "SubSaved" for v in BS.list_variables(MENU)):
        print("heading: already wired")
        return
    BS.add_member_variable(MENU, "SubSaved", "Text", "", False, "", False)
    BS.compile_blueprint(MENU)
    for button, opening in (("BtnSettings", True), ("BtnBack", False)):
        event = [n for n in BS.get_nodes_in_graph(MENU, "EventGraph") if n.node_title.split("\n")[0] == f"On Clicked ({button})"][0].node_id
        after = [c.target_node_id for c in BS.get_connections(MENU, "EventGraph") if c.source_node_id == event and c.source_pin_name == "then"][0]
        BS.disconnect_pin(MENU, "EventGraph", event, "then")
        if opening:
            _build("EventGraph", [_vg("Sb", "Subtitle"), _fc("Get", "TextBlock", "GetText"), _vs("Keep", "SubSaved"), _fc("Say", "TextBlock", "SetText")],
                   [_c(f"{event}.then", "Keep.execute"), _c("Sb.Subtitle", "Get.self"), _c("Get.ReturnValue", "Keep.SubSaved"), _c("Keep.then", "Say.execute"),
                    _c("Sb.Subtitle", "Say.self"), _c("Say.then", f"{after}.execute")],
                   [_d("Say", "InText", SUB_SETTINGS)])
        else:
            _build("EventGraph", [_vg("Sb", "Subtitle"), _vg("Old", "SubSaved"), _fc("Say", "TextBlock", "SetText")],
                   [_c(f"{event}.then", "Say.execute"), _c("Sb.Subtitle", "Say.self"), _c("Old.SubSaved", "Say.InText"), _c("Say.then", f"{after}.execute")], [])
    result = BS.compile_blueprint(MENU)
    print("heading:", result.success, result.errors)


def rows():
    """Each setting on one line: its name on the left, its value in bold against the right edge of the slider."""
    if WS.widget_exists(MENU, "RowMusik"):
        print("rows: already built")
        return
    for i, key in enumerate(SETTINGS):
        WS.add_component(MENU, "HorizontalBox", f"Row{key}", "SettingsPanel", True, 2 * i)
        WS.reparent_widget(MENU, f"Lbl{key}", f"Row{key}")
        WS.add_component(MENU, "TextBlock", f"Val{key}", f"Row{key}", True, -1)
    BS.compile_blueprint(MENU)
    print("rows: built")


def value_text():
    """The graph wrote "Musik   50%" into the label; now the label keeps the name and Val<key> gets "50%"."""
    nodes = BS.get_nodes_in_graph(MENU, "EventGraph")
    links = BS.get_connections(MENU, "EventGraph")
    changed = 0
    for key, (text, _, _, _, _) in SETTINGS.items():
        for node in nodes:
            if node.node_title.split("\n")[0] != "Append":
                continue
            pin = [p for p in BS.get_node_pins(MENU, "EventGraph", node.node_id) if p.pin_name == "A"]
            if pin and str(pin[0].default_value).strip() == text:
                BS.set_node_pin_value(MENU, "EventGraph", node.node_id, "A", "")
                changed += 1
        for link in links:
            if link.source_node_title.split("\n")[0] == f"Get Lbl{key}" and link.target_node_title.split("\n")[0] == "SetText (Text)" and link.target_pin_name == "self":
                BS.delete_node(MENU, "EventGraph", link.source_node_id)
                _build("EventGraph", [_vg("V", f"Val{key}")], [_c(f"V.Val{key}", f"{link.target_node_id}.self")], [])
                changed += 1
    result = BS.compile_blueprint(MENU)
    print("value text:", changed, "changes,", result.success, result.errors)


IVORY = "(SpecifiedColor=(R=0.887900,G=0.791300,B=0.577600,A=1.000000),ColorUseRule=UseColor_Specified)"
BRASS = "(SpecifiedColor=(R=0.584100,G=0.361300,B=0.070400,A=1.000000),ColorUseRule=UseColor_Specified)"


def focus_marks():
    """Where the player is: the label of the control under the keyboard focus or the mouse turns brass, the
    rest stay ivory. The menu had no visible focus before (gate 003, R-32), sliders made that plain."""
    pairs = [(b, "Lbl" + b[3:]) for b in BUTTONS + ("BtnSettings", "BtnBack")] + [(f"Sld{k}", f"Lbl{k}") for k in SETTINGS]
    existing = BS.get_nodes_in_graph(MENU, "EventGraph")
    if any("Has Keyboard Focus" in n.node_title for n in existing):
        print("focus marks: already wired")
        return
    ticks = [n.node_id for n in existing if n.node_title.split("\n")[0] == "Event Tick"]
    nodes, links, defaults = ([] if ticks else [{"ref": "Tick", "type": "event", "params": {"event": "Tick"}}]), [], []
    after = [f"{ticks[0]}.then" if ticks else "Tick.then"]
    for i, (control, label) in enumerate(pairs):
        nodes += [_vg(f"C{i}", control), _vg(f"L{i}", label), _fc(f"F{i}", "Widget", "HasKeyboardFocus"), _fc(f"H{i}", "Widget", "IsHovered"),
                  _fc(f"O{i}", "KismetMathLibrary", "BooleanOR"), _br(f"B{i}"), _fc(f"On{i}", "TextBlock", "SetColorAndOpacity"),
                  _fc(f"Off{i}", "TextBlock", "SetColorAndOpacity")]
        links += [_c(f"C{i}.{control}", f"F{i}.self"), _c(f"C{i}.{control}", f"H{i}.self"), _c(f"F{i}.ReturnValue", f"O{i}.A"), _c(f"H{i}.ReturnValue", f"O{i}.B"),
                  _c(f"O{i}.ReturnValue", f"B{i}.Condition"), _c(f"B{i}.then", f"On{i}.execute"), _c(f"B{i}.else", f"Off{i}.execute"),
                  _c(f"L{i}.{label}", f"On{i}.self"), _c(f"L{i}.{label}", f"Off{i}.self")]
        links += [_c(a, f"B{i}.execute") for a in after]
        defaults += [_d(f"On{i}", "InColorAndOpacity", BRASS), _d(f"Off{i}", "InColorAndOpacity", IVORY)]
        after = [f"On{i}.then", f"Off{i}.then"]
    _build("EventGraph", nodes, links, defaults)
    result = BS.compile_blueprint(MENU)
    print("focus marks:", result.success, result.errors, result.warnings)


def main():
    save_game()
    widgets()
    rows()
    style()
    graph()
    heading()
    value_text()
    focus_marks()
    eal.save_asset(MENU, only_if_is_dirty=False)


if __name__ == "__main__":
    main()
