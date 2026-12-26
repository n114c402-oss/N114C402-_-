"""Place the Magic Pot at the end of L_Level02 (UE 5.4).

Run inside the Unreal Editor with L_Level02 open and Play stopped, from the Cmd box:
  py "C:/Users/ziyue/Desktop/Project2DFinal/Tools/Level02/add_magic_pot_to_level02.py"
Adds this one actor and changes nothing else. Nothing is saved: check the result, then
press Ctrl+S. Safe to run again: an existing pot is kept where it is.
"""
import unreal

MAP = "/Game/Levels/L_Level02"
POT = "/Game/Levels/Level02/BP_MagicPot"
FROM_EDGE = 170.0           # distance from the right end of the last platform
PAD_HALF_WIDTH = {"SPR_Pad_1": 189.0, "SPR_Pad_2": 189.0, "SPR_Pad_3": 204.0, "SPR_Pad_4": 189.0}   # walkable, at scale 1

EAL = unreal.EditorAssetLibrary
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first (Esc), then run this again.")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_path_name().split(".")[0] != MAP:
        raise RuntimeError("Open L_Level02 first; nothing was changed.")
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(
        ["/Game/Levels/Level02", "/Game/Art/UI", "/Game/Art/Props/MagicPot"], True)
    for path in (POT, "/Game/Art/UI/WBP_MagicPot", "/Game/Art/Props/MagicPot/SPR_MagicPot", "/Game/Art/Props/MagicPot/T_Treasure"):
        if not EAL.does_asset_exist(path):
            raise RuntimeError("Missing %s; nothing was changed." % path)
    pot_class = EAL.load_blueprint_class(POT)
    actors = ACTORS.get_all_level_actors()
    found = [a for a in actors if a.get_class() == pot_class]
    if found:
        pot = found[0]
        unreal.log("POT already in the level; nothing added")
    else:
        pads = []
        for actor in actors:
            if isinstance(actor, unreal.PaperSpriteActor):
                sprite = actor.get_component_by_class(unreal.PaperSpriteComponent).get_sprite()
                if sprite and sprite.get_name() in PAD_HALF_WIDTH:
                    pads.append((actor.get_actor_location().x, actor, PAD_HALF_WIDTH[sprite.get_name()]))
        if not pads:
            raise RuntimeError("No platforms found; nothing was changed.")
        _, last, half = max(pads, key=lambda p: p[0])
        at = last.get_actor_location()         # pad sprites have their pivot on the walk surface
        x = at.x + max(half * abs(last.get_actor_scale3d().x) - FROM_EDGE, 0)
        with unreal.ScopedEditorTransaction("Add Magic Pot"):     # one Ctrl+Z undoes it
            pot = ACTORS.spawn_actor_from_class(pot_class, unreal.Vector(x, 0, at.z))
            if pot is None:
                raise RuntimeError("Could not place the pot")
            pot.set_actor_label("Magic_Pot")
            pot.set_folder_path("Gameplay")
        unreal.log("POT placed on " + last.get_actor_label())
    ACTORS.set_selected_level_actors([pot])
    at = pot.get_actor_location()
    unreal.log("POT done: %s at X=%.0f Y=%.0f Z=%.0f. Press Ctrl+S to save." % (pot.get_actor_label(), at.x, at.y, at.z))


main()
