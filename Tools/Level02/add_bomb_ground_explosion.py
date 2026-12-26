"""Let the bombs of L_Level02 explode when they land (UE 5.4).

Run inside the Unreal Editor with Play stopped, from the Cmd box; any level may be open:
  py "C:/Users/ziyue/Desktop/Project2DFinal/Tools/Level02/add_bomb_ground_explosion.py"

Adds the component BPC_BombGroundExplosion to BP_FallingBomb and saves that blueprint.
No level and no other blueprint is changed. Safe to run again.
"""
import unreal

FOLDER = "/Game/Levels/Level02"
BOMB, COMPONENT = FOLDER + "/BP_FallingBomb", FOLDER + "/BPC_BombGroundExplosion"

EAL = unreal.EditorAssetLibrary
LIB = unreal.SubobjectDataBlueprintFunctionLibrary


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first (Esc), then run this again.")
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([FOLDER], True)
    for path in (BOMB, COMPONENT):
        if not EAL.does_asset_exist(path):
            raise RuntimeError("Missing %s; nothing was changed." % path)
    if BOMB in {p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()}:
        raise RuntimeError("Save %s first, then run this again; nothing was changed." % BOMB)
    bomb, cls = EAL.load_asset(BOMB), EAL.load_blueprint_class(COMPONENT)
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)

    def present():
        found = (LIB.get_object(LIB.get_data(h)) for h in subsystem.k2_gather_subobject_data_for_blueprint(bomb))
        return any(c and c.get_class() == cls for c in found)

    if present():
        unreal.log("BOMB ground explosion already on BP_FallingBomb; nothing changed")
        return
    root = subsystem.k2_gather_subobject_data_for_blueprint(bomb)[0]
    handle, reason = subsystem.add_new_subobject(
        unreal.AddNewSubobjectParams(parent_handle=root, new_class=cls, blueprint_context=bomb))
    if not LIB.is_handle_valid(handle):
        raise RuntimeError("Could not add the component: %s" % reason)
    subsystem.rename_subobject(handle, unreal.Text("GroundExplosion"))
    unreal.BlueprintEditorLibrary.compile_blueprint(bomb)
    if not present():
        raise RuntimeError("The component is not on BP_FallingBomb; it was not saved.")
    if not EAL.save_loaded_asset(bomb, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + BOMB)
    unreal.log("BOMB ground explosion done: press Play in L_Level02 to test.")


main()
