"""Automated playthrough of the whole puzzle chain in Play In Editor.

It uses top-level `await`, so it only runs through the VibeUE MCP tool `execute_python_code`:

    exec(open(".../Scripts/pie_playthrough.py").read())

The editor throttles to a few FPS when its window is not focused; holding an input keeps it running.
Each step teleports the player next to a target, aims the camera at it and presses the interact key.
Expected result: every line PASS and the final count equal to the number of checks.
"""
import asyncio

import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
IS = unreal.InputService
INTERACT = "/Game/GriyaSunyata/Input/IA_Interact"
RES = []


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


def A(label):
    for a in unreal.GameplayStatics.get_all_actors_of_class(W(), unreal.Actor):
        if a.get_actor_label() == label:
            return a


def items():
    return list(comp("Inventory").get_editor_property("Items"))


def prop(label, name):
    a = A(label)
    return a.get_editor_property(name) if a else None


def hold(seconds=55.0):
    IS.inject_action_for("/Game/Input/Actions/IA_Look", min(seconds, 60.0), 0.0, 0.0, 0.0)


def check(name, ok, extra=""):
    RES.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name, extra)


SAVE_FILE = "/home/hafidzprasetya/UnrealProjects/GriyaSunyata/Saved/SaveGames/Griya.sav"


def delete_save():
    """An autosave from an earlier run would start the next one in the study with the bedroom already solved."""
    import os

    if os.path.exists(SAVE_FILE):
        os.remove(SAVE_FILE)


async def start_pie(keep_save=False):
    if not keep_save:
        delete_save()
    if W() is None:
        les.editor_request_begin_play()
        for _ in range(100):
            await asyncio.sleep(0.1)
            if W():
                break
        await asyncio.sleep(1.5)
    # Give Slate focus to the game viewport, which also closes an open content drawer.
    unreal.WidgetLibrary.set_input_mode_game_only(PC(), False)
    hold()
    await skip_intro()


def hud():
    return comp("Interaction").get_editor_property("HUD")


async def skip_intro():
    """Page through the opening narration, which swallows the interact key while it is up."""
    for _ in range(8):
        if not hud().get_editor_property("IntroOpen"):
            return
        IS.inject_action(INTERACT)
        await asyncio.sleep(0.25)


async def stop_pie():
    if W():
        les.editor_request_end_play()
        for _ in range(60):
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


async def bedroom():
    check("skirting board slides", await use("KT_Clue_LisDinding")); await asyncio.sleep(1.0)
    check("pick up Kunci Laci", await use("KT_Item_KunciLaci") and "Kunci Laci" in items()); await asyncio.sleep(0.6)
    check("Kunci Laci leaves the world", A("KT_Item_KunciLaci") is None)
    check("drawer opens with the key", await use("KT_Puzzle1_Laci") and prop("KT_Puzzle1_Laci", "IsOpen")); await asyncio.sleep(1.2)
    check("pick up Baterai AA", await use("KT_Item_BateraiAA") and "Baterai AA" in items()); await asyncio.sleep(0.6)
    for i, n in enumerate((1, 9, 2, 8), 1):
        # 0.18 s between presses: an injected press lasts about 0.1 s, and at 0.12 s every fourth one ran into
        # the previous and was lost once the game ran at 68 FPS instead of 30
        await use(f"KT_Puzzle2_GembokKombinasi_Dial{i}", n, 0.18)
    await asyncio.sleep(1.5)
    check("suitcase opens (1928)", prop("KT_Puzzle2_Koper_Tutup", "IsOpen"))
    check("torch combines into Senter UV", await use("KT_Item_SenterUV") and "Senter UV" in items()); await asyncio.sleep(0.6)
    check("pick up Kunci Kamar", await use("KT_Item_KunciKamar") and "Kunci Kamar" in items()); await asyncio.sleep(0.6)


async def wheel():
    IS.inject_key("Tab", "hold", 6.0); await asyncio.sleep(0.5)
    w = PAWN().get_editor_property("Wheel")
    check("wheel opens on Tab with 4 items", PAWN().get_editor_property("WheelOpen") and w.get_editor_property("Count") == 4)
    IS.inject_key("C"); await asyncio.sleep(0.3)
    IS.inject_key("C"); await asyncio.sleep(0.3)
    check("C key selects slot 2", w.get_editor_property("Selected") == 2)
    IS.inject_key("Tab", "up"); await asyncio.sleep(0.5)
    check("wheel closes, time back to normal",
          not PAWN().get_editor_property("WheelOpen") and unreal.GameplayStatics.get_global_time_dilation(W()) == 1.0
          and not PC().is_look_input_ignored())
    hold()


async def torch():
    beam = [c for c in PAWN().get_components_by_class(unreal.SpotLightComponent) if c.get_name() == "SpotLight1"][0]
    check("torch carried from the start and lit", "Senter" in items() and beam.is_visible())
    IS.inject_key("F"); await asyncio.sleep(0.3)
    off = not beam.is_visible()
    IS.inject_key("F"); await asyncio.sleep(0.3)
    check("F switches the torch off and on", off and beam.is_visible())


async def study_to_gate():
    check("bedroom door opens with the key", await use("KT_Door_Bedroom") and prop("KT_Door_Bedroom", "IsOpen")); await asyncio.sleep(1.0)
    check("UV scribble can be read", await use("KT_Puzzle3_CoretanUV")); await asyncio.sleep(0.4)
    IS.inject_action(INTERACT); await asyncio.sleep(0.3)    # close the note
    check("pick up Sekring", await use("RK_Item_Sekring") and "Sekring" in items()); await asyncio.sleep(0.6)
    check("fuse fitted, power on", await use("RK_Puzzle_KotakSekring") and prop("RK_Puzzle_KotakSekring", "Activated")); await asyncio.sleep(0.8)
    hold()
    await use("RK_Puzzle4_RadioTabung", 3, 0.25)
    check("radio at 104.2", prop("RK_Puzzle4_RadioTabung", "Freq") == 1042); await asyncio.sleep(0.5)
    for i, n in enumerate((0, 7, 3, 5), 1):
        if n:
            await use(f"RK_Puzzle4_PenyetelWaktu_Dial{i}", n, 0.12)
    await asyncio.sleep(1.5)
    check("clock drawer opens (07:35)", prop("RK_Puzzle4_LaciJam", "IsOpen"))
    check("pick up Kunci Brankas", await use("RK_Item_KunciBrankas") and "Kunci Brankas" in items()); await asyncio.sleep(0.6)
    check("safe opens with the key", await use("RK_Puzzle5_Brankas_Pintu") and prop("RK_Puzzle5_Brankas_Pintu", "IsOpen")); await asyncio.sleep(1.3)
    hold()
    check("pick up Kunci Gerbang", await use("RK_Item_KunciGerbang") and "Kunci Gerbang" in items()); await asyncio.sleep(0.6)
    check("corridor door opens", await use("RK_Door_Corridor") and prop("RK_Door_Corridor", "IsOpen")); await asyncio.sleep(0.8)
    check("gate opens with the key", await use("LG_Gate") and prop("LG_Gate", "IsOpen")); await asyncio.sleep(1.5)
    PAWN().set_actor_location(unreal.Vector(880, 1900, 98.2), False, True)
    await asyncio.sleep(1.0)
    check("ending 'Kamu Lolos' pauses the game", unreal.GameplayStatics.is_game_paused(W()))


async def saves():
    """Both checkpoints: the corridor one saves, a fresh start resumes there with the study solved, walking back
    through the study door does not overwrite it, and the game can still be won from there."""
    await stop_pie()
    await start_pie()
    await bedroom()
    hold()
    await study_to_gate_until_corridor()
    PAWN().set_actor_location(unreal.Vector(880, 770, 98.2), False, True)
    await asyncio.sleep(1.0)
    check("corridor checkpoint writes a save", __import__("os").path.exists(SAVE_FILE))
    await stop_pie()
    await start_pie(keep_save=True)
    await asyncio.sleep(1.0)
    here = PAWN().get_actor_location()
    have = items()
    check("load resumes in the corridor", abs(here.x - 880) < 60 and abs(here.y - 770) < 60, f"at ({here.x:.0f}, {here.y:.0f})")
    check("load gives the torch and the gate key", "Senter" in have and "Kunci Gerbang" in have, str(have))
    check("load restores the power", not A("RK_Light_Gantung").get_editor_property("hidden") and prop("RK_Puzzle_KotakSekring", "Activated"))
    check("load leaves the study open", prop("RK_Puzzle5_Brankas_Pintu", "IsOpen") and prop("RK_Door_Corridor", "IsOpen") and A("RK_Item_KunciGerbang") is None)
    PAWN().set_actor_location(unreal.Vector(590, 305, 98.2), False, True)            # back through the first checkpoint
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
    check("the ending deleted the save", not __import__("os").path.exists(SAVE_FILE) and here.y < 620, f"at ({here.x:.0f}, {here.y:.0f})")
    await stop_pie()


async def study_to_gate_until_corridor():
    check("bedroom door opens with the key", await use("KT_Door_Bedroom") and prop("KT_Door_Bedroom", "IsOpen")); await asyncio.sleep(1.0)
    await use("KT_Puzzle3_CoretanUV"); await asyncio.sleep(0.4)
    IS.inject_action(INTERACT); await asyncio.sleep(0.3)
    await use("RK_Item_Sekring"); await asyncio.sleep(0.6)
    await use("RK_Puzzle_KotakSekring"); await asyncio.sleep(0.8)
    hold()
    await use("RK_Puzzle4_RadioTabung", 3, 0.25); await asyncio.sleep(0.5)
    for i, n in enumerate((0, 7, 3, 5), 1):
        if n:
            await use(f"RK_Puzzle4_PenyetelWaktu_Dial{i}", n, 0.12)
    await asyncio.sleep(1.5)
    await use("RK_Item_KunciBrankas"); await asyncio.sleep(0.6)
    await use("RK_Puzzle5_Brankas_Pintu"); await asyncio.sleep(1.3)
    hold()
    await use("RK_Item_KunciGerbang"); await asyncio.sleep(0.6)
    check("study solved up to the corridor door", await use("RK_Door_Corridor") and prop("RK_Door_Corridor", "IsOpen") and "Kunci Gerbang" in items())
    await asyncio.sleep(0.8)


async def run():
    RES.clear()
    await stop_pie()
    await start_pie()
    await torch()
    await bedroom()
    await wheel()
    await study_to_gate()
    print(sum(1 for _, ok in RES if ok), "/", len(RES), [n for n, ok in RES if not ok])
    await stop_pie()
