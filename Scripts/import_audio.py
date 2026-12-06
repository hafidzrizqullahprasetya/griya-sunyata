"""Import the generated sounds into the project. Run inside the Unreal editor (PIE stopped):

    import runpy; runpy.run_path(".../Scripts/import_audio.py", run_name="__main__")

Reads SourceAssets/Audio/sfx, /vo and /music (made by make_audio.py) and writes
/Game/GriyaSunyata/Audio/SFX/S_<name>, /Audio/VO/VO_<name> and /Audio/Music/M_<name>. Re-running replaces the sound waves in place,
so Blueprints and level actors keep their references. Also makes the four sound classes the volume sliders
drive, the mix that carries those volumes, and the distance falloff presets.
"""
import glob
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(os.path.dirname(HERE), "SourceAssets", "Audio")
ROOT = "/Game/GriyaSunyata/Audio"
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

CLASSES = ("Efek", "Suasana", "Suara", "Musik")         # effects, beds, voices, music
LOOPS = ("amb_", "loop_", "music_game")
# loudness of each class, set on the sound waves themselves so it holds wherever they play. Scaled cleanly so
# -2 dBFS source VO peaks stay under 0 dBFS (-0.8 dBFS, no clipping on speakers/headsets) while keeping the exact
# voice-over-music/ambience ratio.
CLASS_VOLUME = {"Efek": 0.80, "Suasana": 0.72, "Suara": 1.15, "Musik": 0.28}
# single sounds that sit apart from their class: the crickets and the rain run under the whole game
WAVE_VOLUME = {"amb_forest": 0.32, "amb_rain": 0.32}
# while the narrator speaks, everything else steps back (pushed by WBP_InteractionHUD.Speak)
DUCK = {"Musik": 0.3, "Suasana": 0.5, "Efek": 0.7}
# preset: (radius at full volume, distance over which it then fades to nothing), in cm
FALLOFF = {"Benda": (120.0, 1100.0), "Jendela": (150.0, 900.0), "Halaman": (700.0, 2000.0), "Sosok": (200.0, 2400.0)}


def asset(folder, name, cls, factory):
    path = f"{ROOT}/{folder}/{name}" if folder else f"{ROOT}/{name}"
    if eal.does_asset_exist(path):
        return unreal.load_asset(path)
    return tools.create_asset(name, os.path.dirname(path), cls, factory)


def sound_class(name):
    return asset("", f"SC_Griya_{name}", unreal.SoundClass, unreal.SoundClassFactory())


def falloff(name):
    preset = asset("", f"ATT_Griya_{name}", unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
    inner, fade = FALLOFF[name]
    settings = preset.get_editor_property("attenuation")
    settings.set_editor_property("attenuation_shape_extents", unreal.Vector(inner, 0.0, 0.0))
    settings.set_editor_property("falloff_distance", fade)
    preset.set_editor_property("attenuation", settings)
    eal.save_loaded_asset(preset)
    return preset


def class_of(name):
    if name.startswith(("amb_", "loop_clock", "thunder")):
        return "Suasana"
    return "Efek"


def import_folder(folder, prefix, target, pick_class):
    files = sorted(glob.glob(os.path.join(SOURCE, folder, "*.wav")))
    tasks = []
    for path in files:
        task = unreal.AssetImportTask()
        task.filename = path
        task.destination_path = f"{ROOT}/{target}"
        task.destination_name = prefix + os.path.splitext(os.path.basename(path))[0]
        task.automated = True
        task.replace_existing = True
        task.save = True
        tasks.append(task)
    tools.import_asset_tasks(tasks)
    count = 0
    for path in files:
        name = os.path.splitext(os.path.basename(path))[0]
        wave = unreal.load_asset(f"{ROOT}/{target}/{prefix}{name}")
        if wave is None:
            print(f"NOT IMPORTED: {name}")
            continue
        is_loop = name.startswith(LOOPS)
        wave.set_editor_property("looping", is_loop)
        if is_loop:
            wave.set_editor_property("virtualization_mode", unreal.VirtualizationMode.PLAY_WHEN_SILENT)
        wave.set_editor_property("sound_class_object", sound_class(pick_class(name)))
        wave.set_editor_property("volume", WAVE_VOLUME.get(name, CLASS_VOLUME[pick_class(name)]))
        wave.set_editor_property("compression_quality", 45 if target == "Music" else 40)
        eal.save_loaded_asset(wave)
        count += 1
    return count


def main():
    for name in CLASSES:
        eal.save_loaded_asset(sound_class(name))
    eal.save_loaded_asset(asset("", "MIX_Griya", unreal.SoundMix, unreal.SoundMixFactory()))
    duck = asset("", "MIX_Griya_Narasi", unreal.SoundMix, unreal.SoundMixFactory())
    adjusters = []
    for name, level in DUCK.items():
        adjuster = unreal.SoundClassAdjuster()
        adjuster.set_editor_property("sound_class_object", sound_class(name))
        adjuster.set_editor_property("volume_adjuster", level)
        adjusters.append(adjuster)
    duck.set_editor_property("sound_class_effects", adjusters)
    duck.set_editor_property("fade_in_time", 0.4)
    duck.set_editor_property("fade_out_time", 1.2)
    eal.save_loaded_asset(duck)
    for name in FALLOFF:
        falloff(name)
    effects = import_folder("sfx", "S_", "SFX", class_of)
    voices = import_folder("vo", "VO_", "VO", lambda name: "Suara")
    music = import_folder("music", "M_", "Music", lambda name: "Musik")
    print(f"AUDIO OK: {effects} effects, {voices} voice lines, {music} music tracks")


if __name__ == "__main__":
    main()
