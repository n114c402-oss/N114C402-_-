"""Give Pink_Monster 3 hearts and make the spikes on Pad_2 / Pad_4 hurt (UE 5.4).

Run inside the Unreal Editor with L_Level01 open and Play stopped.
Adds the health component to BP_PinkMonster and one damage zone per spiked pad.
Nothing is saved: check the result, then use File > Save All. Safe to run again.
"""
import unreal

MAP = "/Game/Levels/L_Level01"
FOLDER = "/Game/Art/Characters/PinkMonster/Blueprints"
CHARACTER = FOLDER + "/BP_PinkMonster"
HEALTH = FOLDER + "/BPC_PinkMonsterHealth"
WIDGET = "/Game/Art/UI/WBP_PinkMonsterHealth"
ZONE = "/Game/Levels/Level01/BP_DamageZone"

# Spiked part of each pad, relative to its walk surface: left, right, bottom, top.
# The flat edges stay outside, so standing there is safe.
SPIKES = {"SPR_Pad_2": (-113, 142, 10, 120), "SPR_Pad_4": (-120, 130, 10, 130)}
ZONE_HALF_DEPTH = 100

EAL = unreal.EditorAssetLibrary
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def add_health_component():
    character = EAL.load_asset(CHARACTER)
    health = EAL.load_blueprint_class(HEALTH)
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = subsystem.k2_gather_subobject_data_for_blueprint(character)
    for handle in handles:
        component = lib.get_object(lib.get_data(handle))
        if component and component.get_class() == health:
            unreal.log("HEALTH component already on BP_PinkMonster")
            return
    params = unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=health, blueprint_context=character)
    handle, reason = subsystem.add_new_subobject(params)
    if not lib.is_handle_valid(handle):
        raise RuntimeError("Could not add the health component: %s" % reason)
    subsystem.rename_subobject(handle, unreal.Text("PinkMonsterHealth"))
    unreal.BlueprintEditorLibrary.compile_blueprint(character)
    unreal.log("HEALTH component added to BP_PinkMonster")


def add_damage_zones():
    zone_class = EAL.load_blueprint_class(ZONE)
    count = 0
    for pad in ACTORS.get_all_level_actors():
        if not isinstance(pad, unreal.PaperSpriteActor):
            continue
        sprite = pad.get_component_by_class(unreal.PaperSpriteComponent).get_sprite()
        if sprite is None or sprite.get_name() not in SPIKES:
            continue
        count += 1
        if any(child.get_class() == zone_class for child in pad.get_attached_actors()):
            unreal.log("HEALTH zone already on " + pad.get_actor_label())
            continue
        left, right, bottom, top = SPIKES[sprite.get_name()]
        at, scale = pad.get_actor_location(), pad.get_actor_scale3d()
        center = unreal.Vector(at.x + (left + right) / 2.0 * scale.x, at.y, at.z + (bottom + top) / 2.0 * scale.z)
        zone = ACTORS.spawn_actor_from_class(zone_class, center)
        zone.set_actor_label("Damage_" + pad.get_actor_label())
        zone.set_folder_path("Hazards")
        box = zone.get_component_by_class(unreal.BoxComponent)
        box.set_editor_property("box_extent", unreal.Vector(
            abs((right - left) / 2.0 * scale.x), ZONE_HALF_DEPTH, abs((top - bottom) / 2.0 * scale.z)))
        # Attached, so the zone follows when the pad is moved in the editor.
        rule = unreal.AttachmentRule.KEEP_WORLD
        zone.attach_to_actor(pad, "", rule, rule, rule, False)
        unreal.log("HEALTH zone added to " + pad.get_actor_label())
    if count == 0:
        unreal.log_warning("HEALTH no SPR_Pad_2 or SPR_Pad_4 in this level")


def main():
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("Stop Play first (Esc), then run this again.")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_path_name().split(".")[0] != MAP:
        raise RuntimeError("Open L_Level01 first; nothing was changed.")
    unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(
        [FOLDER, "/Game/Art/UI", "/Game/Levels/Level01"], True)
    for path in (CHARACTER, HEALTH, WIDGET, ZONE):
        if not EAL.does_asset_exist(path):
            raise RuntimeError("Missing %s; nothing was changed." % path)
    add_health_component()
    add_damage_zones()
    unreal.log("HEALTH done: use File > Save All to keep the changes")


main()
