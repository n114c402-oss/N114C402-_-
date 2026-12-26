"""Set how often bombs fall in L_Level02 (UE 5.4).

Run inside the Unreal Editor with Play stopped, from the Cmd box; any level may be open:
  py "C:/Users/ziyue/Desktop/Project2DFinal/Tools/Level02/set_bomb_frequency.py"

One bomb falls every MIN_INTERVAL to MAX_INTERVAL seconds (at first this was 2.0 to 5.0).
To change it again, edit the two numbers below and run this again. BPC_BombSpawner and
BP_Level02_GameMode are saved. Nothing else about the bombs is changed.
"""
import unreal

MIN_INTERVAL, MAX_INTERVAL = 1.2, 2.8

FOLDER = "/Game/Levels/Level02"
SPAWNER, GAME_MODE = FOLDER + "/BPC_BombSpawner", FOLDER + "/BP_Level02_GameMode"
VALUES = {"MinInterval": MIN_INTERVAL, "MaxInterval": MAX_INTERVAL}

EAL = unreal.EditorAssetLibrary
LIB = unreal.SubobjectDataBlueprintFunctionLibrary


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first (Esc), then run this again.")
    if not 0 < MIN_INTERVAL <= MAX_INTERVAL:
        raise RuntimeError("MIN_INTERVAL must be above 0 and not above MAX_INTERVAL; nothing was changed.")
    for path in (SPAWNER, GAME_MODE):
        if not EAL.does_asset_exist(path):
            raise RuntimeError("Missing %s; nothing was changed." % path)
    dirty = {p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()}
    unsaved = [p for p in (SPAWNER, GAME_MODE) if p in dirty]
    if unsaved:
        raise RuntimeError("Save these first, then run this again; nothing was changed: " + ", ".join(unsaved))
    cls, mode = EAL.load_blueprint_class(SPAWNER), EAL.load_asset(GAME_MODE)
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    used = []
    for handle in subsystem.k2_gather_subobject_data_for_blueprint(mode):
        component = LIB.get_object(LIB.get_data(handle))
        if component and component.get_class() == cls and component not in used:
            used.append(component)
    if len(used) != 1:
        raise RuntimeError("Expected one bomb spawner on BP_Level02_GameMode, found %d; nothing was changed." % len(used))
    # The blueprint's defaults, and the copy on the game mode, which is the one the game uses.
    for where, target in (("BPC_BombSpawner", unreal.get_default_object(cls)), ("BP_Level02_GameMode", used[0])):
        old = [target.get_editor_property(n) for n in VALUES]
        for name, value in VALUES.items():
            target.set_editor_property(name, value)
        new = [target.get_editor_property(n) for n in VALUES]
        if any(abs(a - b) > 1e-6 for a, b in zip(new, VALUES.values())):
            raise RuntimeError("Could not set the interval on %s; nothing was saved." % where)
        unreal.log("BOMB %s: every %.1f-%.1f s -> %.1f-%.1f s" % (where, *old, *new))
    for path in (SPAWNER, GAME_MODE):
        if not EAL.save_loaded_asset(EAL.load_asset(path), only_if_is_dirty=False):
            raise RuntimeError("Could not save " + path)
    unreal.log("BOMB done: press Play in L_Level02 to test.")


main()
