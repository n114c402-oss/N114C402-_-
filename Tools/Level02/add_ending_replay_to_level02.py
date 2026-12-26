"""Switch on the replay question after the END picture of L_Level02 (UE 5.4).

Run inside the Unreal Editor with Play stopped, from the Cmd box; any level may be open:
  py "C:/Users/ziyue/Desktop/Project2DFinal/Tools/Level02/add_ending_replay_to_level02.py"

Adds the component BPC_EndingReplay to BP_Level02_GameMode and saves that blueprint.
No level and no other blueprint is changed. Safe to run again.
"""
import unreal

FOLDER = "/Game/Levels/Level02"
GAME_MODE, FLOW, POT = FOLDER + "/BP_Level02_GameMode", FOLDER + "/BPC_EndingReplay", FOLDER + "/BP_MagicPot"
PROMPT, FIRST_LEVEL = "/Game/Art/UI/WBP_ReplayPrompt", "/Game/Levels/L_Level01"

EAL = unreal.EditorAssetLibrary


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first (Esc), then run this again.")
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([FOLDER, "/Game/Art/UI"], True)
    for path in (GAME_MODE, FLOW, POT, PROMPT, FIRST_LEVEL):
        if not EAL.does_asset_exist(path):
            raise RuntimeError("Missing %s; nothing was changed." % path)
    if GAME_MODE in {p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()}:
        raise RuntimeError("Save %s first, then run this again; nothing was changed." % GAME_MODE)
    mode, flow = EAL.load_asset(GAME_MODE), EAL.load_blueprint_class(FLOW)
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = subsystem.k2_gather_subobject_data_for_blueprint(mode)
    parts = [lib.get_object(lib.get_data(h)) for h in handles]
    if any(p and p.get_class() == flow for p in parts):
        unreal.log("ENDING replay already on BP_Level02_GameMode; nothing changed")
        return
    handle, reason = subsystem.add_new_subobject(
        unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=flow, blueprint_context=mode))
    if not lib.is_handle_valid(handle):
        raise RuntimeError("Could not add the replay component: %s" % reason)
    subsystem.rename_subobject(handle, unreal.Text("EndingReplay"))
    unreal.BlueprintEditorLibrary.compile_blueprint(mode)
    if not EAL.save_loaded_asset(mode, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + GAME_MODE)
    unreal.log("ENDING done: replay added to BP_Level02_GameMode and saved. Press Play in L_Level02 to test.")


main()
