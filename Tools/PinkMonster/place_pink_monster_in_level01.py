"""Replace the player in L_Level01 with BP_PinkMonster.

Run inside the Unreal Editor: Tools > Execute Python Script.
Sets the double jump and walk animation, then replaces the player actor.
Nothing else in the level changes; safe to run again.
"""
import unreal

CHARACTER = "/Game/Art/Characters/PinkMonster/Blueprints/BP_PinkMonster"
ANIM = "/Game/Art/Characters/PinkMonster/Blueprints/BPC_PinkMonsterAnim"
MAP = "/Game/Levels/L_Level01"
GAME_MODE = "/Game/Levels/Level01/BP_Level01_GameMode"
CAPSULE_HALF_HEIGHT = 63.0
CAMERA_DISTANCE = 900.0
JUMP_COUNT = 2              # 2 = double jump
RUN_THRESHOLD = 100000.0    # speed that switches Walk to Run; this high means always Walk

EAL = unreal.EditorAssetLibrary
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LEVELS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def save(asset):
    if not EAL.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + asset.get_path_name())
    unreal.log("PINK saved: " + asset.get_path_name())

def main():
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(["/Game/Art/Characters/PinkMonster/Blueprints"], True)
    character = EAL.load_asset(CHARACTER)
    if character is None:
        raise RuntimeError("Missing " + CHARACTER)
    anim = EAL.load_asset(ANIM)
    unreal.get_default_object(anim.generated_class()).set_editor_property("RunThreshold", RUN_THRESHOLD)
    unreal.BlueprintEditorLibrary.compile_blueprint(anim)
    save(anim)
    # The component inside BP_PinkMonster keeps its own copy of the value.
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    for handle in unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem).k2_gather_subobject_data_for_blueprint(character):
        component = lib.get_object(lib.get_data(handle))
        if component and component.get_class() == anim.generated_class():
            component.set_editor_property("RunThreshold", RUN_THRESHOLD)
    unreal.get_default_object(character.generated_class()).set_editor_property("jump_max_count", JUMP_COUNT)
    unreal.BlueprintEditorLibrary.compile_blueprint(character)
    save(character)
    # Optional: the placed player is possessed directly, so the level works without this.
    mode = EAL.load_asset(GAME_MODE)
    unreal.get_default_object(mode.generated_class()).set_editor_property("default_pawn_class", character.generated_class())
    if not EAL.save_loaded_asset(mode, only_if_is_dirty=False):
        unreal.log_warning("PINK GameMode is locked by another editor; skipped")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_path_name().split(".")[0] != MAP and not LEVELS.load_level(MAP):
        raise RuntimeError("Could not open " + MAP)
    for actor in ACTORS.get_all_level_actors():
        if isinstance(actor, unreal.Character):
            unreal.log("PINK replacing in level: " + actor.get_actor_label())
            ACTORS.destroy_actor(actor)
    actor = ACTORS.spawn_actor_from_class(character.generated_class(), unreal.Vector(0, 0, CAPSULE_HALF_HEIGHT + 5), unreal.Rotator())
    actor.set_actor_label("Player_PinkMonster")
    actor.set_folder_path("Gameplay")
    actor.set_editor_property("auto_possess_player", unreal.AutoReceiveInput.PLAYER0)
    actor.set_editor_property("jump_max_count", JUMP_COUNT)
    animator = actor.get_component_by_class(anim.generated_class())
    animator.set_editor_property("RunThreshold", RUN_THRESHOLD)
    arm = actor.get_component_by_class(unreal.SpringArmComponent)
    arm.set_editor_property("target_arm_length", CAMERA_DISTANCE)
    arm.set_editor_property("do_collision_test", False)
    cam = actor.get_component_by_class(unreal.CameraComponent)
    cam.set_editor_property("constrain_aspect_ratio", True)
    cam.set_editor_property("aspect_ratio", 16.0 / 9.0)
    move = actor.get_component_by_class(unreal.CharacterMovementComponent)
    move.set_editor_property("constrain_to_plane", True)
    move.set_editor_property("plane_constraint_axis_setting", unreal.PlaneConstraintAxisSetting.Y)
    if not LEVELS.save_current_level():
        raise RuntimeError("Could not save the map")
    unreal.log("PINK saved: " + MAP)
    if not LEVELS.load_level(MAP):
        raise RuntimeError("Could not reload " + MAP)
    players = [a for a in ACTORS.get_all_level_actors() if isinstance(a, unreal.Character)]
    anim_class = EAL.load_blueprint_class(ANIM)
    if (len(players) != 1 or players[0].get_class() != EAL.load_blueprint_class(CHARACTER)
            or players[0].get_editor_property("jump_max_count") != JUMP_COUNT
            or players[0].get_component_by_class(anim_class).get_editor_property("RunThreshold") != RUN_THRESHOLD):
        raise RuntimeError("The saved level does not have the expected player settings")
    unreal.log("PINK done: saved level verified")


main()
