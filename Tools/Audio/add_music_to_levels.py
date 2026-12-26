"""Play music01 in L_Level01 and L_Level02 with one player (UE 5.4).

Run inside the Unreal Editor with Play stopped, from the Cmd box; any level may be open:
  py "C:/Users/ziyue/Desktop/Project2DFinal/Tools/Audio/add_music_to_levels.py"

- BP_PinkMonsterGameInstance gets BP_MusicGameInstance as its parent, which adds the music
  player to the project's Game Instance (BP_CollectibleGameInstance inherits it)
- BP_Level01_GameMode gets the component BPC_BackgroundMusic (BP_Level02_GameMode inherits it)
- BP_CollectibleGameInstance gets the sound and volume of BP_MusicGameInstance: when its parent
  changes, the open editor leaves them empty there, and nothing would be heard
These three blueprints are saved. No level is changed. Safe to run again.
"""
import unreal

MUSIC = "/Game/Audio/Music"
SOUND, STATE, STARTER = MUSIC + "/music01", MUSIC + "/BP_MusicGameInstance", MUSIC + "/BPC_BackgroundMusic"
BASE = "/Game/Art/Characters/PinkMonster/Blueprints/BP_PinkMonsterGameInstance"
INSTANCE = "/Game/Art/Props/Collectibles/BP_CollectibleGameInstance"
MODE, MODE2 = "/Game/Levels/Level01/BP_Level01_GameMode", "/Game/Levels/Level02/BP_Level02_GameMode"

EAL = unreal.EditorAssetLibrary
BEL = unreal.BlueprintEditorLibrary
LIB = unreal.SubobjectDataBlueprintFunctionLibrary
is_child = unreal.MathLibrary.class_is_child_of


def extend_game_instance():
    bp, child, parent = EAL.load_asset(BASE), EAL.load_asset(INSTANCE), EAL.load_blueprint_class(STATE)
    if is_child(bp.generated_class(), parent):
        unreal.log("MUSIC Game Instance already extended")
        return
    BEL.reparent_blueprint(bp, parent)
    BEL.compile_blueprint(bp)
    BEL.compile_blueprint(child)
    if not is_child(child.generated_class(), parent):
        raise RuntimeError("Could not extend the Game Instance; nothing was saved.")
    unreal.log("MUSIC Game Instance extended")


def fill_defaults():
    """Values equal to the parent's are saved as inherited, so MusicVolume stays adjustable in one place."""
    source = unreal.get_default_object(EAL.load_blueprint_class(STATE))
    for path in (BASE, INSTANCE):
        target = unreal.get_default_object(EAL.load_blueprint_class(path))
        if target.get_editor_property("MusicSound") is None:
            for name in ("MusicSound", "MusicVolume"):
                target.set_editor_property(name, source.get_editor_property(name))
            unreal.log("MUSIC sound and volume filled in on " + path)
        sound, volume = target.get_editor_property("MusicSound"), target.get_editor_property("MusicVolume")
        if sound is None or volume <= 0:
            raise RuntimeError("%s has no music sound or volume; nothing was saved." % path)
        unreal.log("MUSIC %s: %s, volume %.2f" % (path.rsplit("/", 1)[1], sound.get_name(), volume))


def add_starter():
    mode, cls = EAL.load_asset(MODE), EAL.load_blueprint_class(STARTER)
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = subsystem.k2_gather_subobject_data_for_blueprint(mode)
    for handle in handles:
        component = LIB.get_object(LIB.get_data(handle))
        if component and component.get_class() == cls:
            unreal.log("MUSIC component already on BP_Level01_GameMode")
            return
    handle, reason = subsystem.add_new_subobject(
        unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=cls, blueprint_context=mode))
    if not LIB.is_handle_valid(handle):
        raise RuntimeError("Could not add the music component: %s" % reason)
    subsystem.rename_subobject(handle, unreal.Text("BackgroundMusic"))
    BEL.compile_blueprint(mode)
    unreal.log("MUSIC component added to BP_Level01_GameMode")


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first (Esc), then run this again.")
    needed = (SOUND, STATE, STARTER, BASE, INSTANCE, MODE, MODE2)
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(sorted({p.rsplit("/", 1)[0] for p in needed}), True)
    for path in needed:
        if not EAL.does_asset_exist(path):
            raise RuntimeError("Missing %s; nothing was changed." % path)
    dirty = {p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()}
    unsaved = [p for p in (BASE, INSTANCE, MODE, MODE2) if p in dirty]
    if unsaved:
        raise RuntimeError("Save these first, then run this again; nothing was changed: " + ", ".join(unsaved))
    if not is_child(EAL.load_blueprint_class(MODE2), EAL.load_blueprint_class(MODE)):
        raise RuntimeError("BP_Level02_GameMode is no longer a child of BP_Level01_GameMode; nothing was changed.")
    extend_game_instance()
    add_starter()
    fill_defaults()
    for path in (BASE, INSTANCE, MODE):
        if not EAL.save_loaded_asset(EAL.load_asset(path), only_if_is_dirty=False):
            raise RuntimeError("Could not save " + path)
        unreal.log("MUSIC saved " + path)
    unreal.log("MUSIC done: press Play in L_Level01 to test.")


main()
