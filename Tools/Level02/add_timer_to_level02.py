"""Connect the 60 second countdown of L_Level02 (UE 5.4).

Run inside the Unreal Editor with Play stopped, from the Cmd box; any level may be open:
  py "C:/Users/ziyue/Desktop/Project2DFinal/Tools/Level02/add_timer_to_level02.py"

- BP_CollectibleGameInstance gets BP_PinkMonsterGameInstance as its parent, which adds
  SavedHealth next to the collected items
- BP_PinkMonster gets the component BPC_HealthCarry
- BP_Level02_GameMode gets the component BPC_Level02Timer
These three blueprints are saved. No level is changed. Safe to run again.
"""
import unreal

PINK = "/Game/Art/Characters/PinkMonster/Blueprints"
CHARACTER, CARRY, STATE = PINK + "/BP_PinkMonster", PINK + "/BPC_HealthCarry", PINK + "/BP_PinkMonsterGameInstance"
GAME_INSTANCE = "/Game/Art/Props/Collectibles/BP_CollectibleGameInstance"
GAME_MODE, TIMER = "/Game/Levels/Level02/BP_Level02_GameMode", "/Game/Levels/Level02/BPC_Level02Timer"
WIDGET = "/Game/Art/UI/WBP_Level02Timer"
CHANGED = (GAME_INSTANCE, CHARACTER, GAME_MODE)

EAL = unreal.EditorAssetLibrary
BEL = unreal.BlueprintEditorLibrary


def add_component(blueprint_path, component_path, name):
    bp, cls = EAL.load_asset(blueprint_path), EAL.load_blueprint_class(component_path)
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = subsystem.k2_gather_subobject_data_for_blueprint(bp)
    for handle in handles:
        component = lib.get_object(lib.get_data(handle))
        if component and component.get_class() == cls:
            unreal.log("TIMER %s already on %s" % (name, bp.get_name()))
            return
    handle, reason = subsystem.add_new_subobject(
        unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=cls, blueprint_context=bp))
    if not lib.is_handle_valid(handle):
        raise RuntimeError("Could not add %s: %s" % (name, reason))
    subsystem.rename_subobject(handle, unreal.Text(name))
    BEL.compile_blueprint(bp)
    unreal.log("TIMER %s added to %s" % (name, bp.get_name()))


def extend_game_instance():
    bp, parent = EAL.load_asset(GAME_INSTANCE), EAL.load_blueprint_class(STATE)
    if unreal.MathLibrary.class_is_child_of(bp.generated_class(), parent):
        unreal.log("TIMER Game Instance already extended")
        return
    BEL.reparent_blueprint(bp, parent)
    BEL.compile_blueprint(bp)
    if not unreal.MathLibrary.class_is_child_of(bp.generated_class(), parent):
        raise RuntimeError("Could not extend " + GAME_INSTANCE)
    unreal.log("TIMER Game Instance extended with SavedHealth")


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first (Esc), then run this again.")
    folders = sorted({p.rsplit("/", 1)[0] for p in (CHARACTER, GAME_INSTANCE, GAME_MODE, WIDGET)})
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(folders, True)
    for path in CHANGED + (CARRY, STATE, TIMER, WIDGET):
        if not EAL.does_asset_exist(path):
            raise RuntimeError("Missing %s; nothing was changed." % path)
    dirty = {p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()}
    unsaved = [p for p in CHANGED if p in dirty]
    if unsaved:
        raise RuntimeError("Save these first, then run this again; nothing was changed: " + ", ".join(unsaved))
    extend_game_instance()
    add_component(CHARACTER, CARRY, "HealthCarry")
    add_component(GAME_MODE, TIMER, "Level02Timer")
    for path in CHANGED:
        if not EAL.save_loaded_asset(EAL.load_asset(path), only_if_is_dirty=False):
            raise RuntimeError("Could not save " + path)
        unreal.log("TIMER saved " + path)
    unreal.log("TIMER done: press Play in L_Level01 or L_Level02 to test.")


main()
