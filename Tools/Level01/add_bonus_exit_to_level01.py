"""Place the level exit (BP_Bonus_1) at the end of the road in L_Level01 (UE 5.4).

Run inside the Unreal Editor with L_Level01 open and Play stopped, from the Cmd box:
  py "C:/Users/ziyue/Desktop/Project2DFinal/Tools/Level01/add_bonus_exit_to_level01.py"
Adds this one actor and changes nothing else. Nothing is saved: check the result, then
press Ctrl+S. Safe to run again: an existing exit is kept where it is.
"""
import unreal

MAP = "/Game/Levels/L_Level01"
EXIT = "/Game/Levels/Level01/BP_Bonus_1"
FROM_EDGE = 190.0        # distance from the right end of the last ground piece
PAD_1_HALF_WIDTH = 189.0   # walkable half width of SPR_Pad_1 at scale 1

EAL = unreal.EditorAssetLibrary
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first (Esc), then run this again.")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_path_name().split(".")[0] != MAP:
        raise RuntimeError("Open L_Level01 first; nothing was changed.")
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(
        ["/Game/Levels", "/Game/Art/UI", "/Game/Art/Props/Bonus"], True)
    for path in (EXIT, "/Game/Art/UI/WBP_MissingItems", "/Game/Art/Props/Bonus/SPR_Bonus_1", "/Game/Levels/L_Level02"):
        if not EAL.does_asset_exist(path):
            raise RuntimeError("Missing %s; nothing was changed." % path)
    exit_class = EAL.load_blueprint_class(EXIT)
    actors = ACTORS.get_all_level_actors()
    found = [a for a in actors if a.get_class() == exit_class]
    if found:
        bonus = found[0]
        unreal.log("BONUS already in the level; nothing added")
    else:
        ground = [a for a in actors if isinstance(a, unreal.PaperSpriteActor) and str(a.get_folder_path()) == "Ground"]
        if not ground:
            raise RuntimeError("No Ground pieces found; nothing was changed.")
        last = max(ground, key=lambda a: a.get_actor_location().x)
        at = last.get_actor_location()     # pad sprites have their pivot on the walk surface
        x = at.x + PAD_1_HALF_WIDTH * abs(last.get_actor_scale3d().x) - FROM_EDGE
        with unreal.ScopedEditorTransaction("Add level exit"):     # one Ctrl+Z undoes it
            bonus = ACTORS.spawn_actor_from_class(exit_class, unreal.Vector(x, 0, at.z))
            if bonus is None:
                raise RuntimeError("Could not place the exit")
            bonus.set_actor_label("Bonus_1")
            bonus.set_folder_path("Gameplay")
    ACTORS.set_selected_level_actors([bonus])
    at = bonus.get_actor_location()
    unreal.log("BONUS done: %s at X=%.0f Y=%.0f Z=%.0f. Press Ctrl+S to save." % (bonus.get_actor_label(), at.x, at.y, at.z))


main()
