"""Add the three collectibles and their progress HUD to L_Level01 (UE 5.4).

Run inside the Unreal Editor with L_Level01 open and Play stopped, from the Cmd box:
  py "C:/Users/ziyue/Desktop/Project2DFinal/Tools/Level01/add_collectibles_to_level01.py"

- places one BP_Collectible per item (an item already in the level is kept where it is)
- adds the BPC_CollectibleHUD component to BP_PinkMonster
- makes BP_CollectibleGameInstance the project's Game Instance; it remembers the
  collected items when the level is reloaded after a death (Config/DefaultEngine.ini)
The level and BP_PinkMonster are not saved: check the result, then use File > Save All.
Safe to run again.
"""
import os
import unreal

MAP = "/Game/Levels/L_Level01"
FOLDER = "/Game/Art/Props/Collectibles"
CHARACTER = "/Game/Art/Characters/PinkMonster/Blueprints/BP_PinkMonster"
COLLECTIBLE = FOLDER + "/BP_Collectible"
HUD = FOLDER + "/BPC_CollectibleHUD"
GAME_INSTANCE = FOLDER + "/BP_CollectibleGameInstance"
WIDGET = "/Game/Art/UI/WBP_CollectibleProgress"

# item id: (label, pad it floats above, offset along the pad)
ITEMS = {
    "PurplePotion": ("Collectible_01_PurplePotion", "Platform_01_Pad_1", 0),
    "SealedLetter": ("Collectible_02_SealedLetter", "Platform_05_Pad_2", 0),
    "LeatherWaterskin": ("Collectible_03_LeatherWaterskin", "Ground_09", 0),
}
HEIGHT = 75.0          # above the walk surface: the standing character touches it
PICKUP_RADIUS = 45.0

INI_SECTION = "[/Script/EngineSettings.GameMapsSettings]"

EAL = unreal.EditorAssetLibrary
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def plan_items(world):
    """Work out every position first, so a problem stops the script before any change."""
    actors = ACTORS.get_all_level_actors()
    collectible = EAL.load_blueprint_class(COLLECTIBLE)
    placed = {str(a.get_editor_property("ItemId")): a for a in actors if a.get_class() == collectible}
    todo = []
    for item, (label, pad_label, offset) in ITEMS.items():
        if item in placed:
            unreal.log("COLLECTIBLES %s already in the level; kept" % item)
            continue
        pads = [a for a in actors if a.get_actor_label() == pad_label]
        if not pads:
            raise RuntimeError("%s is not in the level; nothing was changed." % pad_label)
        at = pads[0].get_actor_location()   # pad sprites have their pivot on the walk surface
        spot = unreal.Vector(at.x + offset, 0, at.z + HEIGHT)
        blocked = unreal.SystemLibrary.sphere_overlap_actors(
            world, spot, PICKUP_RADIUS,
            [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1, unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY2], None, [])
        if blocked:
            raise RuntimeError("%s would be inside %s; nothing was changed."
                               % (item, ", ".join(a.get_actor_label() for a in blocked)))
        todo.append((item, label, spot))
    return collectible, todo


def place_items(collectible, todo):
    for item, label, spot in todo:
        actor = ACTORS.spawn_actor_from_class(collectible, spot)
        if actor is None:
            raise RuntimeError("Could not place " + item)
        actor.set_actor_label(label)
        actor.set_folder_path("Collectibles")
        actor.set_editor_property("ItemId", item)
        picture = actor.get_component_by_class(unreal.PaperSpriteComponent)
        picture.set_editor_property("source_sprite", EAL.load_asset("%s/SPR_%s" % (FOLDER, item)))


def add_hud_component():
    character = EAL.load_asset(CHARACTER)
    hud = EAL.load_blueprint_class(HUD)
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = subsystem.k2_gather_subobject_data_for_blueprint(character)
    for handle in handles:
        component = lib.get_object(lib.get_data(handle))
        if component and component.get_class() == hud:
            unreal.log("COLLECTIBLES HUD component already on BP_PinkMonster")
            return
    params = unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=hud, blueprint_context=character)
    handle, reason = subsystem.add_new_subobject(params)
    if not lib.is_handle_valid(handle):
        raise RuntimeError("Could not add the HUD component: %s" % reason)
    subsystem.rename_subobject(handle, unreal.Text("CollectibleHUD"))
    unreal.BlueprintEditorLibrary.compile_blueprint(character)
    unreal.log("COLLECTIBLES HUD component added to BP_PinkMonster")


def use_game_instance():
    path = "%s.%s_C" % (GAME_INSTANCE, GAME_INSTANCE.rsplit("/", 1)[1])
    settings = unreal.get_default_object(unreal.GameMapsSettings)
    current = settings.get_editor_property("game_instance_class").export_text().strip('"')
    if current not in ("", "None", "/Script/Engine.GameInstance", path):
        raise RuntimeError("The project already uses the Game Instance %s; it was not replaced." % current)
    # Now, for Play in this editor session...
    settings.set_editor_property("game_instance_class", unreal.SoftClassPath(path))
    # ...and in the project settings file, for the next start and packaged builds.
    ini = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_config_dir()), "DefaultEngine.ini")
    with open(ini, "rb") as f:
        raw = f.read()
    newline = b"\r\n" if b"\r\n" in raw else b"\n"
    lines = raw.split(newline)
    start = lines.index(INI_SECTION.encode())
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith(b"[")), len(lines))
    row = b"GameInstanceClass=" + path.encode()
    old = [i for i in range(start, end) if lines[i].startswith(b"GameInstanceClass=")]
    if old:
        lines[old[0]] = row
    else:
        lines.insert(start + 1, row)
    if newline.join(lines) != raw:
        with open(ini, "wb") as f:
            f.write(newline.join(lines))
    unreal.log("COLLECTIBLES Game Instance is " + path)


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first (Esc), then run this again.")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_path_name().split(".")[0] != MAP:
        raise RuntimeError("Open L_Level01 first; nothing was changed.")
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([FOLDER, "/Game/Art/UI"], True)
    needed = [CHARACTER, COLLECTIBLE, HUD, GAME_INSTANCE, WIDGET] + ["%s/SPR_%s" % (FOLDER, i) for i in ITEMS]
    for path in needed:
        if not EAL.does_asset_exist(path):
            raise RuntimeError("Missing %s; nothing was changed." % path)
    collectible, todo = plan_items(world)
    use_game_instance()
    add_hud_component()
    place_items(collectible, todo)
    found = [a for a in ACTORS.get_all_level_actors() if a.get_class() == collectible]
    for actor in found:
        at = actor.get_actor_location()
        unreal.log("COLLECTIBLES %s at X=%.0f Y=%.0f Z=%.0f" % (actor.get_actor_label(), at.x, at.y, at.z))
    if not any(a.get_class().get_name() == "BP_Checkpoint_C" for a in ACTORS.get_all_level_actors()):
        unreal.log_warning("COLLECTIBLES note: this level has no BP_Checkpoint")
    unreal.log("COLLECTIBLES done: %d of %d items in the level. Use File > Save All." % (len(found), len(ITEMS)))


main()
