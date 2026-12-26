"""Make falling in L_Level01 use the normal death / respawn rules (UE 5.4).

Replaces the old fall trigger (BP_FallResetZone) with BP_FallRespawnZone, in the
same place and with the same size. A fall then costs all hearts like any death,
and the character comes back with 3 hearts, without reloading the map:
  - at the checkpoint, when it has been activated
  - otherwise where the character started the level
Run inside the Unreal Editor with L_Level01 open and Play stopped.
Nothing is saved: check the result, then press Ctrl+S. Safe to run again.
"""
import unreal

MAP = "/Game/Levels/L_Level01"
OLD_ZONE = "/Game/Levels/Level01/BP_FallResetZone"
ZONE = "/Game/Levels/Level01/BP_FallRespawnZone"
LOCATION = unreal.Vector(2600, 0, -700)      # only used when there is no old trigger
HALF_SIZE = unreal.Vector(6000, 500, 250)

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
    old_class = EAL.load_blueprint_class(OLD_ZONE) if EAL.does_asset_exist(OLD_ZONE) else None
    actors = ACTORS.get_all_level_actors()
    zones = [a for a in actors if a.get_class() == zone_class]
    old = [a for a in actors if old_class and a.get_class() == old_class]
    with unreal.ScopedEditorTransaction("Fall respawn trigger"):   # one Ctrl+Z undoes it
        if zones:
            zone = zones[0]
            unreal.log("FALLRESPAWN already in the level; nothing added")
        else:
            at, size = LOCATION, HALF_SIZE
            if old:
                at = old[0].get_actor_location()
                size = old[0].get_component_by_class(unreal.BoxComponent).get_scaled_box_extent()
            zone = ACTORS.spawn_actor_from_class(zone_class, at)
            if zone is None:
                raise RuntimeError("Could not place the trigger; nothing was changed.")
            zone.set_actor_label("FallRespawnZone")
            zone.set_folder_path("Hazards")
            zone.get_component_by_class(unreal.BoxComponent).set_editor_property("box_extent", size)
        for actor in old:   # both together would move the character twice
            unreal.log("FALLRESPAWN removed the old trigger " + actor.get_actor_label())
            ACTORS.destroy_actor(actor)
    ACTORS.set_selected_level_actors([zone])

    # The trigger must lie under everything the character can stand on.
    center, half = zone.get_actor_bounds(False)
    for actor in ACTORS.get_all_level_actors():
        if actor.get_folder_path() in ("Ground", "Platforms") or "Pad" in actor.get_class().get_name():
            mid, ext = actor.get_actor_bounds(True)
            if mid.z - ext.z < center.z + half.z or abs(mid.x - center.x) + ext.x > half.x:
                unreal.log_warning("FALLRESPAWN %s is not fully above the trigger" % actor.get_actor_label())
    unreal.log("FALLRESPAWN done: X %.0f to %.0f, top at Z=%.0f. Press Ctrl+S to save."
               % (center.x - half.x, center.x + half.x, center.z + half.z))


main()
