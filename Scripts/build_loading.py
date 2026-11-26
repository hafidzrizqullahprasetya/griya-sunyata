"""The loading film: while "Mulai", "Lanjutkan" or "Ulangi dari awal" loads the game, the menu shows five slow
camera moves through the house (cameras SHOT_<n>a/b placed by build_graybox.build_shots in both levels), letterboxed,
each with one line of caption, cut through black. Space, Enter or a click skips to the plain loading panel.
Returning to the main menu keeps the plain panel. Run inside the Unreal editor (PIE stopped):

    import runpy; runpy.run_path(".../Scripts/build_loading.py", run_name="__main__")
"""
import unreal

BS = unreal.BlueprintService
WS = unreal.WidgetService
MENU = "/Game/GriyaSunyata/UI/WBP_Menu"
GAME_LEVEL = "Lvl_GriyaSunyata"
CAPTIONS = (
    "Griya Sunyata, rumah Indis di tengah hutan. Ditinggalkan sejak 1988.",
    "Kamar utama. Lampu minyaknya menyala, entah oleh siapa.",
    "Koper tua dengan gembok empat angka.",
    "Keluarga Purbasari. Mata mereka sudah lama dicoret.",
    "Jam bandul berhenti tiga menit sebelum tengah malam.",
)
SKIP_TEXT = "[Spasi] atau klik untuk melewati"
HOLD, FADE_IN, FADE_OUT, MOVE = 2.7, 0.6, 0.45, 3.4
BAR = 104.0


def _tree(name):
    return unreal.find_object(None, f"{MENU}.WBP_Menu:WidgetTree.{name}")


def _font(size, face="Regular"):
    font = unreal.SlateFontInfo()
    font.import_text(_tree("LblMenu").get_editor_property("font").export_text())
    font.size, font.typeface_font_name = size, face
    return font


def _place(name, anchor_min, anchor_max, offsets, alignment=(0.0, 0.0), auto=False):
    slot = _tree(name).slot
    anchors = unreal.Anchors()
    anchors.import_text(f"(Minimum=(X={anchor_min[0]},Y={anchor_min[1]}),Maximum=(X={anchor_max[0]},Y={anchor_max[1]}))")
    slot.set_anchors(anchors)
    slot.set_offsets(unreal.Margin(*offsets))
    slot.set_alignment(unreal.Vector2D(*alignment))
    slot.set_auto_size(auto)


def widgets():
    if not WS.widget_exists(MENU, "BarTop"):
        for kind, name in (("Image", "BarTop"), ("Image", "BarBottom"), ("TextBlock", "ShotCaption"), ("TextBlock", "SkipHint"), ("Button", "BtnSkip")):
            WS.add_component(MENU, kind, name, "MenuRoot", True, -1)
        BS.compile_blueprint(MENU)
    unreal.load_asset(MENU)
    black = unreal.LinearColor(0.0, 0.0, 0.0, 1.0)
    for name in ("BarTop", "BarBottom"):
        _tree(name).set_editor_property("color_and_opacity", black)
    _place("BarTop", (0, 0), (1, 0), (0, 0, 0, BAR))
    _place("BarBottom", (0, 1), (1, 1), (0, -BAR, 0, BAR))
    ivory = _tree("LblMenu").get_editor_property("color_and_opacity")
    caption, skip = _tree("ShotCaption"), _tree("SkipHint")
    caption.set_editor_property("font", _font(22))
    caption.set_editor_property("color_and_opacity", ivory)
    _place("ShotCaption", (0, 1), (0, 1), (124, -BAR / 2, 0, 0), (0.0, 0.5), True)
    skip.set_editor_property("font", _font(14))
    skip.set_editor_property("color_and_opacity", ivory)
    skip.set_editor_property("text", unreal.Text(SKIP_TEXT))
    _place("SkipHint", (1, 1), (1, 1), (-124, -BAR / 2, 0, 0), (1.0, 0.5), True)
    # an invisible button over the whole screen: it takes the keyboard focus, so Space or Enter press it, and a click does too
    button = _tree("BtnSkip")
    button.set_editor_property("background_color", unreal.LinearColor(0.0, 0.0, 0.0, 0.0))
    _place("BtnSkip", (0, 0), (1, 1), (0, 0, 0, 0))
    for name in ("BarTop", "BarBottom", "ShotCaption", "SkipHint", "BtnSkip"):
        _tree(name).set_editor_property("visibility", unreal.SlateVisibility.COLLAPSED)
    BS.compile_blueprint(MENU)
    unreal.EditorAssetLibrary.save_asset(MENU, only_if_is_dirty=False)
    print("widgets: done")


# ------------------------------------------------------------------ graph
def _fc(ref, cls, fn):
    return {"ref": ref, "type": "function_call", "params": {"class": cls, "function": fn}}


def _vg(ref, var):
    return {"ref": ref, "type": "variable_get", "params": {"variable": var}}


def _vs(ref, var):
    return {"ref": ref, "type": "variable_set", "params": {"variable": var}}


def _br(ref):
    return {"ref": ref, "type": "branch", "params": {}}


def _call(name):
    return {"ref": f"Call{name}", "type": "spawner_key", "params": {"key": f"FUNC WBP_Menu_C::{name}"}}


def _c(a, b):
    return {"from_": a, "to": b}


def _d(node, pin, value):
    return {"node_ref": node, "pin_name": pin, "value": value}


def _build(nodes, links, defaults):
    result = BS.build_graph(MENU, "EventGraph", nodes, links, defaults, True, False)
    if result.errors or result.warnings:
        print("  build:", result.errors, result.warnings)


def _node(title, kind=None):
    return [n.node_id for n in BS.get_nodes_in_graph(MENU, "EventGraph")
            if n.node_title.split("\n")[0] == title and (kind is None or n.node_type == kind)]


def _foreach(x, y):
    return BS.add_macro_instance_node(MENU, "EventGraph", "ForEachLoop", x, y)


def _show(prefix, names, visibility, after):
    """SetVisibility on each named widget, chained after `after`. Returns (nodes, links, defaults, last pin)."""
    nodes, links, defaults = [], [], []
    for i, name in enumerate(names):
        nodes += [_vg(f"{prefix}W{i}", name), _fc(f"{prefix}V{i}", "Widget", "SetVisibility")]
        links += [_c(f"{prefix}W{i}.{name}", f"{prefix}V{i}.self"), _c(after, f"{prefix}V{i}.execute")]
        defaults.append(_d(f"{prefix}V{i}", "InVisibility", visibility))
        after = f"{prefix}V{i}.then"
    return nodes, links, defaults, after


def _tag(prefix, suffix):
    """Nodes that make the Name "Shot<ShotIndex><suffix>"."""
    return ([_vg(f"{prefix}I", "ShotIndex"), _fc(f"{prefix}S", "KismetStringLibrary", "Conv_IntToString"),
             _fc(f"{prefix}A", "KismetStringLibrary", "Concat_StrStr"), _fc(f"{prefix}B", "KismetStringLibrary", "Concat_StrStr"),
             _fc(f"{prefix}N", "KismetStringLibrary", "Conv_StringToName")],
            [_c(f"{prefix}I.ShotIndex", f"{prefix}S.InInt"), _c(f"{prefix}S.ReturnValue", f"{prefix}A.B"), _c(f"{prefix}A.ReturnValue", f"{prefix}B.A"),
             _c(f"{prefix}B.ReturnValue", f"{prefix}N.InString")],
            [_d(f"{prefix}A", "A", "Shot"), _d(f"{prefix}B", "B", suffix)])


def graph():
    if _node("PlayShot", "K2Node_CustomEvent"):
        print("graph: already built")
        return
    for name, kind, default in (("PendingLevel", "Name", ""), ("ShotIndex", "int", "1"), ("Finishing", "bool", "false"), ("Filming", "bool", "false")):
        BS.add_member_variable(MENU, name, kind, default, False, "", False)
    BS.add_member_variable(MENU, "ShotCaptions", "Text", "", True, "", False)
    BS.set_variable_default_value(MENU, "ShotCaptions", "(" + ",".join(f'NSLOCTEXT("", "Shot{i}", "{t}")' for i, t in enumerate(CAPTIONS, 1)) + ")")
    for name in ("StartFilm", "PlayShot", "FinishLoad"):
        BS.add_custom_event_node(MENU, "EventGraph", name, 0.0, 0.0)
    print("events compile:", BS.compile_blueprint(MENU).success)
    load = _node("LoadLevel", "K2Node_CustomEvent")[0]
    start, play, finish = _node("StartFilm", "K2Node_CustomEvent")[0], _node("PlayShot", "K2Node_CustomEvent")[0], _node("FinishLoad", "K2Node_CustomEvent")[0]
    links = BS.get_connections(MENU, "EventGraph")
    paused = [c.target_node_id for c in links if c.source_node_id == load and c.source_pin_name == "then"][0]
    panel = [c.target_node_id for c in links if c.source_node_id == paused and c.source_pin_name == "then"][0]
    opener = [c.target_node_id for c in links if c.source_node_id == load and c.source_pin_name == "LevelName"][0]
    BS.disconnect_pin(MENU, "EventGraph", load, "then")
    BS.disconnect_pin(MENU, "EventGraph", load, "LevelName")
    BS.disconnect_pin(MENU, "EventGraph", paused, "then")

    # LoadLevel: remember the level, unpause, then film (game level, cameras present) or load at once
    _build([_vs("Keep", "PendingLevel"), _vg("Lv", "PendingLevel"), _fc("Is", "KismetMathLibrary", "EqualEqual_NameName"),
            _fc("Cams", "GameplayStatics", "GetAllActorsWithTag"), _fc("Len", "KismetArrayLibrary", "Array_Length"),
            _fc("Any", "KismetMathLibrary", "Greater_IntInt"), _fc("Both", "KismetMathLibrary", "BooleanAND"), _br("B"),
            _vs("Reset", "Finishing"), _call("StartFilm"), _call("FinishLoad"), _vg("Lv2", "PendingLevel")],
           [_c(f"{load}.then", "Keep.execute"), _c(f"{load}.LevelName", "Keep.PendingLevel"), _c("Keep.then", "Reset.execute"),
            _c("Reset.then", f"{paused}.execute"), _c(f"{paused}.then", "Cams.execute"), _c("Cams.then", "B.execute"),
            _c("Lv.PendingLevel", "Is.A"), _c("Cams.OutActors", "Len.TargetArray"), _c("Len.ReturnValue", "Any.A"), _c("Is.ReturnValue", "Both.A"),
            _c("Any.ReturnValue", "Both.B"), _c("Both.ReturnValue", "B.Condition"), _c("B.then", "CallStartFilm.execute"), _c("B.else", "CallFinishLoad.execute"),
            _c("Lv2.PendingLevel", f"{opener}.LevelName")],
           [_d("Is", "B", GAME_LEVEL), _d("Cams", "Tag", "Shot1a"), _d("Any", "B", "0"), _d("Reset", "Finishing", "false")])

    # FinishLoad: once only; stop the film, put the plain loading panel up, then the old chain opens the level
    nodes, links_, defaults, after = _show("H", ["BarTop", "BarBottom", "ShotCaption", "SkipHint", "BtnSkip"], "Collapsed", "SetF.then")
    _build([_vg("F", "Finishing"), _br("B"), _vs("SetF", "Finishing"), _vs("Stop", "Filming")] + nodes,
           [_c(f"{finish}.then", "B.execute"), _c("F.Finishing", "B.Condition"), _c("B.else", "SetF.execute")] + links_
           + [_c(after, "Stop.execute"), _c("Stop.then", f"{panel}.execute")],
           [_d("SetF", "Finishing", "true"), _d("Stop", "Filming", "false")] + defaults)

    # StartFilm: the menu column and every other screen (the HUD in the game level) go, the letterbox comes
    nodes, links_, defaults, after = _show("M", ["Title", "Subtitle", "Rule", "Buttons", "SettingsPanel", "FootHint", "Back"], "Collapsed", "Film.then")
    n2, l2, d2, after = _show("S", ["BarTop", "BarBottom", "ShotCaption", "SkipHint", "BtnSkip"], "Visible", after)
    loop = _foreach(0.0, 0.0)
    me = BS.create_node_by_key(MENU, "EventGraph", "SPAWN K2Node_Self|Get a reference to self", 0.0, 0.0)
    _build([_vs("Film", "Filming"), _vs("One", "ShotIndex"), _fc("All", "WidgetBlueprintLibrary", "GetAllWidgetsOfClass"),
            _fc("Other", "KismetMathLibrary", "NotEqual_ObjectObject"), _br("BO"), _fc("Hide", "Widget", "SetVisibility"),
 _vg("Skip", "BtnSkip"), _fc("Focus", "Widget", "SetKeyboardFocus"), _call("PlayShot")] + nodes + n2,
           [_c(f"{start}.then", "Film.execute")] + links_ + l2
           + [_c(after, "All.execute"), _c("All.then", f"{loop}.Exec"), _c("All.FoundWidgets", f"{loop}.Array"),
              _c(f"{loop}.LoopBody", "BO.execute"), _c(f"{loop}.Array Element", "Other.A"), _c(f"{me}.self", "Other.B"), _c("Other.ReturnValue", "BO.Condition"),
              _c("BO.then", "Hide.execute"), _c(f"{loop}.Array Element", "Hide.self"),
              _c(f"{loop}.Completed", "One.execute"), _c("One.then", "Focus.execute"), _c("Skip.BtnSkip", "Focus.self"), _c("Focus.then", "CallPlayShot.execute")],
           [_d("Film", "Filming", "true"), _d("One", "ShotIndex", "1"), _d("All", "WidgetClass", "/Script/UMG.UserWidget"), _d("All", "TopLevelOnly", "true"),
            _d("Hide", "InVisibility", "Hidden")] + defaults + d2)

    # PlayShot: cut to the shot's first camera out of black, light the subject, drift to the second camera, back to black, next
    ta, la, da = _tag("TA", "a")
    tb, lb, db = _tag("TB", "b")
    tl, ll, dl = _tag("TL", "L")
    on_loop, off_loop = _foreach(0.0, 0.0), _foreach(0.0, 0.0)
    _build([_vg("Fl", "Filming"), _vg("Ix", "ShotIndex"), _vg("Caps", "ShotCaptions"), _fc("Count", "KismetArrayLibrary", "Array_Length"),
            _fc("Past", "KismetMathLibrary", "Greater_IntInt"), _fc("NotF", "KismetMathLibrary", "Not_PreBool"), _fc("Done", "KismetMathLibrary", "BooleanOR"), _br("B"),
            _call("FinishLoad"),
            _fc("GA", "GameplayStatics", "GetAllActorsWithTag"), {"ref": "A0", "type": "spawner_key", "params": {"key": "FUNC KismetArrayLibrary::Array_Get"}},
            _fc("GB", "GameplayStatics", "GetAllActorsWithTag"), {"ref": "B0", "type": "spawner_key", "params": {"key": "FUNC KismetArrayLibrary::Array_Get"}},
            _fc("GL", "GameplayStatics", "GetAllActorsWithTag"), _fc("GL2", "GameplayStatics", "GetAllActorsWithTag"),
            _fc("PC", "GameplayStatics", "GetPlayerController"), _fc("Cut", "PlayerController", "SetViewTargetWithBlend"),
            _fc("LOn", "Actor", "SetActorHiddenInGame"), _fc("LOff", "Actor", "SetActorHiddenInGame"),
            _fc("Prev", "KismetMathLibrary", "Subtract_IntInt"), {"ref": "Cap", "type": "spawner_key", "params": {"key": "FUNC KismetArrayLibrary::Array_Get"}},
            _vg("CapW", "ShotCaption"), _fc("Say", "TextBlock", "SetText"),
            _fc("Cm", "GameplayStatics", "GetPlayerCameraManager"), _fc("FadeIn", "PlayerCameraManager", "StartCameraFade"),
            _fc("Move", "PlayerController", "SetViewTargetWithBlend"), _fc("Wait", "KismetSystemLibrary", "Delay"),
            _fc("FadeOut", "PlayerCameraManager", "StartCameraFade"), _fc("Wait2", "KismetSystemLibrary", "Delay"),
            _fc("Inc", "KismetMathLibrary", "Add_IntInt"), _vs("Next", "ShotIndex"), _call("PlayShot")] + ta + tb + tl,
           la + lb + ll + [
            _c(f"{play}.then", "B.execute"), _c("Caps.ShotCaptions", "Count.TargetArray"), _c("Ix.ShotIndex", "Past.A"), _c("Count.ReturnValue", "Past.B"),
            _c("Fl.Filming", "NotF.A"), _c("Past.ReturnValue", "Done.A"), _c("NotF.ReturnValue", "Done.B"), _c("Done.ReturnValue", "B.Condition"),
            _c("B.then", "CallFinishLoad.execute"),
            _c("TAN.ReturnValue", "GA.Tag"), _c("GA.OutActors", "A0.TargetArray"), _c("TBN.ReturnValue", "GB.Tag"), _c("GB.OutActors", "B0.TargetArray"),
            _c("TLN.ReturnValue", "GL.Tag"), _c("TLN.ReturnValue", "GL2.Tag"),
            _c("B.else", "GA.execute"), _c("GA.then", "GB.execute"), _c("GB.then", "GL.execute"), _c("GL.then", "Cut.execute"),
            _c("PC.ReturnValue", "Cut.self"), _c("A0.Item", "Cut.NewViewTarget"),
            _c("Cut.then", f"{on_loop}.Exec"), _c("GL.OutActors", f"{on_loop}.Array"), _c(f"{on_loop}.LoopBody", "LOn.execute"), _c(f"{on_loop}.Array Element", "LOn.self"),
            _c(f"{on_loop}.Completed", "Say.execute"), _c("CapW.ShotCaption", "Say.self"), _c("Caps.ShotCaptions", "Cap.TargetArray"),
            _c("Ix.ShotIndex", "Prev.A"), _c("Prev.ReturnValue", "Cap.Index"), _c("Cap.Item", "Say.InText"),
            _c("Say.then", "FadeIn.execute"), _c("Cm.ReturnValue", "FadeIn.self"), _c("FadeIn.then", "Move.execute"), _c("PC.ReturnValue", "Move.self"),
            _c("B0.Item", "Move.NewViewTarget"), _c("Move.then", "Wait.execute"), _c("Wait.then", "FadeOut.execute"), _c("Cm.ReturnValue", "FadeOut.self"),
            _c("FadeOut.then", "Wait2.execute"), _c("Wait2.then", "GL2.execute"), _c("GL2.then", f"{off_loop}.Exec"), _c("GL2.OutActors", f"{off_loop}.Array"),
            _c(f"{off_loop}.LoopBody", "LOff.execute"), _c(f"{off_loop}.Array Element", "LOff.self"),
            _c(f"{off_loop}.Completed", "Next.execute"), _c("Ix.ShotIndex", "Inc.A"), _c("Inc.ReturnValue", "Next.ShotIndex"), _c("Next.then", "CallPlayShot.execute")],
           da + db + dl + [
            _d("A0", "Index", "0"), _d("B0", "Index", "0"), _d("Prev", "B", "1"), _d("Inc", "B", "1"), _d("Cut", "BlendTime", "0.0"),
            _d("LOn", "bNewHidden", "false"), _d("LOff", "bNewHidden", "true"),
            _d("FadeIn", "FromAlpha", "1.0"), _d("FadeIn", "ToAlpha", "0.0"), _d("FadeIn", "Duration", str(FADE_IN)),
            _d("Move", "BlendTime", str(MOVE)), _d("Move", "BlendFunc", "VTBlend_EaseInOut"), _d("Move", "BlendExp", "2.0"),
            _d("Wait", "Duration", str(HOLD)),
            _d("FadeOut", "FromAlpha", "0.0"), _d("FadeOut", "ToAlpha", "1.0"), _d("FadeOut", "Duration", str(FADE_OUT)), _d("FadeOut", "bHoldWhenFinished", "true"),
            _d("Wait2", "Duration", str(FADE_OUT + 0.05))])

    # skipping: the invisible full-screen button
    skip = BS.create_component_bound_event(MENU, "EventGraph", "BtnSkip", "OnClicked", 0.0, 0.0)
    _build([_call("FinishLoad")], [_c(f"{skip}.then", "CallFinishLoad.execute")], [])
    result = BS.compile_blueprint(MENU)
    print("graph:", result.success, result.errors, result.warnings)


def main():
    widgets()
    graph()
    unreal.EditorAssetLibrary.save_asset(MENU, only_if_is_dirty=False)


if __name__ == "__main__":
    main()
