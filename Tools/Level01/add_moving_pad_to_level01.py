"""Place one moving platform (BP_MovingPad_3) in L_Level01 (UE 5.4).

Run inside the Unreal Editor with L_Level01 open and Play stopped.
Nothing is saved: check the result, then press Ctrl+S. Safe to run again:
an existing moving platform is kept where it is.
"""
import unreal

MAP = "/Game/Levels/L_Level01"
PAD = "/Game/Art/Platforms/BP_MovingPad_3"
LOCATION = (3850, -40, 440)   # up and right of Platform_06_Pad_3

EAL = unreal.EditorAssetLibrary
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first (Esc), then run this again.")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_path_name().split(".")[0] != MAP:
        raise RuntimeError("Open L_Level01 first; nothing was changed.")
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Game/Art/Platforms"], True)
    if not EAL.does_asset_exist(PAD):
        raise RuntimeError("Missing %s; nothing was changed." % PAD)
    pad_class = EAL.load_blueprint_class(PAD)
    pads = [a for a in ACTORS.get_all_level_actors() if a.get_class() == pad_class]
    if pads:
        pad = pads[0]
        unreal.log("MOVINGPAD already in the level; nothing added")
    else:
        pad = ACTORS.spawn_actor_from_class(pad_class, unreal.Vector(*LOCATION))
        if pad is None:
            raise RuntimeError("Could not place the platform")
        pad.set_actor_label("MovingPlatform_01_Pad_3")
        pad.set_folder_path("Platforms")
    ACTORS.set_selected_level_actors([pad])
    at = pad.get_actor_location()
    unreal.log("MOVINGPAD done: %s at X=%.0f Y=%.0f Z=%.0f, moves X %.0f to %.0f. Press Ctrl+S to save."
               % (pad.get_actor_label(), at.x, at.y, at.z, at.x - 150, at.x + 150))


main()
