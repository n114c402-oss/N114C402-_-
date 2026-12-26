"""Let Pink_Monster play its hurt animation when spikes or bombs take a heart (UE 5.4).

Run inside the Unreal Editor with Play stopped, from the Cmd box; any level may be open:
  py "C:/Users/ziyue/Desktop/Project2DFinal/Tools/PinkMonster/add_hurt_to_pink_monster.py"

Adds the component BPC_PinkMonsterHurt to BP_PinkMonster and saves that blueprint.
No level and no other blueprint is changed. Safe to run again.
"""
import unreal

FOLDER = "/Game/Art/Characters/PinkMonster/Blueprints"
CHARACTER, HURT = FOLDER + "/BP_PinkMonster", FOLDER + "/BPC_PinkMonsterHurt"

EAL = unreal.EditorAssetLibrary


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first (Esc), then run this again.")
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([FOLDER], True)
    for path in (CHARACTER, HURT):
        if not EAL.does_asset_exist(path):
            raise RuntimeError("Missing %s; nothing was changed." % path)
    if CHARACTER in {p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()}:
        raise RuntimeError("Save %s first, then run this again; nothing was changed." % CHARACTER)
    character, hurt = EAL.load_asset(CHARACTER), EAL.load_blueprint_class(HURT)
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = subsystem.k2_gather_subobject_data_for_blueprint(character)
    parts = [lib.get_object(lib.get_data(h)) for h in handles]
    if any(p and p.get_class() == hurt for p in parts):
        unreal.log("HURT already on BP_PinkMonster; nothing changed")
        return
    handle, reason = subsystem.add_new_subobject(
        unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=hurt, blueprint_context=character))
    if not lib.is_handle_valid(handle):
        raise RuntimeError("Could not add the component: %s" % reason)
    subsystem.rename_subobject(handle, unreal.Text("PinkMonsterHurt"))
    unreal.BlueprintEditorLibrary.compile_blueprint(character)
    if not EAL.save_loaded_asset(character, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + CHARACTER)
    unreal.log("HURT done: component added to BP_PinkMonster and saved. Press Play to test.")


main()
