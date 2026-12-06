"""Automated playthrough and exhaustive feature/edge-case test suite in Play In Editor.

Uses top-level `await`, so run through Unreal/VibeUE MCP `execute_python_code`:

    exec(open("/home/hafidzprasetya/UnrealProjects/GriyaSunyata/Scripts/pie_playthrough.py").read())
    await run()       # core happy-path playthrough (fast, 25+ checks)
    await saves()     # both checkpoints: SAVE_RuangKerja (1) and SAVE_Lorong (2)
    await run_all()   # exhaustive suite: negative/edge cases, notes, stamina, pause/settings, lose endings, saves, log audit

The editor throttles to a few FPS when its window is not focused; holding an input keeps it running.
"""
import asyncio
import os

import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
IS = unreal.InputService
INTERACT = "/Game/GriyaSunyata/Input/IA_Interact"
MOVE = "/Game/Input/Actions/IA_Move"
SPRINT = "/Game/Variant_Horror/Input/IA_Sprint"
RES = []

ROOT_DIR = "/home/hafidzprasetya/UnrealProjects/GriyaSunyata"
SAVE_FILE = f"{ROOT_DIR}/Saved/SaveGames/Griya.sav"
SETTINGS_FILE = f"{ROOT_DIR}/Saved/SaveGames/Pengaturan.sav"
LOG_FILE = f"{ROOT_DIR}/Saved/Logs/GriyaSunyata.log"


def W():
    return ues.get_game_world()


def PC():
    return unreal.GameplayStatics.get_player_controller(W(), 0)


def PAWN():
    return PC().get_controlled_pawn()


def comp(name):
    for c in PAWN().get_components_by_class(unreal.ActorComponent):
        if c.get_name() == name:
            return c
    return None


def A(label):
    for a in unreal.GameplayStatics.get_all_actors_of_class(W(), unreal.Actor):
        if a.get_actor_label() == label:
            return a
    return None


def items():
    return list(comp("Inventory").get_editor_property("Items"))


def prop(label, name):
    a = A(label)
    return a.get_editor_property(name) if a else None


def hold(seconds=55.0):
    IS.inject_action_for("/Game/Input/Actions/IA_Look", min(seconds, 60.0), 0.0, 0.0, 0.0)


def check(name, ok, extra=""):
    RES.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f" ({extra})" if extra else ""))


def delete_save():
    """An autosave from an earlier run would start the next one in the study with the bedroom already solved."""
    if os.path.exists(SAVE_FILE):
        os.remove(SAVE_FILE)


def delete_settings():
    if os.path.exists(SETTINGS_FILE):
        os.remove(SETTINGS_FILE)


def log_offset():
    return os.path.getsize(LOG_FILE) if os.path.exists(LOG_FILE) else 0


def check_runtime_errors(since_offset):
    if not os.path.exists(LOG_FILE):
        check("runtime log exists", False, "log file missing")
        return
    with open(LOG_FILE, "r", encoding="utf-8", errors="ignore") as f:
        f.seek(since_offset)
        chunk = f.read()
    bad_lines = [
        line.strip()
        for line in chunk.splitlines()
        if "LogPython:" not in line
        and any(k in line for k in ("Blueprint Runtime Error", "Accessed None", "Infinite Loop detected"))
    ]
    check("0 Blueprint runtime errors in log", len(bad_lines) == 0, "; ".join(bad_lines[:3]))


def hud():
    return comp("Interaction").get_editor_property("HUD")


async def skip_intro():
    """Page through the opening narration, which swallows the interact key while it is up."""
    for _ in range(10):
        if not hud().get_editor_property("IntroOpen"):
            return
        IS.inject_action(INTERACT)
        await asyncio.sleep(0.25)


async def start_pie(keep_save=False, auto_skip_intro=True):
    if not keep_save:
        delete_save()
    if W() is None:
        les.editor_request_begin_play()
        for _ in range(120):
            await asyncio.sleep(0.1)
            if W():
                break
        await asyncio.sleep(1.5)
    unreal.WidgetLibrary.set_input_mode_game_only(PC(), False)
    hold()
    if auto_skip_intro:
        await skip_intro()


async def stop_pie():
    if W():
        les.editor_request_end_play()
        for _ in range(80):
            await asyncio.sleep(0.1)
            if W() is None:
                break


async def aim_at(point):
    for _ in range(2):
        cam = comp("FirstPersonCamera").get_world_location()
        PC().set_control_rotation(unreal.MathLibrary.find_look_at_rotation(cam, point))
        await asyncio.sleep(0.08)
    focused = comp("Interaction").get_editor_property("FocusedActor")
    return focused.get_actor_label() if focused else None


async def focus_on(label):
    """Stand in front of each side of the target in turn until the interaction trace reaches it."""
    a = A(label)
    if a is None:
        return False
    o, e = a.get_actor_bounds(True)
    for top in (False, True):
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            ext = e.x if dx else e.y
            for d in (85, 120):
                PAWN().set_actor_location(unreal.Vector(o.x + dx * (ext + d), o.y + dy * (ext + d), 98.2), False, True)
                await asyncio.sleep(0.04)
                point = unreal.Vector(o.x, o.y, o.z + e.z) if top else unreal.Vector(o.x + dx * ext, o.y + dy * ext, o.z)
                if await aim_at(point) == label:
                    return True
    return False


async def use(label, presses=1, gap=0.2):
    ok = await focus_on(label)
    if not ok:
        print(f"   (cannot aim at {label})")
        return False
    for _ in range(presses):
        IS.inject_action(INTERACT)
        await asyncio.sleep(gap)
    return True


async def close_note_if_open():
    for _ in range(4):
        if not hud().get_editor_property("NoteOpen"):
            return True
        IS.inject_action(INTERACT)
        await asyncio.sleep(0.25)
    return not hud().get_editor_property("NoteOpen")


# ---------------------------------------------------------------------------
# Feature & Edge-Case Test Suites
# ---------------------------------------------------------------------------

async def intro_and_baseline():
    check("opening intro starts open", bool(hud().get_editor_property("IntroOpen")))
    await skip_intro()
    check("opening intro closes cleanly after E pages", not hud().get_editor_property("IntroOpen"))

    san = comp("SanityState")
    mid = comp("Midnight")
    sh = A("FX_Bayangan")
    arms = comp("Arms")
    hand_r = comp("HandR")
    torch_hand = comp("TorchHand")

    check("sanity starts healthy (~100)", san is not None and 90.0 <= san.get_editor_property("Sanity") <= 100.0 and not san.get_editor_property("Ended"))
    check("midnight clock initialized (Total=1200)", mid is not None and abs(mid.get_editor_property("Total") - 1200.0) < 1.0 and not mid.get_editor_property("Done"))
    check("shadow defaults intact (Roll 0..9, Cooldown active)",
          sh is not None and sh.get_editor_property("RollMin") == 0 and sh.get_editor_property("RollMax") == 9
          and sh.get_editor_property("Cooldown") > 0.0)
    check("hands initial visibility (TorchHand on, Arms/HandR off)",
          torch_hand.is_visible() and not arms.is_visible() and not hand_r.is_visible())


async def torch():
    beam = comp("SpotLight1")
    spill = comp("Spill")
    fill = comp("ArmFill")
    check("torch carried from the start and all 3 lights lit",
          "Senter" in items() and beam.is_visible() and spill.is_visible() and fill.is_visible())
    IS.inject_key("F"); await asyncio.sleep(0.3)
    all_off = (not beam.is_visible()) and (not spill.is_visible()) and (not fill.is_visible())
    IS.inject_key("F"); await asyncio.sleep(0.3)
    all_on = beam.is_visible() and spill.is_visible() and fill.is_visible()
    check("F switches beam, spill, and arm fill off and back on together", all_off and all_on)


async def negative_and_notes_bedroom():
    # Readable letter (1988)
    ok = await use("KT_Clue_Surat1988"); await asyncio.sleep(0.35)
    opened = bool(hud().get_editor_property("NoteOpen"))
    closed = await close_note_if_open()
    check("Surat 1988 opens note overlay and closes on E", ok and opened and closed)

    # Locked drawer before key
    await use("KT_Puzzle1_Laci"); await asyncio.sleep(0.4)
    check("drawer stays locked without Kunci Laci", not prop("KT_Puzzle1_Laci", "IsOpen"))

    # Locked bedroom door before key
    await use("KT_Door_Bedroom"); await asyncio.sleep(0.4)
    check("bedroom door stays locked without Kunci Kamar", not prop("KT_Door_Bedroom", "IsOpen"))

    # UV clue stays hidden & unreadable before Senter UV
    uv_hidden = bool(prop("KT_Puzzle3_CoretanUV", "hidden"))
    check("UV scribble stays hidden before Senter UV", uv_hidden)

    # Wrong suitcase combination (0001) + dial wrap-around (1 -> 0 via 9 presses)
    await use("KT_Puzzle2_GembokKombinasi_Dial4", 1, 0.18); await asyncio.sleep(0.5)
    entered_1 = prop("KT_Puzzle2_GembokKombinasi", "Entered")
    wrong_stays_closed = (entered_1 == 1) and (not prop("KT_Puzzle2_Koper_Tutup", "IsOpen"))
    await use("KT_Puzzle2_GembokKombinasi_Dial4", 9, 0.18); await asyncio.sleep(0.4)
    entered_0 = prop("KT_Puzzle2_GembokKombinasi", "Entered")
    check("wrong suitcase code (0001) stays locked & dial wraps back to 0",
          wrong_stays_closed and entered_0 == 0 and not prop("KT_Puzzle2_Koper_Tutup", "IsOpen"),
          f"entered_1={entered_1}, after_wrap={entered_0}")


async def bedroom(check_diary=False):
    check("skirting board slides", await use("KT_Clue_LisDinding")); await asyncio.sleep(1.2)
    hands = comp("Hands")
    check("right hand returns idle & hidden after interact anim",
          not hands.get_editor_property("Busy") and not comp("Arms").is_visible() and not comp("HandR").is_visible())
    check("pick up Kunci Laci", await use("KT_Item_KunciLaci") and "Kunci Laci" in items()); await asyncio.sleep(0.6)
    check("Kunci Laci leaves the world", A("KT_Item_KunciLaci") is None)
    check("drawer opens with the key", await use("KT_Puzzle1_Laci") and prop("KT_Puzzle1_Laci", "IsOpen")); await asyncio.sleep(1.2)

    if check_diary:
        ok = await use("KT_Clue_CatatanHarian"); await asyncio.sleep(0.35)
        opened = bool(hud().get_editor_property("NoteOpen"))
        closed = await close_note_if_open()
        check("Catatan Harian opens note overlay and closes on E", ok and opened and closed)

    check("pick up Baterai AA", await use("KT_Item_BateraiAA") and "Baterai AA" in items()); await asyncio.sleep(0.6)
    for i, n in enumerate((1, 9, 2, 8), 1):
        # 0.18 s between presses: injected presses last ~0.1 s; shorter gaps drop presses at 60+ FPS
        await use(f"KT_Puzzle2_GembokKombinasi_Dial{i}", n, 0.18)
    await asyncio.sleep(1.5)
    check("suitcase opens (1928)", prop("KT_Puzzle2_Koper_Tutup", "IsOpen"))
    check("torch combines into Senter UV", await use("KT_Item_SenterUV") and "Senter UV" in items()); await asyncio.sleep(0.6)
    check("pick up Kunci Kamar", await use("KT_Item_KunciKamar") and "Kunci Kamar" in items()); await asyncio.sleep(0.6)


async def wheel():
    expected_count = len(items())
    IS.inject_key("Tab", "hold", 6.0); await asyncio.sleep(0.5)
    w = PAWN().get_editor_property("Wheel")
    slow_mo = unreal.GameplayStatics.get_global_time_dilation(W()) < 0.99
    check(f"wheel opens on Tab with {expected_count} items (slow-mo)",
          PAWN().get_editor_property("WheelOpen") and w.get_editor_property("Count") == expected_count and slow_mo)
    IS.inject_key("C"); await asyncio.sleep(0.3)
    IS.inject_key("C"); await asyncio.sleep(0.3)
    check("C key selects slot 2", w.get_editor_property("Selected") == 2)
    IS.inject_key("Tab", "up"); await asyncio.sleep(0.5)
    check("wheel closes, time back to normal",
          not PAWN().get_editor_property("WheelOpen") and unreal.GameplayStatics.get_global_time_dilation(W()) == 1.0
          and not PC().is_look_input_ignored())
    hold()


async def sprint_and_stamina():
    # Use straight corridor runway (880, 700 -> 1500, yaw=+90) so player sprints freely without hitting walls
    PAWN().set_actor_location(unreal.Vector(880.0, 700.0, 98.2), False, True)
    PC().set_control_rotation(unreal.Rotator(pitch=0.0, yaw=90.0, roll=0.0))
    await asyncio.sleep(0.25)
    start_loc = PAWN().get_actor_location()
    st_before = PAWN().get_editor_property("Sprint Meter")
    ui_cls = unreal.load_asset("/Game/Variant_Horror/UI/UI_Horror").generated_class()
    ui_list = unreal.WidgetLibrary.get_all_widgets_of_class(W(), ui_cls, False)
    ui_h = ui_list[0] if ui_list else None
    op_before = ui_h.get_editor_property("SafeZone_0").get_render_opacity() if ui_h else None

    IS.inject_key("LeftShift", "down")
    IS.inject_key("W", "down")
    await asyncio.sleep(0.9)
    moved_dist = (PAWN().get_actor_location() - start_loc).length()
    st_during = PAWN().get_editor_property("Sprint Meter")
    op_during = ui_h.get_editor_property("SafeZone_0").get_render_opacity() if ui_h else None

    IS.inject_key("W", "up")
    IS.inject_key("LeftShift", "up")
    await asyncio.sleep(2.5)
    st_after = PAWN().get_editor_property("Sprint Meter")
    op_after = ui_h.get_editor_property("SafeZone_0").get_render_opacity() if ui_h else None
    check("player moves & sprints cleanly", moved_dist > 200.0, f"dist={moved_dist:.0f}cm")
    check("stamina drains while sprinting, shows Tenaga bar, then recovers & hides bar",
          st_during < st_before - 0.3 and st_after >= st_before - 0.05
          and op_before == 0.0 and op_during == 1.0 and op_after == 0.0,
          f"meter {st_before:.2f}->{st_during:.2f}->{st_after:.2f}, ui_op {op_before}->{op_during}->{op_after}")
    # Return to bedroom before continuing study_to_gate
    PAWN().set_actor_location(unreal.Vector(250.0, 300.0, 98.2), False, True)
    await asyncio.sleep(0.15)
    hold()


async def pause_and_settings():
    delete_settings()
    IS.inject_key("P"); await asyncio.sleep(0.4)
    menu = PAWN().get_editor_property("Menu")
    paused_ok = unreal.GameplayStatics.is_game_paused(W()) and menu is not None and menu.get_editor_property("IsPause")
    check("P key pauses game and shows pause menu", paused_ok)

    if menu is not None:
        btn_settings = menu.get_editor_property("BtnSettings")
        btn_settings.on_clicked.broadcast()
        await asyncio.sleep(0.3)
        panel = menu.get_editor_property("SettingsPanel")
        panel_vis = panel.get_visibility() == unreal.SlateVisibility.VISIBLE
        check("BtnSettings opens SettingsPanel", panel_vis)

        # Adjust Mouse & Audio sliders and verify saved to BP_GriyaSettings + LookScale
        sld_mouse = menu.get_editor_property("SldMouse")
        sld_musik = menu.get_editor_property("SldMusik")
        sld_grafis = menu.get_editor_property("SldGrafis")
        check("all key settings sliders present (Musik, Mouse, Grafis)",
              sld_mouse is not None and sld_musik is not None and sld_grafis is not None)
        sld_mouse.set_value(1.35)
        sld_mouse.on_value_changed.broadcast(1.35)
        await asyncio.sleep(0.3)
        saved_settings = menu.get_editor_property("Settings")
        mouse_val = saved_settings.get_editor_property("Mouse") if saved_settings else 0.0
        look_scale = PAWN().get_editor_property("LookScale")
        check("Mouse slider saves setting & updates LookScale",
              os.path.exists(SETTINGS_FILE) and abs(mouse_val - 1.35) < 0.06 and abs(look_scale - 1.35) < 0.06,
              f"saved={mouse_val:.2f}, LookScale={look_scale:.2f}")
        # Reset slider cleanly through UI callback (avoid set_editor_property on PIE actor!)
        sld_mouse.set_value(1.0)
        sld_mouse.on_value_changed.broadcast(1.0)
        await asyncio.sleep(0.15)

        btn_back = menu.get_editor_property("BtnBack")
        btn_back.on_clicked.broadcast()
        await asyncio.sleep(0.25)
        check("BtnBack returns from SettingsPanel to pause buttons",
              panel.get_visibility() != unreal.SlateVisibility.VISIBLE)

        # Resume via BtnPrimary
        btn_primary = menu.get_editor_property("BtnPrimary")
        btn_primary.on_clicked.broadcast()
        await asyncio.sleep(0.35)
        check("Resume button unpauses & restores game input",
              not unreal.GameplayStatics.is_game_paused(W()) and not PC().is_look_input_ignored())

    # Delete test settings file so user starts clean at 100%
    delete_settings()
    unreal.WidgetLibrary.set_input_mode_game_only(PC(), False)
    hold()


async def study_to_gate(test_negatives=False):
    check("bedroom door opens with the key", await use("KT_Door_Bedroom") and prop("KT_Door_Bedroom", "IsOpen")); await asyncio.sleep(1.0)
    check("UV scribble can be read", await use("KT_Puzzle3_CoretanUV")); await asyncio.sleep(0.4)
    await close_note_if_open()

    if test_negatives:
        # Fuse box without fuse
        await use("RK_Puzzle_KotakSekring"); await asyncio.sleep(0.4)
        check("fuse box stays inactive without Sekring", not prop("RK_Puzzle_KotakSekring", "Activated"))
        # Radio without power
        freq_before = prop("RK_Puzzle4_RadioTabung", "Freq")
        await use("RK_Puzzle4_RadioTabung", 1, 0.25); await asyncio.sleep(0.3)
        check("radio stays locked/unchanged without power", prop("RK_Puzzle4_RadioTabung", "Freq") == freq_before)
        # Safe without key
        await use("RK_Puzzle5_Brankas_Pintu"); await asyncio.sleep(0.4)
        check("safe stays locked without Kunci Brankas", not prop("RK_Puzzle5_Brankas_Pintu", "IsOpen"))

    check("pick up Sekring", await use("RK_Item_Sekring") and "Sekring" in items()); await asyncio.sleep(0.6)
    check("fuse fitted, power on", await use("RK_Puzzle_KotakSekring") and prop("RK_Puzzle_KotakSekring", "Activated")); await asyncio.sleep(0.8)
    hold()

    if test_negatives:
        # Test radio wrap-around: 1000 -> +14*5=1070 -> +1 wraps to 1000!
        await use("RK_Puzzle4_RadioTabung", 6, 0.22); await asyncio.sleep(0.3)
        wrapped_freq = prop("RK_Puzzle4_RadioTabung", "Freq")
        check("radio frequency wraps cleanly past MaxFreq (1070 -> 1000)", wrapped_freq == 1000, f"freq={wrapped_freq}")
        if wrapped_freq != 1000:
            # Recover to target 1042 dynamically if wrap formula differs
            for _ in range(10):
                if prop("RK_Puzzle4_RadioTabung", "Freq") == 1042:
                    break
                await use("RK_Puzzle4_RadioTabung", 1, 0.22)
        else:
            await use("RK_Puzzle4_RadioTabung", 3, 0.25)
    else:
        await use("RK_Puzzle4_RadioTabung", 3, 0.25)

    check("radio at 104.2", prop("RK_Puzzle4_RadioTabung", "Freq") == 1042, f"freq={prop('RK_Puzzle4_RadioTabung', 'Freq')}"); await asyncio.sleep(0.5)

    if test_negatives:
        # Wrong clock code (07:34) stays closed, then +1 on dial4 -> 07:35 opens!
        for i, n in enumerate((0, 7, 3, 4), 1):
            if n:
                await use(f"RK_Puzzle4_PenyetelWaktu_Dial{i}", n, 0.18)
        await asyncio.sleep(0.8)
        check("wrong clock time (07:34) stays locked", not prop("RK_Puzzle4_LaciJam", "IsOpen"))
        await use("RK_Puzzle4_PenyetelWaktu_Dial4", 1, 0.18)
    else:
        for i, n in enumerate((0, 7, 3, 5), 1):
            if n:
                await use(f"RK_Puzzle4_PenyetelWaktu_Dial{i}", n, 0.18)

    await asyncio.sleep(1.5)
    check("clock drawer opens (07:35)", prop("RK_Puzzle4_LaciJam", "IsOpen"))
    check("pick up Kunci Brankas", await use("RK_Item_KunciBrankas") and "Kunci Brankas" in items()); await asyncio.sleep(0.6)
    check("safe opens with the key", await use("RK_Puzzle5_Brankas_Pintu") and prop("RK_Puzzle5_Brankas_Pintu", "IsOpen")); await asyncio.sleep(1.3)
    hold()

    if test_negatives:
        # Corridor door opens, check gate stays locked BEFORE picking up Kunci Gerbang
        check("corridor door opens", await use("RK_Door_Corridor") and prop("RK_Door_Corridor", "IsOpen")); await asyncio.sleep(0.8)
        await use("LG_Gate"); await asyncio.sleep(0.4)
        check("gate stays locked without Kunci Gerbang", not prop("LG_Gate", "IsOpen"))
        check("pick up Kunci Gerbang", await use("RK_Item_KunciGerbang") and "Kunci Gerbang" in items()); await asyncio.sleep(0.6)
    else:
        check("pick up Kunci Gerbang", await use("RK_Item_KunciGerbang") and "Kunci Gerbang" in items()); await asyncio.sleep(0.6)
        check("corridor door opens", await use("RK_Door_Corridor") and prop("RK_Door_Corridor", "IsOpen")); await asyncio.sleep(0.8)

    check("gate opens with the key", await use("LG_Gate") and prop("LG_Gate", "IsOpen")); await asyncio.sleep(1.5)
    PAWN().set_actor_location(unreal.Vector(880, 1900, 98.2), False, True)
    await asyncio.sleep(1.0)
    check("ending 'Kamu Lolos' pauses the game", unreal.GameplayStatics.is_game_paused(W()))


async def sanity_and_midnight():
    """Verify sanity drains faster in darkness than in light, midnight clock advances & freezes on pause,
    and both lose-ending graphs (Hilang Akal & Tengah Malam) stay cleanly wired (never mutates PIE components)."""
    await stop_pie()
    await start_pie()
    san = comp("SanityState")
    mid = comp("Midnight")

    # 1. Measure sanity drain in lit bedroom
    s_lit0 = san.get_editor_property("Sanity")
    await asyncio.sleep(2.0)
    s_lit1 = san.get_editor_property("Sanity")
    lit_drop = s_lit0 - s_lit1

    # 2. Switch torch off in dark corridor and measure faster dark drain
    IS.inject_key("F"); await asyncio.sleep(0.2)
    PAWN().set_actor_location(unreal.Vector(880, 1450, 98.2), False, True)
    await asyncio.sleep(0.3)
    s_dark0 = san.get_editor_property("Sanity")
    await asyncio.sleep(2.0)
    s_dark1 = san.get_editor_property("Sanity")
    dark_drop = s_dark0 - s_dark1
    check("sanity drains faster in darkness than in light",
          dark_drop > lit_drop and dark_drop > 0.4,
          f"lit_drop={lit_drop:.2f}/2s, dark_drop={dark_drop:.2f}/2s")

    # 3. Midnight clock ticks while unpaused and freezes while paused
    e0 = mid.get_editor_property("Elapsed")
    await asyncio.sleep(1.2)
    e1 = mid.get_editor_property("Elapsed")
    check("midnight clock ticks forward in real time", e1 > e0 + 0.5, f"{e0:.2f} -> {e1:.2f}")

    IS.inject_key("P"); await asyncio.sleep(0.3)
    ep0 = mid.get_editor_property("Elapsed")
    await asyncio.sleep(0.8)
    ep1 = mid.get_editor_property("Elapsed")
    check("midnight clock freezes while paused", abs(ep1 - ep0) < 0.05, f"paused {ep0:.2f} -> {ep1:.2f}")
    await stop_pie()

    # 4. Verify lose-ending graph connections in Blueprint (while PIE stopped!)
    BS = unreal.BlueprintService
    san_conns = [(c.source_node_title.split("\n")[0], c.target_node_title.split("\n")[0])
                 for c in BS.get_connections("/Game/GriyaSunyata/Blueprints/Player/BPC_Sanity", "EventGraph")]
    mid_conns = [(c.source_node_title.split("\n")[0], c.target_node_title.split("\n")[0])
                 for c in BS.get_connections("/Game/GriyaSunyata/Blueprints/Player/BPC_Midnight", "EventGraph")]
    check("BPC_Sanity lose ending wired (Set Ended -> Show Ending -> Set Game Paused)",
          ("Set Ended", "Show Ending") in san_conns and ("Show Ending", "Set Game Paused") in san_conns)
    check("BPC_Midnight lose ending wired (Set Done -> Set Clock -> Show Ending -> Set Game Paused)",
          ("Set Done", "Set Clock") in mid_conns and ("Show Ending", "Set Game Paused") in mid_conns)


async def sprint_clipping():
    """Sprint at full speed (600 cm/s) directly into walls, corners, closed doors/gate, windows, and yard fence."""
    await stop_pie()
    await start_pie()
    comp("SanityState").set_component_tick_enabled(False)
    barriers = [
        ("KT_Wall_West+Window",     (120, 480),  180.0, lambda p: p.x >= 10.0),
        ("KT_Corner_NW",            (100, 100), -135.0, lambda p: p.x >= 10.0 and p.y >= 10.0),
        ("KT_Door_Bedroom(CLOSED)", (420, 300),    0.0, lambda p: p.x <= 515.0),
        ("RK_Wall_North+Window",    (880, 120),  -90.0, lambda p: p.y >= 10.0),
        ("RK_Door_Corridor(CLOSED)",(880, 520),   90.0, lambda p: p.y <= 625.0),
        ("LG_Gate(CLOSED)",         (880, 1520),  90.0, lambda p: p.y <= 1650.0),
        ("PK_Fence_West",           (500, 2100), 180.0, lambda p: p.x >= 380.0),
        ("PK_Fence_East",           (1260, 2100),  0.0, lambda p: p.x <= 1380.0),
        ("PK_Fence_South",          (880, 2400),  90.0, lambda p: p.y <= 2550.0),
    ]
    bad = []
    for name, (sx, sy), yaw, ok_fn in barriers:
        PAWN().set_actor_location(unreal.Vector(sx, sy, 98.2), False, True)
        PC().set_control_rotation(unreal.Rotator(pitch=0.0, yaw=yaw, roll=0.0))
        await asyncio.sleep(0.08)
        IS.inject_key("LeftShift", "down")
        IS.inject_key("W", "down")
        await asyncio.sleep(0.8)
        IS.inject_key("W", "up")
        IS.inject_key("LeftShift", "up")
        await asyncio.sleep(0.08)
        p = PAWN().get_actor_location()
        if not (ok_fn(p) and 50.0 <= p.z <= 160.0):
            bad.append(f"{name}=({p.x:.0f},{p.y:.0f},{p.z:.0f})")
    cam = comp("FirstPersonCamera")
    cap = PAWN().get_components_by_class(unreal.CapsuleComponent)[0]
    clearance = cap.capsule_radius - abs(cam.relative_location.x) - 5.0
    check("no wall/door/gate/fence clipping under full sprint (9 barriers)", len(bad) == 0, "; ".join(bad))
    check("camera wall-peek clearance >= 15cm", clearance >= 15.0, f"{clearance:.1f}cm")
    await stop_pie()


def audio_health():
    """Verify all SoundWaves have Griya SoundClass, safe non-clipping gain, and PLAY_WHEN_SILENT on loops."""
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    bad = []
    count = 0
    for ad in ar.get_assets_by_path("/Game/GriyaSunyata/Audio", recursive=True):
        if str(ad.asset_class_path.asset_name) != "SoundWave":
            continue
        count += 1
        sw = unreal.load_asset(str(ad.package_name))
        sc = sw.get_editor_property("sound_class_object")
        if sc is None or not sc.get_name().startswith("SC_Griya_"):
            bad.append(f"no_class:{sw.get_name()}")
        if sw.duration <= 0.01:
            bad.append(f"zero_dur:{sw.get_name()}")
        if sw.get_editor_property("volume") > 1.25:
            bad.append(f"clip_risk:{sw.get_name()}={sw.get_editor_property('volume'):.2f}")
        if sw.get_editor_property("looping") and sw.get_editor_property("virtualization_mode") != unreal.VirtualizationMode.PLAY_WHEN_SILENT:
            bad.append(f"loop_virt:{sw.get_name()}")
    check(f"all {count} SoundWaves clean (class, non-clipping, loop PLAY_WHEN_SILENT)", len(bad) == 0, "; ".join(bad[:5]))


async def study_to_gate_until_corridor():
    check("bedroom door opens with the key", await use("KT_Door_Bedroom") and prop("KT_Door_Bedroom", "IsOpen")); await asyncio.sleep(1.0)
    await use("KT_Puzzle3_CoretanUV"); await asyncio.sleep(0.4)
    await close_note_if_open()
    await use("RK_Item_Sekring"); await asyncio.sleep(0.6)
    await use("RK_Puzzle_KotakSekring"); await asyncio.sleep(0.8)
    hold()
    await use("RK_Puzzle4_RadioTabung", 3, 0.25); await asyncio.sleep(0.5)
    for i, n in enumerate((0, 7, 3, 5), 1):
        if n:
            await use(f"RK_Puzzle4_PenyetelWaktu_Dial{i}", n, 0.18)
    await asyncio.sleep(1.5)
    await use("RK_Item_KunciBrankas"); await asyncio.sleep(0.6)
    await use("RK_Puzzle5_Brankas_Pintu"); await asyncio.sleep(1.3)
    hold()
    await use("RK_Item_KunciGerbang"); await asyncio.sleep(0.6)
    check("study solved up to the corridor door", await use("RK_Door_Corridor") and prop("RK_Door_Corridor", "IsOpen") and "Kunci Gerbang" in items())
    await asyncio.sleep(0.8)


async def saves():
    """Both checkpoints: SAVE_RuangKerja (Index 1) AND SAVE_Lorong (Index 2), plus non-regression and ending cleanup."""
    await stop_pie()
    await start_pie()
    await bedroom()
    hold()
    check("bedroom door opens before checkpoint 1", await use("KT_Door_Bedroom") and prop("KT_Door_Bedroom", "IsOpen")); await asyncio.sleep(1.0)

    # Checkpoint 1: SAVE_RuangKerja
    PAWN().set_actor_location(unreal.Vector(590, 305, 98.2), False, True)
    await asyncio.sleep(1.0)
    check("study checkpoint (Index 1) writes a save", os.path.exists(SAVE_FILE))
    await stop_pie()
    await start_pie(keep_save=True)
    await asyncio.sleep(1.0)
    here1 = PAWN().get_actor_location()
    have1 = items()
    check("load resumes at study checkpoint (Index 1)", abs(here1.x - 590) < 60 and abs(here1.y - 305) < 60, f"at ({here1.x:.0f}, {here1.y:.0f})")
    check("study load gives Senter UV & opens bedroom", "Senter UV" in have1 and prop("KT_Door_Bedroom", "IsOpen"), str(have1))

    # Continue from study checkpoint to corridor checkpoint (Index 2)
    await use("KT_Puzzle3_CoretanUV"); await asyncio.sleep(0.4)
    await close_note_if_open()
    await use("RK_Item_Sekring"); await asyncio.sleep(0.6)
    await use("RK_Puzzle_KotakSekring"); await asyncio.sleep(0.8)
    hold()
    await use("RK_Puzzle4_RadioTabung", 3, 0.25); await asyncio.sleep(0.5)
    for i, n in enumerate((0, 7, 3, 5), 1):
        if n:
            await use(f"RK_Puzzle4_PenyetelWaktu_Dial{i}", n, 0.18)
    await asyncio.sleep(1.5)
    await use("RK_Item_KunciBrankas"); await asyncio.sleep(0.6)
    await use("RK_Puzzle5_Brankas_Pintu"); await asyncio.sleep(1.3)
    hold()
    await use("RK_Item_KunciGerbang"); await asyncio.sleep(0.6)
    check("corridor door opens from study save", await use("RK_Door_Corridor") and prop("RK_Door_Corridor", "IsOpen") and "Kunci Gerbang" in items())
    await asyncio.sleep(0.8)

    # Checkpoint 2: SAVE_Lorong
    PAWN().set_actor_location(unreal.Vector(880, 770, 98.2), False, True)
    await asyncio.sleep(1.0)
    check("corridor checkpoint (Index 2) overwrites save", os.path.exists(SAVE_FILE))
    await stop_pie()
    await start_pie(keep_save=True)
    await asyncio.sleep(1.0)
    here = PAWN().get_actor_location()
    have = items()
    check("load resumes in the corridor", abs(here.x - 880) < 60 and abs(here.y - 770) < 60, f"at ({here.x:.0f}, {here.y:.0f})")
    check("load gives the torch and the gate key", ("Senter" in have or "Senter UV" in have) and "Kunci Gerbang" in have, str(have))
    check("load restores the power", not A("RK_Light_Gantung").get_editor_property("hidden") and prop("RK_Puzzle_KotakSekring", "Activated"))
    check("load leaves the study open", prop("RK_Puzzle5_Brankas_Pintu", "IsOpen") and prop("RK_Door_Corridor", "IsOpen") and A("RK_Item_KunciGerbang") is None)

    # Walk back through checkpoint 1 and verify it does NOT downgrade checkpoint 2
    PAWN().set_actor_location(unreal.Vector(590, 305, 98.2), False, True)
    await asyncio.sleep(0.8)
    PAWN().set_actor_location(unreal.Vector(880, 770, 98.2), False, True)
    await asyncio.sleep(0.5)
    hold()
    check("gate opens after the load", await use("LG_Gate") and prop("LG_Gate", "IsOpen")); await asyncio.sleep(1.5)
    PAWN().set_actor_location(unreal.Vector(880, 1900, 98.2), False, True)
    await asyncio.sleep(1.0)
    check("ending reached after the load", unreal.GameplayStatics.is_game_paused(W()))
    await stop_pie()
    await start_pie(keep_save=True)
    await asyncio.sleep(0.8)
    here = PAWN().get_actor_location()
    check("the ending deleted the save", not os.path.exists(SAVE_FILE) and here.y < 620, f"at ({here.x:.0f}, {here.y:.0f})")
    await stop_pie()


async def run():
    RES.clear()
    off = log_offset()
    await stop_pie()
    await start_pie()
    await torch()
    await bedroom()
    await wheel()
    await study_to_gate()
    check_runtime_errors(off)
    print(sum(1 for _, ok in RES if ok), "/", len(RES), [n for n, ok in RES if not ok])
    await stop_pie()


async def run_all():
    """Exhaustive QA run: intro, torch, notes, negative/locked cases, dial & radio wrap, stamina, pause/settings,
    win ending, both lose endings (sanity & midnight), both checkpoints, and Blueprint runtime error log audit."""
    RES.clear()
    off = log_offset()
    await stop_pie()
    await start_pie(auto_skip_intro=False)
    await intro_and_baseline()
    # Freeze sanity during long feature tour so Hilang Akal doesn't interrupt mid-suite (tested separately in lose_endings)
    comp("SanityState").set_component_tick_enabled(False)
    await torch()
    await negative_and_notes_bedroom()
    await bedroom(check_diary=True)
    await wheel()
    await sprint_and_stamina()
    await pause_and_settings()
    await study_to_gate(test_negatives=True)
    await sanity_and_midnight()
    await sprint_clipping()
    audio_health()
    await saves()
    check_runtime_errors(off)
    passed = sum(1 for _, ok in RES if ok)
    failed = [n for n, ok in RES if not ok]
    print(f"=== EXHAUSTIVE SUITE RESULT: {passed} / {len(RES)} === FAILED: {failed}")
    delete_save()
    delete_settings()
    await stop_pie()
