"""Generate the game's sounds and voice-over with the ElevenLabs API. Run with the system Python, outside Unreal:

    python3 Scripts/make_audio.py            # make what is missing
    python3 Scripts/make_audio.py list       # show the plan and what exists
    python3 Scripts/make_audio.py <name>...  # remake the named clips
    python3 Scripts/make_audio.py remix <name>...  # redo the treatment of voice lines from the takes already paid for
    python3 Scripts/make_audio.py audition   # one line read by several voices, to choose the narrator by ear

The API key is read from ~/.config/elevenlabs/api_key and is never printed. Raw downloads are kept in
SourceAssets/Audio/raw, the WAV files Unreal imports in SourceAssets/Audio/<sfx|vo>. Every clip costs credits,
so a clip that already exists is skipped unless it is named on the command line.
"""
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = os.path.join(ROOT, "SourceAssets", "Audio")
API = "https://api.elevenlabs.io/v1"
TTS_MODEL = "eleven_v4"
NARRATOR = "tX4zpyB6s34no1FgD0Mm"      # Eyang: old Indonesian man, deep and calm. The user found BonaErwin too young for
                                       # the narrator ("kurang tua, kurang nge-bass, kakek-kakek", 2026-11-25)
ANNOUNCER = "GmkWJneRwj7Dm7KM5NPf"     # BonaErwin: old Indonesian man, formal

# name: (prompt, seconds, loop, channels)
SFX = {
    # beds
    "amb_forest": ("Tropical forest at night in Java, steady crickets and cicadas, a few distant frogs, light wind through leaves, "
                   "no birds, no voices, no music", 22.0, True, 2),
    "amb_room": ("Room tone inside an old abandoned wooden house at night, very quiet, faint timber creaks, soft low air, no music", 18.0, True, 2),
    "amb_rain": ("Steady medium rain falling on clay roof tiles and broad leaves, heard from under the eaves, no thunder, no music", 22.0, True, 2),
    "amb_menu": ("Dark low sustained drone, slow and ominous, deep bowed metal and distant wind, no melody, no rhythm", 22.0, True, 2),
    "loop_heartbeat": ("Slow heavy human heartbeat, close and muffled, steady rhythm, nothing else", 4.0, True, 1),
    "loop_whispers": ("Several women whispering unintelligible words, close to the ears, breathy and unsettling, no music", 12.0, True, 2),
    "loop_static": ("Old valve radio static between stations, hiss and crackle with a faint whine, no voices, no music", 8.0, True, 1),
    "loop_clock": ("Old grandfather clock pendulum ticking slowly, wooden tick tock, close microphone, nothing else", 4.0, True, 1),
    # weather
    "thunder_near": ("Loud thunder crack close by followed by a long deep rumble rolling away, no rain", 8.0, False, 2),
    "thunder_far": ("Distant thunder, low rolling rumble far away, no rain", 9.0, False, 2),
    # things the player touches
    "door_creak": ("Old heavy wooden door slowly creaking open on dry iron hinges", 3.0, False, 1),
    "door_locked": ("Locked wooden door handle rattled twice, the door does not open", 1.5, False, 1),
    "key_turn": ("Old iron key pushed into a lock and turned, heavy clunk of the bolt", 1.6, False, 1),
    "drawer_open": ("Old wooden drawer sliding open, dry wood on wood", 1.4, False, 1),
    "safe_open": ("Heavy steel safe door swinging open, metal groan and a low clunk", 2.5, False, 1),
    "gate_creak": ("Large rusty iron gate slowly swinging open, long metal groan", 4.0, False, 1),
    "suitcase_open": ("Two brass latches of an old leather suitcase snapping open, then the lid lifted", 1.5, False, 1),
    "lock_click": ("A single small brass combination lock wheel clicking one notch, dry mechanical tick, close microphone, no reverb", 0.5, False, 1),
    "lock_open": ("Small brass padlock mechanism releasing and springing open, metallic click and clack", 1.2, False, 1),
    "torch_click": ("Small metal slide switch of an old 1980s flashlight clicked once, dry plastic and metal click, close microphone", 0.5, False, 1),
    "pickup": ("Small metal object picked up from a wooden table, short soft clink", 0.7, False, 1),
    "paper": ("One sheet of old brittle paper picked up and unfolded", 1.4, False, 1),
    "fuse_power": ("Ceramic fuse pushed into its socket with a click, then an electrical hum rising as old light bulbs come on", 3.0, False, 1),
    "radio_knob": ("Tuning knob of an old valve radio turned one step, short click with a burst of static", 0.6, False, 1),
    "wall_slide": ("Loose wooden skirting board scraping as it slides aside along a wall", 1.5, False, 1),
    # the player
    "step_wood_1": ("One single footstep of a leather shoe on an old creaky wooden floor", 0.5, False, 1),
    "step_wood_2": ("One single soft footstep of a leather shoe on old wooden floorboards, slight creak", 0.5, False, 1),
    "step_wood_3": ("One single footstep on hollow old wooden floorboards", 0.5, False, 1),
    "step_stone_1": ("One single footstep of a leather shoe on stone tiles", 0.5, False, 1),
    "step_stone_2": ("One single gritty footstep of a leather shoe on a stone floor", 0.5, False, 1),
    "step_earth_1": ("One single footstep on wet earth and dry leaves", 0.5, False, 1),
    "step_earth_2": ("One single footstep on damp soil with a small twig cracking", 0.5, False, 1),
    # the woman in white
    "ghost_appear": ("A woman's cold breathy sigh very close, with a faint high eerie tone fading in, horror", 3.0, False, 1),
    "ghost_laugh": ("Kuntilanak laugh, a woman's high shrill cackling laughter echoing in the night, distant then fading, horror", 4.5, False, 1),
    "ghost_sting": ("Horror jumpscare sting, sudden sharp violin screech with a woman's shriek and a deep impact, short", 2.5, False, 2),
    "ghost_vanish": ("Quick rush of cold air sucked away with a faint whisper, ghost vanishing", 1.5, False, 1),
    # time
    "bell_toll": ("One deep toll of a large old bronze bell with a long resonant tail", 6.0, False, 2),
    "bell_midnight": ("Large old bronze bell tolling slowly several times at midnight, deep and ominous, long tails", 12.0, False, 2),
    # menus
    "ui_click": ("Short soft click of a brass latch, user interface confirm sound, dry", 0.5, False, 1),
    "ui_move": ("Very short soft wooden tick, user interface hover sound, dry", 0.5, False, 1),
}

# name: (prompt, seconds, loop)   made with the music model; a loop gets its end crossfaded into its start
MUSIC = {
    "music_game": ("Haunting horror theme for a haunted colonial house in Java at night, with a clear slow melody the listener "
                   "can hum. An old detuned music box plays a sad minor-key lullaby, answered by Javanese gamelan metallophones "
                   "and a soft gong on the long notes, a lonely solo violin doubling the tune with eerie slides, low cellos holding "
                   "dissonant chords underneath. Slow waltz time, about 60 beats per minute, the melody always present and repeating "
                   "with small variations. Creepy, sorrowful, unsettling. No drums, no percussion kit, no sudden loud hits. Instrumental.",
                   90.0, True),
    "music_ghost": ("Horror scare cue. Starts at once with a violent dissonant string cluster hit and a deep gong strike, then "
                    "tense fast tremolo violins climbing in pitch, shrieking high strings, pounding low piano, a wailing female "
                    "voice far away. Relentless rising tension, no release. Instrumental.", 24.0, False),
}

# name: (voice, text, style)   style: "narrator" or "radio"; LEAD names a sound that starts before the voice
VO = {
    "intro_1": (NARRATOR, "Kamu datang ke Griya Sunyata untuk mencatat arsip keluarga Purbasari, rumah Indis di tengah hutan yang "
                          "ditinggalkan sejak seribu sembilan ratus delapan puluh delapan. Malam turun sebelum pekerjaanmu selesai, "
                          "dan jalan setapak ke desa hilang ditelan kabut. Kamu tertidur di kamar utama.", "narrator"),
    "intro_2": (NARRATOR, "Lampu minyak di nakas menyala, padahal bukan kamu yang menyalakannya. Pintu kamar terkunci dari luar. "
                          "Jendelanya berjeruji besi.", "narrator"),
    "intro_3": (NARRATOR, "Cari jalan keluar sebelum lonceng tengah malam berdentang. Periksa setiap benda, dan baca setiap catatan. "
                          "Jangan berlama-lama di tempat gelap. Di sana, kewarasanmu terkikis.", "narrator"),
    "note_surat": (NARRATOR, "Siapa pun yang membaca ini, jangan pernah matikan lentera. Carilah empat anak kunci sebelum lonceng "
                             "tengah malam berdentang. Kunci laci kusembunyikan di balik lis dinding dekat jendela.", "narrator"),
    "note_harian": (NARRATOR, "Griya ini selesai dibangun tahun seribu sembilan ratus dua puluh delapan. Angka itu pula yang kupasang "
                              "pada gembok koperku.", "narrator"),
    "note_uv": (NARRATOR, "Angka seratus empat koma dua, dengan gambar gelombang radio di sampingnya.", "narrator"),
    "warn_2345": (NARRATOR, "Pukul dua puluh tiga, empat puluh lima. Lima belas menit lagi.", "narrator"),
    "warn_2355": (NARRATOR, "Pukul dua puluh tiga, lima puluh lima. Lonceng hampir berdentang.", "narrator"),
    "end_lolos": (NARRATOR, "Fajar merekah menembus kabut. Kamu berhasil lolos dari Griya Sunyata.", "narrator"),
    "end_tengah_malam": (NARRATOR, "Lonceng tengah malam berdentang. Rumah Griya Sunyata, tidak melepaskanmu.", "narrator"),
    "end_hilang_akal": (NARRATOR, "Gelap menelan pikiranmu. Kamu tidak pernah keluar dari Griya Sunyata.", "narrator"),
    "radio_siaran": (ANNOUNCER, "Para pendengar yang budiman. Lonceng tua berdentang tujuh kali. Tepat pukul tujuh, lewat tiga puluh lima menit.", "radio"),
}

# line: (sound heard first, seconds before the voice comes in, level of that sound relative to the voice in dB)
LEAD = {"warn_2345": ("bell_toll", 1.6, -5.0), "warn_2355": ("bell_toll", 1.6, -5.0), "end_tengah_malam": ("bell_midnight", 3.0, -4.0)}


def key():
    with open(os.path.expanduser("~/.config/elevenlabs/api_key")) as handle:
        return handle.read().strip()


def post(path, body, timeout=240):
    request = urllib.request.Request(API + path, data=json.dumps(body).encode(), method="POST",
                                     headers={"xi-api-key": key(), "Content-Type": "application/json", "User-Agent": "asset-fetcher/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"{path}: HTTP {error.code}: {error.read()[:300].decode(errors='replace')}") from None


def credits():
    request = urllib.request.Request(API + "/user/subscription", headers={"xi-api-key": key(), "User-Agent": "asset-fetcher/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["character_count"]


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def peak_db(path):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    found = re.search(r"max_volume: (-?[\d.]+) dB", out)
    return float(found.group(1)) if found else 0.0


def seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    return float(out.strip() or 0.0)


def to_wav(source, target, channels, filters="", pcm=False):
    """Convert to 16-bit 44.1 kHz WAV with the peak at -2 dBFS."""
    source_args = ["-f", "s16le", "-ar", "44100", "-ac", "1", "-i", source] if pcm else ["-i", source]
    staged = target + ".tmp.wav"
    if filters:
        ffmpeg(*source_args, "-filter_complex", filters, "-map", "[out]", "-ac", str(channels), "-ar", "44100", staged)
    else:
        ffmpeg(*source_args, "-ac", str(channels), "-ar", "44100", staged)
    gain = -2.0 - peak_db(staged)
    ffmpeg("-i", staged, "-af", f"volume={gain:.2f}dB", "-c:a", "pcm_s16le", target)
    os.remove(staged)


def impulse(path, tail=2.4):
    """A dark room: decaying noise that loses its top end as it dies away. Used as a convolution reverb."""
    import numpy as np

    rate = 44100
    count = int(rate * tail)
    time = np.arange(count) / rate
    rng = np.random.default_rng(1988)
    bright = rng.standard_normal(count) * np.exp(-time * 6.9 / 0.9)          # the early, clearer part
    dark = np.convolve(rng.standard_normal(count), np.ones(24) / 24, mode="same") * np.exp(-time * 6.9 / tail) * 2.2
    data = bright + dark
    data[: int(rate * 0.028)] = 0.0                                          # pre-delay keeps the words clear
    data /= np.sqrt(np.sum(data ** 2))
    import wave

    with wave.open(path, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes((np.clip(data * 6.0, -1.0, 1.0) * 32767).astype("<i2").tobytes())


def mean_db(path):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    found = re.search(r"mean_volume: (-?[\d.]+) dB", out)
    return float(found.group(1)) if found else -91.0


def crackle(path, length=40.0):
    """Surface noise of an old record: sparse ticks, now and then a louder pop, over a soft hiss."""
    import wave

    import numpy as np

    rate = 44100
    count = int(rate * length)
    rng = np.random.default_rng(1928)
    data = np.zeros(count)
    for per_second, level, decay in ((110.0, 0.3, 50.0), (6.0, 0.9, 140.0)):       # fine ticks, then pops
        for start in rng.integers(0, count - 400, int(length * per_second)):
            size = int(rng.integers(8, decay))
            data[start:start + size] += rng.choice((-1.0, 1.0)) * level * rng.uniform(0.3, 1.0) * np.exp(-np.arange(size) / (size / 4.0))
    data += rng.standard_normal(count) * 0.035
    with wave.open(path, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes((np.clip(data, -1.0, 1.0) * 32767).astype("<i2").tobytes())


def stem(name, maker):
    path = os.path.join(AUDIO, "raw", name)
    if not os.path.exists(path):
        maker(path)
    return path


def mixdown(target, voice_path, layers, tail=1.8):
    """Mix the voice with looping or one-shot layers [(path, filter, level relative to the voice in dB, loop)],
    fade the end and bring the peak to -2 dBFS."""
    voice = mean_db(voice_path)
    length = seconds(voice_path)
    inputs, chain, mix = ["-i", voice_path], "", "[0:a]"
    for index, (path, filters, level, loop) in enumerate(layers, 1):
        inputs += (["-stream_loop", "-1"] if loop else []) + ["-i", path]
        chain += f"[{index}:a]{filters + ',' if filters else ''}volume={voice + level - mean_db(path):.2f}dB[l{index}];"
        mix += f"[l{index}]"
    # the limiter keeps a loud pop from deciding the level of the whole clip
    chain += (f"{mix}amix=inputs={len(layers) + 1}:duration=first:normalize=0,atrim=0:{length:.2f},"
              f"alimiter=limit=0.5:attack=1:release=40:level=disabled,afade=t=in:d=0.25,afade=t=out:st={length - tail:.2f}:d={tail}[out]")
    staged = target + ".tmp.wav"
    ffmpeg(*inputs, "-filter_complex", chain, "-map", "[out]", "-ac", "1", "-ar", "44100", staged)
    gain = -2.0 - peak_db(staged)
    ffmpeg("-i", staged, "-af", f"volume={gain:.2f}dB", "-c:a", "pcm_s16le", target)
    os.remove(staged)


# an old loudspeaker: nothing below 380 Hz or above 3.2 kHz, a honk around 1.4 kHz, driven into clipping
SPEAKER = ("highpass=f=380,highpass=f=380,lowpass=f=3200,lowpass=f=3200,equalizer=f=1400:t=q:w=1.3:g=7,"
           "acompressor=threshold=-26dB:ratio=8:attack=5:release=120:makeup=8,volume=8dB,asoftclip=type=hard:threshold=0.4")


# the narrator's voice: a little lower than the take (pitch only, the pace kept), the chest of an old man brought up,
# the hiss of the top end taken off
ELDER = ("asetrate=44100*0.93,aresample=44100,atempo=1/0.93,highpass=f=55,"
         "equalizer=f=120:t=q:w=1.0:g=3,equalizer=f=2500:t=q:w=1.5:g=1.5,lowpass=f=7500,"
         "acompressor=threshold=-22dB:ratio=3:attack=15:release=200:makeup=3")


def elder(source, target, lead=None):
    """The narrator: an old man telling the story close by, in an empty house. Full and low, a little room
    behind him, the faint crackle of an old recording and the drone underneath. Levels are relative to the voice."""
    reverb = stem("room_ir.wav", impulse)
    dry, room = target + ".dry.wav", target + ".room.wav"
    before = lead[1] if lead else 0.0
    ffmpeg("-i", source, "-af", f"{ELDER},volume=-6dB,adelay={int(before * 1000)}:all=1,apad=pad_dur=2.6", "-ac", "1", "-ar", "44100", dry)
    ffmpeg("-i", dry, "-i", reverb, "-filter_complex", "[0:a][1:a]afir=dry=1:wet=1:gtype=none,lowpass=f=3000,volume=-20dB[out]",
           "-map", "[out]", "-ac", "1", "-ar", "44100", room)
    layers = [(room, "", -13.0, False),
              (stem("crackle.wav", crackle), "highpass=f=700,lowpass=f=6500", -21.0, True),
              (os.path.join(AUDIO, "sfx", "amb_menu.wav"), "pan=mono|c0=0.5*c0+0.5*c1,lowpass=f=700", -24.0, True)]
    if lead:
        layers.append((os.path.join(AUDIO, "sfx", lead[0] + ".wav"), "pan=mono|c0=0.5*c0+0.5*c1", lead[2], False))
    mixdown(target, dry, layers)
    for path in (dry, room):
        os.remove(path)


def haunt(source, target, lead=None):
    """The narrator: a worn recording played through an old loudspeaker in an empty house. Narrow and overdriven,
    with a slap of echo, the room behind it, record crackle and static on top and a low drone underneath.
    Layer levels are relative to the voice."""
    reverb = stem("room_ir.wav", impulse)
    dry, room = target + ".dry.wav", target + ".room.wav"
    before = lead[1] if lead else 0.0
    ffmpeg("-i", source, "-af", f"{SPEAKER},aecho=0.85:0.75:85|170:0.38|0.2,volume=-8dB,adelay={int(before * 1000)}:all=1,apad=pad_dur=2.8",
           "-ac", "1", "-ar", "44100", dry)
    ffmpeg("-i", dry, "-i", reverb, "-filter_complex", "[0:a][1:a]afir=dry=1:wet=1:gtype=none,lowpass=f=3400,volume=-20dB[out]",
           "-map", "[out]", "-ac", "1", "-ar", "44100", room)
    layers = [(room, "", -7.0, False),
              (stem("crackle.wav", crackle), "highpass=f=500,lowpass=f=6500", -10.0, True),
              (os.path.join(AUDIO, "sfx", "loop_static.wav"), "highpass=f=400,lowpass=f=4500", -15.0, True),
              (os.path.join(AUDIO, "sfx", "amb_menu.wav"), "pan=mono|c0=0.5*c0+0.5*c1,lowpass=f=900", -22.0, True)]
    if lead:
        layers.append((os.path.join(AUDIO, "sfx", lead[0] + ".wav"), "pan=mono|c0=0.5*c0+0.5*c1", lead[2], False))
    mixdown(target, dry, layers)
    for path in (dry, room):
        os.remove(path)


def radio(source, target):
    """The broadcast: a valve set tuned not quite onto the station. The same loudspeaker, narrower still, the
    signal drifting in and out, static almost as loud as the voice and crackle on top."""
    dry = target + ".dry.wav"
    ffmpeg("-i", source, "-af", f"adelay=900:all=1,{SPEAKER},highpass=f=520,lowpass=f=2500,tremolo=f=0.4:d=0.6,vibrato=f=0.25:d=0.12,"
                                "volume=-8dB,apad=pad_dur=1.6", "-ac", "1", "-ar", "44100", dry)
    mixdown(target, dry, [(os.path.join(AUDIO, "sfx", "loop_static.wav"), "highpass=f=300,lowpass=f=5000", -5.0, True),
                          (stem("crackle.wav", crackle), "highpass=f=500,lowpass=f=6000", -7.0, True)], tail=0.8)
    os.remove(dry)


def speak(voice, text, raw, model=TTS_MODEL, stability=0.5, speed=None):
    speed = speed or (0.86 if voice == NARRATOR else 0.9)          # an old man takes his time
    settings = {"stability": stability, "similarity_boost": 0.8, "speed": speed}
    if model != "eleven_v3":
        settings["style"] = 0.25
    with open(raw, "wb") as handle:
        handle.write(post(f"/text-to-speech/{voice}?output_format=mp3_44100_128",
                          {"text": text, "model_id": model, "language_code": "id", "voice_settings": settings}))


# voice, model: the same line read by different voices, for choosing the narrator by ear
AUDITION_TEXT = ("Lampu minyak di nakas menyala, padahal bukan kamu yang menyalakannya. Pintu kamar terkunci dari luar. "
                 "Jendelanya berjeruji besi.")
AUDITION = {
    "A_bonaerwin": ("GmkWJneRwj7Dm7KM5NPf", "eleven_v4"),
    "B_eyang": ("tX4zpyB6s34no1FgD0Mm", "eleven_v4"),      # Eyang: old Indonesian man, deep and calm
}


def audition():
    folder = os.path.join(AUDIO, "audition")
    os.makedirs(folder, exist_ok=True)
    for name, (voice, model) in AUDITION.items():
        raw = os.path.join(AUDIO, "raw", f"audition_{name}.mp3")
        try:
            if not os.path.exists(raw):
                speak(voice, AUDITION_TEXT, raw, model)
            haunt(raw, os.path.join(folder, name + ".wav"))
            print(f"{name:16s} {seconds(os.path.join(folder, name + '.wav')):5.1f} s")
        except (RuntimeError, subprocess.CalledProcessError) as error:
            print(f"{name:16s} FAILED: {error}")


def make_sfx(name):
    prompt, length, loop, channels = SFX[name]
    raw = os.path.join(AUDIO, "raw", name + ".mp3")
    body = {"text": prompt, "duration_seconds": length, "prompt_influence": 0.45}
    if loop:
        body.update(loop=True, model_id="eleven_text_to_sound_v2")
    with open(raw, "wb") as handle:
        handle.write(post("/sound-generation?output_format=mp3_44100_192", body))
    to_wav(raw, os.path.join(AUDIO, "sfx", name + ".wav"), channels)


def seamless(path, overlap=5.0):
    """Make a stereo WAV loop without a seam: its last seconds fade into its first seconds, and the file is cut
    so that it ends where those first seconds ended."""
    import wave

    import numpy as np

    with wave.open(path, "rb") as source:
        rate, channels = source.getframerate(), source.getnchannels()
        data = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2").reshape(-1, channels).astype(np.float64)
    count = int(rate * overlap)
    ramp = np.linspace(0.0, 1.0, count)[:, None]
    body = data[count:].copy()
    body[-count:] = body[-count:] * (1.0 - ramp) + data[:count] * ramp
    with wave.open(path, "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(np.clip(body, -32768, 32767).astype("<i2").tobytes())


def make_music(name):
    prompt, length, loop = MUSIC[name]
    raw = os.path.join(AUDIO, "raw", name + ".mp3")
    with open(raw, "wb") as handle:
        handle.write(post("/music?output_format=mp3_44100_128",
                          {"prompt": prompt, "music_length_ms": int(length * 1000), "model_id": "music_v1", "force_instrumental": True}, timeout=600))
    staged = target(name) + ".loop.wav"
    ffmpeg("-i", raw, "-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le", staged)
    if loop:
        seamless(staged)
    to_wav(staged, target(name), 2)
    os.remove(staged)


def make_vo(name, fresh=True):
    voice, text, style = VO[name]
    raw = os.path.join(AUDIO, "raw", name + ".mp3")
    if fresh or not os.path.exists(raw):
        speak(voice, text, raw)
    if style == "radio":
        radio(raw, target(name))
    else:
        elder(raw, target(name), LEAD.get(name))


def target(name):
    return os.path.join(AUDIO, "sfx" if name in SFX else "music" if name in MUSIC else "vo", name + ".wav")


def main(argv):
    for folder in ("raw", "sfx", "vo", "music"):
        os.makedirs(os.path.join(AUDIO, folder), exist_ok=True)
    names = list(SFX) + list(MUSIC) + list(VO)
    if argv[:1] == ["audition"]:
        before = credits()
        audition()
        print(f"credits used by this run: {credits() - before}")
        return
    if argv[:1] == ["remix"]:
        for name in argv[1:] or list(VO):
            if name in MUSIC:       # redo the loop from the take already paid for
                staged = target(name) + ".loop.wav"
                ffmpeg("-i", os.path.join(AUDIO, "raw", name + ".mp3"), "-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le", staged)
                if MUSIC[name][2]:
                    seamless(staged)
                to_wav(staged, target(name), 2)
                os.remove(staged)
            else:
                make_vo(name, fresh=False)
            print(f"{name:18s} {seconds(target(name)):5.1f} s")
        return
    if argv[:1] == ["list"]:
        for name in names:
            path = target(name)
            print(f"{name:18s} {'%5.1f s' % seconds(path) if os.path.exists(path) else 'missing'}")
        return
    unknown = [name for name in argv if name not in names]
    if unknown:
        sys.exit(f"unknown clip: {', '.join(unknown)}")
    todo = argv or [name for name in names if not os.path.exists(target(name))]
    before = credits()
    for name in todo:
        try:
            (make_sfx if name in SFX else make_music if name in MUSIC else make_vo)(name)
            print(f"{name:18s} {seconds(target(name)):5.1f} s")
        except (RuntimeError, subprocess.CalledProcessError) as error:
            print(f"{name:18s} FAILED: {error}")
    print(f"credits used by this run: {credits() - before} (total used {credits()})")


if __name__ == "__main__":
    main(sys.argv[1:])
