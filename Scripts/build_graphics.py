"""The "Grafis" row of the settings menu, and the first-launch choice of a graphics level. Run inside the Unreal
editor (PIE stopped), after build_settings.py:

    import runpy; runpy.run_path(".../Scripts/build_graphics.py", run_name="__main__")

  - Core/BP_GriyaSettings gets "Grafis": -1 until a level is chosen, then 0 Rendah, 1 Sedang, 2 Tinggi, 3 Ultra.
    What each level does is in Config/DefaultScalability.ini.
  - WBP_Menu: a row like the others (name left, value bold on the right, a slider with four stops).
    ApplyGraphics sets the engine's overall scalability level, applies it and saves it in GameUserSettings.
  - First launch (Grafis below 0): the game starts at Rendah and measures its own frame rate in the main menu,
    whose view of the house, the forest and the rain is the heaviest in the game. It moves up one level while
    there is clear room above 60 FPS, and steps back if a level does not hold 58. Every level that held is saved
    at once, so leaving the menu early keeps the last one that did.
    Unreal's own hardware benchmark is not used: it hung the editor on this project's Linux laptop.
The widget tree and each graph are only built once.
"""
import os
import runpy

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
S = runpy.run_path(os.path.join(HERE, "build_settings.py"), run_name="lib")
BS, WS, eal = S["BS"], S["WS"], S["eal"]
MENU, SAVE, SLOT = S["MENU"], S["SAVE"], S["SLOT"]
_fc, _vg, _vs, _mg, _ms, _br, _c, _d, _build, _event, _call, _tree, _font = (
    S[k] for k in ("_fc", "_vg", "_vs", "_mg", "_ms", "_br", "_c", "_d", "_build", "_event", "_call", "_tree", "_font"))

KEY, LABEL = "Grafis", "Grafis"
LEVELS = ("Rendah", "Sedang", "Tinggi", "Ultra")
SETTLE, MEASURE = 2.0, 1.5          # seconds: let a new level settle (Lumen builds its cache), then count frames
HOLD = 58.0                         # a level is kept if it holds this many frames per second
# frames per second a level must reach before the next one is tried: Sedang costs about 1.5 times Rendah,
# Tinggi 1.4 times Sedang, Ultra more than twice Tinggi (measured, see DefaultScalability.ini)
ROOM = (90.0, 85.0, 130.0)


def save_var():
    if not any(v.variable_name == KEY for v in BS.list_variables(SAVE)):
        BS.add_member_variable(SAVE, KEY, "float", "-1.0", False, "", True)
    print("settings save:", BS.compile_blueprint(SAVE).success)


def widgets():
    if WS.widget_exists(MENU, f"Sld{KEY}"):
        print("widgets: already built")
        return
    order = [str(w.widget_name) for w in WS.list_components(MENU) if str(w.parent_widget) == "SettingsPanel"]
    at = order.index("BtnBack")                       # the row goes last, above "Kembali"
    WS.add_component(MENU, "HorizontalBox", f"Row{KEY}", "SettingsPanel", True, at)
    WS.add_component(MENU, "TextBlock", f"Lbl{KEY}", f"Row{KEY}", True, -1)
    WS.add_component(MENU, "TextBlock", f"Val{KEY}", f"Row{KEY}", True, -1)
    WS.add_component(MENU, "Slider", f"Sld{KEY}", "SettingsPanel", True, at + 1)
    BS.compile_blueprint(MENU)
    print("widgets: built")


def style():
    """The look of the row above it ("Kecepatan arah pandang"), copied as text so nothing writes back into it."""
    unreal.load_asset(MENU)
    def copy(target, source, prop):
        WS.set_property(MENU, target, prop, WS.get_property(MENU, source, prop))
    for prop in ("Font", "ColorAndOpacity", "Slot.Padding", "Slot.Size"):
        copy(f"Lbl{KEY}", "LblMouse", prop)
    for prop in ("Font", "ColorAndOpacity", "Justification", "Slot.HorizontalAlignment"):
        copy(f"Val{KEY}", "ValMouse", prop)
    copy(f"Row{KEY}", "RowMouse", "Slot.Padding")
    for prop in ("WidgetStyle", "SliderBarColor", "SliderHandleColor", "Slot.Padding"):
        copy(f"Sld{KEY}", "SldMouse", prop)
    label, value, slider = _tree(f"Lbl{KEY}"), _tree(f"Val{KEY}"), _tree(f"Sld{KEY}")
    label.set_editor_property("text", unreal.Text(LABEL))
    value.set_editor_property("text", unreal.Text(LEVELS[0]))
    value.set_editor_property("min_desired_width", 84.0)             # the widest name, "Sedang", in bold 18
    for prop, v in (("min_value", 0.0), ("max_value", float(len(LEVELS) - 1)), ("step_size", 1.0), ("value", 0.0),
                    ("is_focusable", True), ("mouse_uses_step", True), ("requires_controller_lock", False)):
        slider.set_editor_property(prop, v)
    BS.compile_blueprint(MENU)
    print("style: done")


def _name_nodes(prefix, level_pin):
    """Nodes that turn an int level into its name. Returns (nodes, links, defaults, pin with the string)."""
    n = [_fc(f"{prefix}L1", "KismetMathLibrary", "Less_IntInt"), _fc(f"{prefix}L2", "KismetMathLibrary", "Less_IntInt"),
         _fc(f"{prefix}L3", "KismetMathLibrary", "Less_IntInt"), _fc(f"{prefix}Lo", "KismetMathLibrary", "SelectString"),
         _fc(f"{prefix}Hi", "KismetMathLibrary", "SelectString"), _fc(f"{prefix}Pick", "KismetMathLibrary", "SelectString")]
    l = [_c(level_pin, f"{prefix}L1.A"), _c(level_pin, f"{prefix}L2.A"), _c(level_pin, f"{prefix}L3.A"),
         _c(f"{prefix}L1.ReturnValue", f"{prefix}Lo.bPickA"), _c(f"{prefix}L3.ReturnValue", f"{prefix}Hi.bPickA"),
         _c(f"{prefix}L2.ReturnValue", f"{prefix}Pick.bPickA"), _c(f"{prefix}Lo.ReturnValue", f"{prefix}Pick.A"),
         _c(f"{prefix}Hi.ReturnValue", f"{prefix}Pick.B")]
    d = [_d(f"{prefix}L1", "B", "1"), _d(f"{prefix}L2", "B", "2"), _d(f"{prefix}L3", "B", "3"),
         _d(f"{prefix}Lo", "A", LEVELS[0]), _d(f"{prefix}Lo", "B", LEVELS[1]), _d(f"{prefix}Hi", "A", LEVELS[2]), _d(f"{prefix}Hi", "B", LEVELS[3])]
    return n, l, d, f"{prefix}Pick.ReturnValue"


def graph():
    if any(n.node_title.split("\n")[0] == "ApplyGraphics" for n in BS.get_nodes_in_graph(MENU, "EventGraph")):
        print("graph: already built")
        return
    for name, kind, default in (("DetectLevel", "int", "0"), ("DetectOn", "bool", "false"), ("DetectFrames", "float", "0.0"),
                                ("DetectTime", "float", "0.0"), ("DetectFps", "float", "0.0")):
        BS.add_member_variable(MENU, name, kind, default, False, "", False)
    apply_id, _ = _event("ApplyGraphics")
    sync_id, _ = _event("SyncGraphics")
    try_id, _ = _event("TryGraphics")
    print("events compile:", BS.compile_blueprint(MENU).success)

    # ApplyGraphics: the saved level becomes the engine's overall level, and the row shows its name
    nodes = [_vg("S", "Settings"), _mg("G", KEY), _fc("R", "KismetMathLibrary", "Round"), _fc("Gus", "GameUserSettings", "GetGameUserSettings"),
             _fc("Set", "GameUserSettings", "SetOverallScalabilityLevel"), _fc("Apply", "GameUserSettings", "ApplyNonResolutionSettings"),
             _fc("Keep", "GameUserSettings", "SaveSettings"), _fc("T", "KismetTextLibrary", "Conv_StringToText"),
             _vg("V", f"Val{KEY}"), _fc("Say", "TextBlock", "SetText")]
    links = [_c("S.Settings", "G.self"), _c(f"G.{KEY}", "R.A"), _c(f"{apply_id}.then", "Gus.execute"), _c("Gus.then", "Set.execute"), _c("Gus.ReturnValue", "Set.self"),
             _c("R.ReturnValue", "Set.Value"), _c("Set.then", "Apply.execute"), _c("Gus.ReturnValue", "Apply.self"),
             _c("Apply.then", "Keep.execute"), _c("Gus.ReturnValue", "Keep.self"), _c("Keep.then", "Say.execute"),
             _c("V.Val" + KEY, "Say.self"), _c("T.ReturnValue", "Say.InText")]
    n, l, d, name_pin = _name_nodes("N", "R.ReturnValue")
    _build("EventGraph", nodes + n, links + l + [_c(name_pin, "T.InString")], d)

    # the slider: the player's own choice ends any measuring, is applied and saved
    ev = BS.create_component_bound_event(MENU, "EventGraph", f"Sld{KEY}", "OnValueChanged", 0.0, 0.0)
    _build("EventGraph",
           [_vs("Stop", "DetectOn"), _vg("S", "Settings"), _fc("R", "KismetMathLibrary", "Round"), _fc("F", "KismetMathLibrary", "Conv_IntToDouble"),
            _ms("Put", KEY), _call("ApplyGraphics"), _fc("Save", "GameplayStatics", "SaveGameToSlot")],
           [_c(f"{ev}.then", "Stop.execute"), _c("Stop.then", "Put.execute"), _c(f"{ev}.Value", "R.A"), _c("R.ReturnValue", "F.InInt"),
            _c("F.ReturnValue", f"Put.{KEY}"), _c("S.Settings", "Put.self"), _c("Put.then", "CallApplyGraphics.execute"),
            _c("CallApplyGraphics.then", "Save.execute"), _c("S.Settings", "Save.SaveGameObject")],
           [_d("Stop", "DetectOn", "false"), _d("Save", "SlotName", SLOT)])

    # SyncGraphics, after the settings are loaded: show and apply the saved level, or start measuring from Rendah
    _build("EventGraph",
           [_vg("S", "Settings"), _mg("G", KEY), _fc("Unset", "KismetMathLibrary", "Less_DoubleDouble"), _br("B"),
            _vg("W", f"Sld{KEY}"), _fc("Show", "Slider", "SetValue"), _call("ApplyGraphics"),
            _ms("Zero", KEY), _fc("Save", "GameplayStatics", "SaveGameToSlot"), _vs("Lvl", "DetectLevel"), _vs("On", "DetectOn"), _call("TryGraphics")],
           [_c(f"{sync_id}.then", "B.execute"), _c("S.Settings", "G.self"), _c(f"G.{KEY}", "Unset.A"), _c("Unset.ReturnValue", "B.Condition"),
            _c("B.else", "Show.execute"), _c("W.Sld" + KEY, "Show.self"), _c(f"G.{KEY}", "Show.InValue"), _c("Show.then", "CallApplyGraphics.execute"),
            _c("B.then", "Zero.execute"), _c("S.Settings", "Zero.self"), _c("Zero.then", "Save.execute"), _c("S.Settings", "Save.SaveGameObject"),
            _c("Save.then", "Lvl.execute"), _c("Lvl.then", "On.execute"), _c("On.then", "CallTryGraphics.execute")],
           [_d("Unset", "B", "0.0"), _d("Zero", KEY, "0.0"), _d("Save", "SlotName", SLOT), _d("Lvl", "DetectLevel", "0"), _d("On", "DetectOn", "true")])

    # TryGraphics: apply DetectLevel, wait, count frames; keep it if it holds, go on if there is room
    nodes = [_vg("Lv", "DetectLevel"), _fc("LvF", "KismetMathLibrary", "Conv_IntToDouble"), _vg("W", f"Sld{KEY}"), _fc("Show", "Slider", "SetValue"),
             _fc("Gus", "GameUserSettings", "GetGameUserSettings"), _fc("Set", "GameUserSettings", "SetOverallScalabilityLevel"),
             _fc("Apply", "GameUserSettings", "ApplyNonResolutionSettings"), _fc("Wait1", "KismetSystemLibrary", "Delay"),
             _fc("Fc1", "KismetSystemLibrary", "GetFrameCount"), _fc("Fd1", "KismetMathLibrary", "Conv_Int64ToDouble"), _vs("SetF", "DetectFrames"),
             _fc("Rt1", "GameplayStatics", "GetRealTimeSeconds"), _vs("SetT", "DetectTime"), _fc("Wait2", "KismetSystemLibrary", "Delay"),
             _fc("Fc2", "KismetSystemLibrary", "GetFrameCount"), _fc("Fd2", "KismetMathLibrary", "Conv_Int64ToDouble"), _vg("F0", "DetectFrames"),
             _fc("Rt2", "GameplayStatics", "GetRealTimeSeconds"), _vg("T0", "DetectTime"), _fc("Df", "KismetMathLibrary", "Subtract_DoubleDouble"),
             _fc("Dt", "KismetMathLibrary", "Subtract_DoubleDouble"), _fc("Div", "KismetMathLibrary", "Divide_DoubleDouble"), _vs("SetFps", "DetectFps"),
             _vg("On", "DetectOn"), _br("StillOn"), _vg("Fps", "DetectFps"),
             _fc("IsLow", "KismetMathLibrary", "Less_IntInt"), _fc("Holds", "KismetMathLibrary", "GreaterEqual_DoubleDouble"),
             _fc("Ok", "KismetMathLibrary", "BooleanOR"), _br("Keep"),
             # kept: save it as the player's level
             _vg("S", "Settings"), _ms("Put", KEY), {"ref": "CallApplyA", "type": "spawner_key", "params": {"key": "FUNC WBP_Menu_C::ApplyGraphics"}},
             _fc("Save", "GameplayStatics", "SaveGameToSlot"),
             # is there room for the next one?
             _fc("Top", "KismetMathLibrary", "Less_IntInt"), _fc("U1", "KismetMathLibrary", "Less_IntInt"), _fc("U2", "KismetMathLibrary", "Less_IntInt"),
             _fc("NeedHi", "KismetMathLibrary", "SelectFloat"), _fc("Need", "KismetMathLibrary", "SelectFloat"),
             _fc("Room", "KismetMathLibrary", "GreaterEqual_DoubleDouble"), _fc("Go", "KismetMathLibrary", "BooleanAND"), _br("More"),
             _fc("Next", "KismetMathLibrary", "Add_IntInt"), _vs("SetLv", "DetectLevel"), _call("TryGraphics"), _vs("Done", "DetectOn"),
             # not kept: back to the level that is saved
             _mg("Saved", KEY), _fc("Back", "Slider", "SetValue"), {"ref": "CallApplyB", "type": "spawner_key", "params": {"key": "FUNC WBP_Menu_C::ApplyGraphics"}},
             _vs("Done2", "DetectOn")]
    links = [_c(f"{try_id}.then", "Show.execute"), _c("W.Sld" + KEY, "Show.self"), _c("Lv.DetectLevel", "LvF.InInt"), _c("LvF.ReturnValue", "Show.InValue"),
             _c("Show.then", "Gus.execute"), _c("Gus.then", "Set.execute"), _c("Gus.ReturnValue", "Set.self"), _c("Lv.DetectLevel", "Set.Value"), _c("Set.then", "Apply.execute"),
             _c("Gus.ReturnValue", "Apply.self"), _c("Apply.then", "Wait1.execute"),
             _c("Wait1.then", "SetF.execute"), _c("Fc1.ReturnValue", "Fd1.InInt"), _c("Fd1.ReturnValue", "SetF.DetectFrames"),
             _c("SetF.then", "SetT.execute"), _c("Rt1.ReturnValue", "SetT.DetectTime"), _c("SetT.then", "Wait2.execute"),
             _c("Wait2.then", "SetFps.execute"), _c("Fc2.ReturnValue", "Fd2.InInt"), _c("Fd2.ReturnValue", "Df.A"), _c("F0.DetectFrames", "Df.B"),
             _c("Rt2.ReturnValue", "Dt.A"), _c("T0.DetectTime", "Dt.B"), _c("Df.ReturnValue", "Div.A"), _c("Dt.ReturnValue", "Div.B"),
             _c("Div.ReturnValue", "SetFps.DetectFps"),
             _c("SetFps.then", "StillOn.execute"), _c("On.DetectOn", "StillOn.Condition"), _c("StillOn.then", "Keep.execute"),
             _c("Lv.DetectLevel", "IsLow.A"), _c("Fps.DetectFps", "Holds.A"), _c("IsLow.ReturnValue", "Ok.A"), _c("Holds.ReturnValue", "Ok.B"),
             _c("Ok.ReturnValue", "Keep.Condition"),
             _c("Keep.then", "Put.execute"), _c("S.Settings", "Put.self"), _c("LvF.ReturnValue", f"Put.{KEY}"), _c("Put.then", "CallApplyA.execute"),
             _c("CallApplyA.then", "Save.execute"), _c("S.Settings", "Save.SaveGameObject"), _c("Save.then", "More.execute"),
             _c("Lv.DetectLevel", "Top.A"), _c("Lv.DetectLevel", "U1.A"), _c("Lv.DetectLevel", "U2.A"),
             _c("U2.ReturnValue", "NeedHi.bPickA"), _c("U1.ReturnValue", "Need.bPickA"), _c("NeedHi.ReturnValue", "Need.B"),
             _c("Fps.DetectFps", "Room.A"), _c("Need.ReturnValue", "Room.B"), _c("Top.ReturnValue", "Go.A"), _c("Room.ReturnValue", "Go.B"),
             _c("Go.ReturnValue", "More.Condition"),
             _c("More.then", "SetLv.execute"), _c("Lv.DetectLevel", "Next.A"), _c("Next.ReturnValue", "SetLv.DetectLevel"),
             _c("SetLv.then", "CallTryGraphics.execute"), _c("More.else", "Done.execute"),
             _c("Keep.else", "Back.execute"), _c("W.Sld" + KEY, "Back.self"), _c("S.Settings", "Saved.self"), _c(f"Saved.{KEY}", "Back.InValue"),
             _c("Back.then", "CallApplyB.execute"), _c("CallApplyB.then", "Done2.execute")]
    defaults = [_d("Wait1", "Duration", str(SETTLE)), _d("Wait2", "Duration", str(MEASURE)), _d("IsLow", "B", "1"), _d("Holds", "B", str(HOLD)),
                _d("Save", "SlotName", SLOT), _d("Top", "B", str(len(LEVELS) - 1)), _d("U1", "B", "1"), _d("U2", "B", "2"),
                _d("Need", "A", str(ROOM[0])), _d("NeedHi", "A", str(ROOM[1])), _d("NeedHi", "B", str(ROOM[2])),
                _d("Next", "B", "1"), _d("Done", "DetectOn", "false"), _d("Done2", "DetectOn", "false")]
    _build("EventGraph", nodes, links, defaults)

    # Construct loads the settings; the graphics level follows
    links = BS.get_connections(MENU, "EventGraph")
    load_call = [c.target_node_id for c in links if c.source_node_title.split("\n")[0] == "Event Construct" and c.source_pin_name == "then"][0]
    after = [c.target_node_id for c in links if c.source_node_id == load_call and c.source_pin_name == "then"]
    BS.disconnect_pin(MENU, "EventGraph", load_call, "then")
    _build("EventGraph", [_call("SyncGraphics")],
           [_c(f"{load_call}.then", "CallSyncGraphics.execute")] + [_c("CallSyncGraphics.then", f"{a}.execute") for a in after], [])
    result = BS.compile_blueprint(MENU)
    print("graph:", result.success, list(result.errors), list(result.warnings))


def anti_aliasing():
    """TAA for Rendah and Sedang, TSR for Tinggi and Ultra, by console command right after a level is applied.
    r.AntiAliasingMethod is a project setting, which a scalability group cannot override."""
    nodes, links = BS.get_nodes_in_graph(MENU, "EventGraph"), BS.get_connections(MENU, "EventGraph")
    title = lambda t: t.split("\n")[0]
    if any(title(n.node_title) == "Execute Console Command" for n in nodes):
        print("anti-aliasing: already wired")
        return
    for applied in [n for n in nodes if title(n.node_title) == "Apply Non Resolution Settings"]:
        after = [c for c in links if c.source_node_id == applied.node_id and c.source_pin_name == "then"][0]
        setter = [c.source_node_id for c in links if c.target_node_id == applied.node_id and c.target_pin_name == "execute"][0]
        level = [c for c in links if c.target_node_id == setter and c.target_pin_name == "Value"][0]
        BS.disconnect_pin(MENU, "EventGraph", applied.node_id, "then")
        _build("EventGraph",
               [_fc("Low", "KismetMathLibrary", "Less_IntInt"), _fc("Pick", "KismetMathLibrary", "SelectString"),
                _fc("Run", "KismetSystemLibrary", "ExecuteConsoleCommand")],
               [_c(f"{level.source_node_id}.{level.source_pin_name}", "Low.A"), _c("Low.ReturnValue", "Pick.bPickA"), _c("Pick.ReturnValue", "Run.Command"),
                _c(f"{applied.node_id}.then", "Run.execute"), _c("Run.then", f"{after.target_node_id}.{after.target_pin_name}")],
               [_d("Low", "B", "2"), _d("Pick", "A", "r.AntiAliasingMethod 2"), _d("Pick", "B", "r.AntiAliasingMethod 4")])
    result = BS.compile_blueprint(MENU)
    print("anti-aliasing:", result.success, list(result.errors))


def log_measurement():
    """Each measurement goes to the log ("Grafis 0: 57.3"), in Development builds and in `-game` runs. A shipping
    build drops Print String, so players never see it; it is how the levels were measured outside the editor."""
    nodes, links = BS.get_nodes_in_graph(MENU, "EventGraph"), BS.get_connections(MENU, "EventGraph")
    title = lambda t: t.split("\n")[0]
    if any(title(n.node_title) == "Print String" for n in nodes):
        print("log: already wired")
        return
    set_fps = [n.node_id for n in nodes if title(n.node_title) == "Set DetectFps" or (title(n.node_title) == "Set" and "DetectFps" in list(n.pin_names))][0]
    after = [c for c in links if c.source_node_id == set_fps and c.source_pin_name == "then"][0]
    BS.disconnect_pin(MENU, "EventGraph", set_fps, "then")
    _build("EventGraph",
           [_vg("Lv", "DetectLevel"), _vg("Fps", "DetectFps"), _fc("A", "KismetStringLibrary", "Conv_IntToString"),
            _fc("B", "KismetStringLibrary", "Conv_DoubleToString"), _fc("J1", "KismetStringLibrary", "Concat_StrStr"),
            _fc("J2", "KismetStringLibrary", "Concat_StrStr"), _fc("J3", "KismetStringLibrary", "Concat_StrStr"), _fc("Say", "KismetSystemLibrary", "PrintString")],
           [_c("Lv.DetectLevel", "A.InInt"), _c("Fps.DetectFps", "B.InDouble"), _c("A.ReturnValue", "J1.B"), _c("J1.ReturnValue", "J2.A"),
            _c("J2.ReturnValue", "J3.A"), _c("B.ReturnValue", "J3.B"), _c("J3.ReturnValue", "Say.InString"),
            _c(f"{set_fps}.then", "Say.execute"), _c("Say.then", f"{after.target_node_id}.{after.target_pin_name}")],
           [_d("J1", "A", "Grafis "), _d("J2", "B", ": "), _d("Say", "bPrintToScreen", "false"), _d("Say", "bPrintToLog", "true")])
    result = BS.compile_blueprint(MENU)
    print("log:", result.success, list(result.errors))


def focus_mark():
    """The row's name turns brass while its slider has the keyboard focus or the mouse, like the other rows."""
    links = BS.get_connections(MENU, "EventGraph")
    if any(c.source_pin_name == f"Sld{KEY}" and c.target_node_title.split("\n")[0] == "Has Keyboard Focus" for c in links):
        print("focus mark: already wired")
        return
    out = {c.source_node_id for c in links if c.source_pin_name == "then"}
    tail = [n.node_id for n in BS.get_nodes_in_graph(MENU, "EventGraph")
            if n.node_title.split("\n")[0] == "Set Color and Opacity" and n.node_id not in out]
    if len(tail) != 2:
        print("focus mark: expected the two ends of the Tick chain, found", len(tail))
        return
    control, label = f"Sld{KEY}", f"Lbl{KEY}"
    _build("EventGraph",
           [_vg("C", control), _vg("L", label), _fc("F", "Widget", "HasKeyboardFocus"), _fc("H", "Widget", "IsHovered"),
            _fc("O", "KismetMathLibrary", "BooleanOR"), _br("B"), _fc("On", "TextBlock", "SetColorAndOpacity"), _fc("Off", "TextBlock", "SetColorAndOpacity")],
           [_c(f"C.{control}", "F.self"), _c(f"C.{control}", "H.self"), _c("F.ReturnValue", "O.A"), _c("H.ReturnValue", "O.B"),
            _c("O.ReturnValue", "B.Condition"), _c("B.then", "On.execute"), _c("B.else", "Off.execute"), _c(f"L.{label}", "On.self"),
            _c(f"L.{label}", "Off.self")] + [_c(f"{t}.then", "B.execute") for t in tail],
           [_d("On", "InColorAndOpacity", S["BRASS"]), _d("Off", "InColorAndOpacity", S["IVORY"])])
    result = BS.compile_blueprint(MENU)
    print("focus mark:", result.success, list(result.errors))


def main():
    save_var()
    widgets()
    style()
    graph()
    anti_aliasing()
    log_measurement()
    focus_mark()
    eal.save_asset(SAVE, only_if_is_dirty=False)
    eal.save_asset(MENU, only_if_is_dirty=False)


if __name__ == "__main__":
    main()
