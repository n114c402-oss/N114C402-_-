"""After NO, let the Magic Pot ask "replay?" again when it is touched again (UE 5.4).

Run inside the Unreal Editor with Play stopped, from the Cmd box; any level may be open:
  py "C:/Users/ziyue/Desktop/Project2DFinal/Tools/Level02/switch_to_replay_again.py"

On BP_Level02_GameMode: BPC_EndingReplay is replaced by BPC_EndingReplayAgain, and that
blueprint is saved. No level and no other blueprint is changed. Safe to run again.
"""
import unreal

FOLDER = "/Game/Levels/Level02"
GAME_MODE, OLD, NEW = FOLDER + "/BP_Level02_GameMode", FOLDER + "/BPC_EndingReplay", FOLDER + "/BPC_EndingReplayAgain"
PROMPT = "/Game/Art/UI/WBP_ReplayPrompt"

EAL = unreal.EditorAssetLibrary
LIB = unreal.SubobjectDataBlueprintFunctionLibrary


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first (Esc), then run this again.")
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([FOLDER, "/Game/Art/UI"], True)
    for path in (GAME_MODE, NEW, PROMPT):
        if not EAL.does_asset_exist(path):
            raise RuntimeError("Missing %s; nothing was changed." % path)
    if GAME_MODE in {p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()}:
        raise RuntimeError("Save %s first, then run this again; nothing was changed." % GAME_MODE)
    mode, new = EAL.load_asset(GAME_MODE), EAL.load_blueprint_class(NEW)
    old = EAL.load_blueprint_class(OLD) if EAL.does_asset_exist(OLD) else None
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)

    def handles(cls):
        found = []
        for h in subsystem.k2_gather_subobject_data_for_blueprint(mode):
            component = LIB.get_object(LIB.get_data(h))
            if cls and component and component.get_class() == cls and not any(LIB.get_object(LIB.get_data(f)) == component for f in found):
                found.append(h)
        return found

    outdated = handles(old)
    if handles(new) and not outdated:
        unreal.log("ENDING already switched; nothing changed")
        return
    root = subsystem.k2_gather_subobject_data_for_blueprint(mode)[0]
    if not handles(new):
        handle, reason = subsystem.add_new_subobject(
            unreal.AddNewSubobjectParams(parent_handle=root, new_class=new, blueprint_context=mode))
        if not LIB.is_handle_valid(handle):
            raise RuntimeError("Could not add the new component: %s" % reason)
        subsystem.rename_subobject(handle, unreal.Text("EndingReplayAgain"))
    for handle in outdated:
        subsystem.delete_subobject(root, handle, mode)
    unreal.BlueprintEditorLibrary.compile_blueprint(mode)
    if len(handles(new)) != 1 or handles(old):
        raise RuntimeError("The switch is not complete; BP_Level02_GameMode was not saved. Close it without saving.")
    if not EAL.save_loaded_asset(mode, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + GAME_MODE)
    unreal.log("ENDING switched: BP_Level02_GameMode saved. After NO, touching the pot asks again.")


main()
