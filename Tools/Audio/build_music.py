"""Create the background music assets (UE 5.4).

Already run for this project; add_music_to_levels.py connects them.
Creates new assets only and stops if one of them already exists. No level is changed.
Run it only as a commandlet (-run=pythonscript) with the editor closed.

music01.wav (MUSIC folder, only read) has sound from 0.60 s to 49.15 s and then 135 s of silence.
music01_loop.wav, written next to this script, is 0.60 s to 48.60 s of it: 24 bars of exactly
2 s, so the loop comes round on the beat. That file is what is imported.

/Game/Audio/Music/music01     the sound, looping
BP_MusicGameInstance          holds the one music player and MusicVolume; becomes the parent of
                              BP_PinkMonsterGameInstance. StartMusic does nothing while it plays.
BPC_BackgroundMusic           on BP_Level01_GameMode (BP_Level02_GameMode inherits it): calls
                              StartMusic when a level begins
"""
import array
import os
import sys
import wave
import unreal

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "Level02"))
from build_level02_timer import (
    COMPONENT, CORE, EAL, GAME, OBJECT, PROJECT, TOOLS, bp_class, create, event, links, save, set_on, static, t3d, valid)

FOLDER, SOUND, STATE, STARTER = "/Game/Audio/Music", "music01", "BP_MusicGameInstance", "BPC_BackgroundMusic"
SOURCE, LOOP = os.path.join(PROJECT, "MUSIC", "music01.wav"), os.path.join(HERE, "music01_loop.wav")
LOOP_START, LOOP_SECONDS, FADE_SECONDS = 0.6, 48.0, 0.005      # the short fade avoids a click at the cut
MUSIC_VOLUME = 0.4

GI = bp_class(FOLDER, STATE)
INSTANCE, WAVE, PLAYER = "/Script/Engine.GameInstance", "/Script/Engine.SoundBase", "/Script/Engine.AudioComponent"


def write_loop():
    with wave.open(SOURCE, "rb") as f:
        rate, channels = f.getframerate(), f.getnchannels()
        if f.getsampwidth() != 2:
            raise RuntimeError("Expected a 16-bit WAV")
        f.setpos(round(LOOP_START * rate))
        samples = array.array("h", f.readframes(round(LOOP_SECONDS * rate)))
    if len(samples) != round(LOOP_SECONDS * rate) * channels:
        raise RuntimeError("music01.wav is shorter than expected")
    fade = round(FADE_SECONDS * rate)
    for i in range(fade):
        for c in range(channels):
            at = len(samples) - (i + 1) * channels + c
            samples[at] = int(samples[at] * i / fade)
    with wave.open(LOOP, "wb") as f:
        f.setnchannels(channels)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(samples.tobytes())


def import_sound():
    task = unreal.AssetImportTask()
    task.set_editor_properties({
        "filename": LOOP, "destination_path": FOLDER, "destination_name": SOUND,
        "automated": True, "replace_existing": False, "save": False, "factory": unreal.SoundFactory()})
    TOOLS.import_asset_tasks([task])
    sound = EAL.load_asset(FOLDER + "/" + SOUND)
    if not isinstance(sound, unreal.SoundWave):
        raise RuntimeError("Import failed: " + LOOP)
    sound.set_editor_properties({
        "looping": True,
        # keeps its place instead of stopping when it cannot be heard, e.g. another window is in front
        "virtualization_mode": unreal.VirtualizationMode.PLAY_WHEN_SILENT})
    save(sound)
    return sound


def state_graph():
    g = t3d.Graph()
    g.node("StartMusic", "/Script/BlueprintGraph.K2Node_CustomEvent", (0, 0), ['CustomFunctionName="StartMusic"'],
           [("OutputDelegate", "out", "delegate"), ("then", "out", "exec")])
    g.get("P0", (0, 200), "MusicPlayer", PLAYER)
    valid(g, "HasPlayer", (200, 160))
    g.branch("IfPlayer", (300, 0))
    g.call("Playing", (520, 160), PLAYER, "IsPlaying", [("ReturnValue", "out", "bool")], pure=True)
    g.branch("IfPlaying", (560, 0))
    g.call("Again", (820, 60), PLAYER, "Play", [("StartTime", "in", "float", 'DefaultValue="0.0",')])
    g.get("Sound", (560, 400), "MusicSound", WAVE)
    g.get("Volume", (560, 480), "MusicVolume", "real")
    static(g, "Make", (820, 320), GAME, "CreateSound2D", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("Sound", "in", WAVE), ("VolumeMultiplier", "in", "float"),
        ("PitchMultiplier", "in", "float", 'DefaultValue="1.0",'), ("StartTime", "in", "float", 'DefaultValue="0.0",'),
        ("ConcurrencySettings", "in", "/Script/Engine.SoundConcurrency"),
        ("bPersistAcrossLevelTransition", "in", "bool", 'DefaultValue="true",'),
        ("bAutoDestroy", "in", "bool", 'DefaultValue="false",'), ("ReturnValue", "out", PLAYER)], pure=False)
    set_on(g, "Keep", (1140, 320), "MusicPlayer", PLAYER)
    valid(g, "WasMade", (1380, 480))
    g.branch("IfMade", (1400, 320))
    g.call("First", (1660, 320), PLAYER, "Play", [("StartTime", "in", "float", 'DefaultValue="0.0",')])
    links(g, ("StartMusic.then", "IfPlayer.execute"), ("P0.MusicPlayer", "HasPlayer.Object"), ("HasPlayer.ReturnValue", "IfPlayer.Condition"),
          ("IfPlayer.then", "IfPlaying.execute"), ("P0.MusicPlayer", "Playing.self"), ("Playing.ReturnValue", "IfPlaying.Condition"),
          ("IfPlaying.else", "Again.execute"), ("P0.MusicPlayer", "Again.self"),
          ("IfPlayer.else", "Make.execute"), ("Sound.MusicSound", "Make.Sound"), ("Volume.MusicVolume", "Make.VolumeMultiplier"),
          ("Make.then", "Keep.execute"), ("Make.ReturnValue", "Keep.MusicPlayer"), ("Keep.then", "IfMade.execute"),
          ("Keep.Output_Get", "WasMade.Object"), ("WasMade.ReturnValue", "IfMade.Condition"), ("IfMade.then", "First.execute"),
          ("Keep.Output_Get", "First.self"))
    # The player belongs to no level, so nothing else stops it when the game (or Play in the editor) ends.
    y = 760
    event(g, "Shutdown", (0, y), "ReceiveShutdown", owner=INSTANCE)
    g.get("P1", (0, y + 200), "MusicPlayer", PLAYER)
    valid(g, "StillThere", (200, y + 160))
    g.branch("IfThere", (300, y))
    g.call("Stop", (560, y), PLAYER, "Stop", [])
    links(g, ("Shutdown.then", "IfThere.execute"), ("P1.MusicPlayer", "StillThere.Object"), ("StillThere.ReturnValue", "IfThere.Condition"),
          ("IfThere.then", "Stop.execute"), ("P1.MusicPlayer", "Stop.self"))
    return g


def starter_graph():
    g = t3d.Graph()
    event(g, "Begin", (0, 0), "ReceiveBeginPlay")
    static(g, "Instance", (0, 160), GAME, "GetGameInstance", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("ReturnValue", "out", INSTANCE)])
    g.node("State", "/Script/BlueprintGraph.K2Node_DynamicCast", (260, 0), ['TargetType="%s"' % GI], [
        ("execute", "in", "exec"), ("then", "out", "exec"), ("CastFailed", "out", "exec"),
        ("Object", "in", OBJECT), ("AsBP Music Game Instance", "out", "raw:" + GI)])
    g.node("Start", "/Script/BlueprintGraph.K2Node_CallFunction", (560, 0), [
        'FunctionReference=(MemberParent="%s",MemberName="StartMusic")' % GI],
        [("execute", "in", "exec"), ("then", "out", "exec"), ("self", "in", "raw:" + GI)])
    links(g, ("Begin.then", "State.execute"), ("Instance.ReturnValue", "State.Object"), ("State.then", "Start.execute"),
          ("State.AsBP Music Game Instance", "Start.self"))
    return g


def main():
    for name in (SOUND, STATE, STARTER):
        if EAL.does_asset_exist(FOLDER + "/" + name):
            raise RuntimeError("%s/%s already exists; nothing was changed." % (FOLDER, name))
    write_loop()
    sound = import_sound()
    obj = '"object",PinSubCategoryObject="%s"'
    create(STATE, FOLDER, INSTANCE, {
        "MusicSound": (obj % (CORE % WAVE), 5), "MusicVolume": ('"real",PinSubCategory="double"', 5),
        "MusicPlayer": (obj % (CORE % PLAYER), 2053)},
        state_graph, {"MusicSound": sound, "MusicVolume": MUSIC_VOLUME}, "Music")
    create(STARTER, FOLDER, COMPONENT, {}, starter_graph, {}, "Music")
    unreal.log("MUSIC done")


if __name__ == "__main__":
    main()
