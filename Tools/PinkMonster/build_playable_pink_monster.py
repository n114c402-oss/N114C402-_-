"""Create the playable Pink_Monster blueprints (UE 5.4). Already run for this project.

place_pink_monster_in_level01.py then puts the character in L_Level01.

BPC_PinkMonsterAnim  picks Idle/Walk/Run/Jump from the owner's movement
BP_PinkMonster       child of BP_ThirdPersonCharacter: same input and movement, 2D look
Existing blueprints are left untouched; the script stops if its own already exist.
"""
import os
import sys
import tempfile
import unreal

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pink_monster_anim_graph as graph

ROOT = "/Game/Art/Characters/PinkMonster"
FOLDER = ROOT + "/Blueprints"
CHARACTER = FOLDER + "/BP_PinkMonster"
PARENT = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"

SPRITE_SCALE = 4.5        # matches the on-screen pixel size of the background
CAPSULE_HALF_HEIGHT = 63.0
CAPSULE_RADIUS = 35.0
MOVE_THRESHOLD = 10.0     # slower than this is Idle
RUN_THRESHOLD = 300.0     # faster than this is Run

EAL = unreal.EditorAssetLibrary
BEL = unreal.BlueprintEditorLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LEVELS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


@unreal.uclass()
class PinkMonsterImportHolder(unreal.Actor):
    held = unreal.uproperty(unreal.Object)


def save(asset):
    if not EAL.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + asset.get_path_name())
    unreal.log("PINK saved: " + asset.get_path_name())


def book(name):
    asset = EAL.load_asset("%s/Flipbooks/FB_PinkMonster_%s" % (ROOT, name))
    if asset is None:
        raise RuntimeError("Missing flipbook " + name)
    return asset


def build_anim_component():
    path = os.path.join(tempfile.gettempdir(), "pink_monster_anim_t3d")   # no extension: see ULevelFactory
    with open(path, "w", encoding="utf-8") as f:
        f.write(graph.t3d(PinkMonsterImportHolder.static_class().get_path_name()))
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(world, 'MAP IMPORTADD FILE="%s"' % path.replace("\\", "/"))
    os.remove(path)
    holders = [a for a in ACTORS.get_all_level_actors() if isinstance(a, PinkMonsterImportHolder)]
    if not holders or holders[0].get_editor_property("held") is None:
        raise RuntimeError("The animation graph could not be imported")
    bp = TOOLS.duplicate_asset(graph.BP, FOLDER, holders[0].get_editor_property("held"))
    BEL.compile_blueprint(bp)
    cdo = unreal.get_default_object(bp.generated_class())
    for var in graph.BOOK_VARS:
        BEL.set_blueprint_variable_instance_editable(bp, var, True)
        cdo.set_editor_property(var, book(var.replace("Flipbook", "")))
    cdo.set_editor_property("MoveThreshold", MOVE_THRESHOLD)
    cdo.set_editor_property("RunThreshold", RUN_THRESHOLD)
    save(bp)
    return bp


def add_component(bp, parent_handle, cls, name):
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    params = unreal.AddNewSubobjectParams(parent_handle=parent_handle, new_class=cls, blueprint_context=bp)
    handle, reason = subsystem.add_new_subobject(params)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    if not lib.is_handle_valid(handle):
        raise RuntimeError("Could not add %s: %s" % (name, reason))
    subsystem.rename_subobject(handle, unreal.Text(name))
    return lib.get_object(lib.get_data(handle))


def build_character(anim_bp):
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", EAL.load_blueprint_class(PARENT))
    bp = TOOLS.create_asset("BP_PinkMonster", FOLDER, unreal.Blueprint, factory)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem).k2_gather_subobject_data_for_blueprint(bp)
    capsule = next(h for h in handles if isinstance(lib.get_object(lib.get_data(h)), unreal.CapsuleComponent))

    sprite = add_component(bp, capsule, unreal.PaperFlipbookComponent, "PinkMonsterSprite")
    sprite.set_editor_property("source_flipbook", book("Idle"))
    sprite.set_editor_property("relative_location", unreal.Vector(0, 0, -CAPSULE_HALF_HEIGHT - 2))
    sprite.set_editor_property("relative_scale3d", unreal.Vector(SPRITE_SCALE, SPRITE_SCALE, SPRITE_SCALE))
    sprite.set_editor_property("absolute_rotation", True)   # always faces the side-on camera
    sprite.set_editor_property("cast_shadow", False)
    sprite.set_collision_profile_name("NoCollision")
    add_component(bp, handles[0], anim_bp.generated_class(), "PinkMonsterAnim")

    BEL.compile_blueprint(bp)
    cdo = unreal.get_default_object(bp.generated_class())
    cdo.get_editor_property("mesh").set_editor_property("visible", False)
    body = cdo.get_editor_property("capsule_component")
    body.set_editor_property("capsule_half_height", CAPSULE_HALF_HEIGHT)
    body.set_editor_property("capsule_radius", CAPSULE_RADIUS)
    BEL.compile_blueprint(bp)
    save(bp)
    return bp


def main():
    for path in (CHARACTER, FOLDER + "/" + graph.BP):
        if EAL.does_asset_exist(path):
            raise RuntimeError(path + " already exists; nothing was changed.")
    for path in (PARENT,):
        if not EAL.does_asset_exist(path):
            raise RuntimeError("Missing " + path)
    build_character(build_anim_component())
    unreal.log("PINK done")


main()