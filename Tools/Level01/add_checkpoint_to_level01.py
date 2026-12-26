"""Place the single checkpoint (BP_Checkpoint) in L_Level01 (UE 5.4).

Run inside the Unreal Editor with L_Level01 open and Play stopped.
Nothing is saved: check the result, then press Ctrl+S. Safe to run again:
an existing checkpoint is kept where it is, and a second one is never added.
"""
import unreal

MAP = "/Game/Levels/L_Level01"
CHECKPOINT = "/Game/Levels/Level01/BP_Checkpoint"
WIDGET = "/Game/Art/UI/WBP_CheckpointOK"
PLATFORM = "Platform_05_Pad_1"   # static, no spikes, middle of the level

EAL = unreal.EditorAssetLibrary
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first (Esc), then run this again.")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_path_name().split(".")[0] != MAP:
        raise RuntimeError("Open L_Level01 first; nothing was changed.")
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(
        ["/Game/Levels/Level01", "/Game/Art/UI"], True)
    for path in (CHECKPOINT, WIDGET):
        if not EAL.does_asset_exist(path):
            raise RuntimeError("Missing %s; nothing was changed." % path)
    actors = ACTORS.get_all_level_actors()
    checkpoint_class = EAL.load_blueprint_class(CHECKPOINT)
    found = [a for a in actors if a.get_class() == checkpoint_class]
    if found:
        checkpoint = found[0]
        unreal.log("CHECKPOINT already in the level; nothing added")
    else:
        platforms = [a for a in actors if a.get_actor_label() == PLATFORM]
        if not platforms:
            raise RuntimeError("%s is not in the level; nothing was changed." % PLATFORM)
        at = platforms[0].get_actor_location()   # pad sprites have their pivot on the walk surface
        checkpoint = ACTORS.spawn_actor_from_class(checkpoint_class, unreal.Vector(at.x - 40, 0, at.z))
        if checkpoint is None:
            raise RuntimeError("Could not place the checkpoint")
        checkpoint.set_actor_label("Checkpoint_01")
        checkpoint.set_folder_path("Gameplay")
    ACTORS.set_selected_level_actors([checkpoint])
    at = checkpoint.get_actor_location()
    unreal.log("CHECKPOINT done: %s at X=%.0f Y=%.0f Z=%.0f. Press Ctrl+S to save."
               % (checkpoint.get_actor_label(), at.x, at.y, at.z))


main()
