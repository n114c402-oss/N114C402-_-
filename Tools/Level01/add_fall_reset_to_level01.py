"""Place the fall trigger (BP_FallResetZone) under L_Level01 (UE 5.4).

A character that falls into it is put back where it started the level.
Run inside the Unreal Editor with L_Level01 open and Play stopped.
Nothing is saved: check the result, then press Ctrl+S. Safe to run again.
"""
import unreal

MAP = "/Game/Levels/L_Level01"
ZONE = "/Game/Levels/Level01/BP_FallResetZone"
LOCATION = (2600, 0, -700)   # top edge at Z -450, below the lowest platform

EAL = unreal.EditorAssetLibrary
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first (Esc), then run this again.")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_path_name().split(".")[0] != MAP:
        raise RuntimeError("Open L_Level01 first; nothing was changed.")
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Game/Levels/Level01"], True)
    if not EAL.does_asset_exist(ZONE):
        raise RuntimeError("Missing %s; nothing was changed." % ZONE)
    zone_class = EAL.load_blueprint_class(ZONE)
    zones = [a for a in ACTORS.get_all_level_actors() if a.get_class() == zone_class]
    if zones:
        zone = zones[0]
        unreal.log("FALLRESET already in the level; nothing added")
    else:
        zone = ACTORS.spawn_actor_from_class(zone_class, unreal.Vector(*LOCATION))
        if zone is None:
            raise RuntimeError("Could not place the trigger")
        zone.set_actor_label("FallResetZone")
        zone.set_folder_path("Hazards")
    ACTORS.set_selected_level_actors([zone])
    at = zone.get_actor_location()
    unreal.log("FALLRESET done: %s at X=%.0f Y=%.0f Z=%.0f. Press Ctrl+S to save."
               % (zone.get_actor_label(), at.x, at.y, at.z))


main()
