"""Build L_Level02 for Project2DFinal (UE 5.4, Paper2D): background and floors only.

Creates new assets only; the script stops if the map already exists.
Pad sprites, Pink_Monster and the camera setup are reused from Level 1, unchanged.
"""
import os
import unreal

PROJECT = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
BG_SOURCE = os.path.join(PROJECT, "ART", "background 2")
BG_DIR = "/Game/Art/Backgrounds/Level02"
SUPPORT = "/Game/Levels/Level02"
MAP = "/Game/Levels/L_Level02"
CHARACTER = "/Game/Art/Characters/PinkMonster/Blueprints/BP_PinkMonster"
PARENT_MODE = "/Game/Levels/Level01/BP_Level01_GameMode"   # brings the side-on camera

# The level runs along +X, Z is up, the camera looks along -Y.
CAMERA_DISTANCE = 900.0
PAD_Y = -40.0

# Layers back to front: (file, world Y, translucent). 4.png is the merged preview of
# 1 + 2 + 3, not a layer. 2.png is a 35% haze, so it needs the translucent material.
# The layers sit close together so the clouds stay on the horizon when the camera rises.
BG_SIZE = (576, 324)
BG_LAYERS = [("1.png", -5600.0, False), ("2.png", -4700.0, True), ("3.png", -3800.0, False)]
BG_SCALE_PER_DISTANCE = 0.005
BG_CENTER_Z = 270.0

# Walkable edges relative to the pad's pivot, at scale 1. Pivot Z is the walk surface.
PAD_EDGES = {"Pad_1": (-189.0, 189.0), "Pad_3": (-205.0, 204.0)}

# One jump is about 143 high and 408 far (a second jump is available as a margin).
MAX_RISE, MAX_GAP = 110.0, 200.0
START_GROUND = [(0.0, 2.0), (620.0, 2.0)]      # Pad_1: x, scale; surface at Z=0
# (pad, gap from the previous edge, height change, scale); the last one is the goal.
ROUTE = [
    ("Pad_3", 120, 60, 1.0), ("Pad_1", 140, 80, 1.0), ("Pad_3", 150, 90, 1.0),
    ("Pad_1", 160, -60, 1.0), ("Pad_3", 170, 90, 1.0), ("Pad_1", 180, 90, 1.0),
    ("Pad_3", 180, -100, 1.0), ("Pad_1", 190, 80, 1.0), ("Pad_3", 150, 50, 2.0),
]

EAL = unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LEVELS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def save(asset):
    if not EAL.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + asset.get_path_name())
    unreal.log("LEVEL02 created: " + asset.get_path_name())


def background_sprite(index, file, translucent):
    name = "Level02_Layer%d" % index
    path = BG_DIR + "/SPR_" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    if not EAL.does_asset_exist(BG_DIR + "/T_" + name):
        task = unreal.AssetImportTask()
        task.set_editor_properties({
            "filename": os.path.join(BG_SOURCE, file), "destination_path": BG_DIR,
            "destination_name": "T_" + name, "automated": True, "replace_existing": False,
            "save": False, "factory": unreal.TextureFactory()})
        TOOLS.import_asset_tasks([task])
    tex = EAL.load_asset(BG_DIR + "/T_" + name)
    if tex is None:
        raise RuntimeError("Import failed: " + file)
    tex.set_editor_properties({
        "filter": unreal.TextureFilter.TF_NEAREST,
        "mip_gen_settings": unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS,
        "compression_settings": unreal.TextureCompressionSettings.TC_EDITOR_ICON,
        "lod_group": unreal.TextureGroup.TEXTUREGROUP_PIXELS2D,
        "address_x": unreal.TextureAddress.TA_CLAMP, "address_y": unreal.TextureAddress.TA_CLAMP,
        "never_stream": True, "srgb": True})
    save(tex)
    sprite = TOOLS.create_asset("SPR_" + name, BG_DIR, unreal.PaperSprite, unreal.PaperSpriteFactory())
    sprite.set_editor_property("source_texture", tex)
    sprite.set_editor_property("source_texture_dimension", unreal.Vector2D(*BG_SIZE))
    sprite.set_editor_property("source_uv", unreal.Vector2D(0, 0))
    sprite.set_editor_property("source_dimension", unreal.Vector2D(*BG_SIZE))
    sprite.set_editor_property("pixels_per_unreal_unit", 1.0)
    geometry = sprite.get_editor_property("render_geometry")
    geometry.set_editor_property("geometry_type", unreal.SpritePolygonMode.SOURCE_BOUNDING_BOX)
    sprite.set_editor_property("render_geometry", geometry)
    if translucent:
        sprite.set_editor_property("default_material", unreal.load_asset("/Paper2D/TranslucentUnlitSpriteMaterial"))
    sprite.set_editor_property("sprite_collision_domain", unreal.SpriteCollisionMode.NONE)
    save(sprite)
    return sprite


def game_mode(pawn):
    path = SUPPORT + "/BP_Level02_GameMode"
    if EAL.does_asset_exist(path):
        return EAL.load_blueprint_class(path)
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", EAL.load_blueprint_class(PARENT_MODE))
    bp = TOOLS.create_asset("BP_Level02_GameMode", SUPPORT, unreal.Blueprint, factory)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    unreal.get_default_object(bp.generated_class()).set_editor_property("default_pawn_class", pawn)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    save(bp)
    return bp.generated_class()


def spawn(cls, label, folder, location):
    actor = ACTORS.spawn_actor_from_class(cls, unreal.Vector(*location), unreal.Rotator())
    if actor is None:
        raise RuntimeError("Could not spawn " + label)
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    return actor


def spawn_sprite(sprite, label, folder, location, scale, solid, priority):
    actor = spawn(unreal.PaperSpriteActor, label, folder, location)
    actor.set_actor_scale3d(unreal.Vector(*scale))
    comp = actor.get_component_by_class(unreal.PaperSpriteComponent)
    comp.set_editor_property("source_sprite", sprite)
    comp.set_editor_property("cast_shadow", False)
    comp.set_editor_property("translucency_sort_priority", priority)
    comp.set_collision_profile_name("BlockAll" if solid else "NoCollision")


def route():
    """Return (pad, x, z, scale) for each platform, checking every jump."""
    result, edge, z = [], START_GROUND[-1][0] + PAD_EDGES["Pad_1"][1] * START_GROUND[-1][1], 0.0
    for pad, gap, rise, scale in ROUTE:
        if gap > MAX_GAP or rise > MAX_RISE:
            raise RuntimeError("Jump too hard: " + str((pad, gap, rise)))
        left, right = PAD_EDGES[pad]
        x, z = edge + gap - left * scale, z + rise
        result.append((pad, x, z, scale))
        edge = x + right * scale
    return result, edge


def place_character(cls):
    actor = spawn(cls, "Player_PinkMonster", "Gameplay", (0, 0, 68))
    actor.set_editor_property("auto_possess_player", unreal.AutoReceiveInput.PLAYER0)
    # Same per-level camera overrides as in L_Level01; the blueprint is not touched.
    arm = actor.get_component_by_class(unreal.SpringArmComponent)
    arm.set_editor_property("target_arm_length", CAMERA_DISTANCE)
    arm.set_editor_property("do_collision_test", False)
    cam = actor.get_component_by_class(unreal.CameraComponent)
    cam.set_editor_property("constrain_aspect_ratio", True)
    cam.set_editor_property("aspect_ratio", 16.0 / 9.0)
    move = actor.get_component_by_class(unreal.CharacterMovementComponent)
    move.set_editor_property("constrain_to_plane", True)
    move.set_editor_property("plane_constraint_axis_setting", unreal.PlaneConstraintAxisSetting.Y)


def left_wall():
    x = START_GROUND[0][0] + PAD_EDGES["Pad_1"][0] * START_GROUND[0][1] - 30
    actor = spawn(unreal.StaticMeshActor, "Wall_Left", "Boundaries", (x, 0, 1500))
    actor.set_actor_scale3d(unreal.Vector(1, 4, 40))
    comp = actor.static_mesh_component
    comp.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube"))
    comp.set_collision_profile_name("InvisibleWall")
    comp.set_editor_property("cast_shadow", False)
    actor.set_actor_hidden_in_game(True)


def neutral_colours():
    volume = spawn(unreal.PostProcessVolume, "PostProcess_Neutral", "Environment", (0, 0, 0))
    volume.set_editor_property("unbound", True)
    s = volume.get_editor_property("settings")
    for key, value in {
        "auto_exposure_method": unreal.AutoExposureMethod.AEM_MANUAL,
        "auto_exposure_apply_physical_camera_exposure": False,
        "auto_exposure_bias": 0.0, "bloom_intensity": 0.0, "vignette_intensity": 0.0,
        "motion_blur_amount": 0.0, "tone_curve_amount": 0.0, "expand_gamut": 0.0, "blue_correction": 0.0,
    }.items():
        s.set_editor_property("override_" + key, True)
        s.set_editor_property(key, value)
    volume.set_editor_property("settings", s)


def main():
    if EAL.does_asset_exist(MAP):
        raise RuntimeError(MAP + " already exists; nothing was changed.")
    pads = {name: EAL.load_asset("/Game/Art/Platforms/SPR_" + name) for name in PAD_EDGES}
    character = EAL.load_blueprint_class(CHARACTER)
    if character is None or None in pads.values() or not EAL.does_asset_exist(PARENT_MODE):
        raise RuntimeError("A Level 1 asset is missing; nothing was changed.")
    platforms, end = route()
    backgrounds = [background_sprite(i + 1, f, t) for i, (f, _, t) in enumerate(BG_LAYERS)]
    mode = game_mode(character)

    if not LEVELS.new_level(MAP):
        raise RuntimeError("Could not create " + MAP)
    for i, (sprite, (_, y, _)) in enumerate(zip(backgrounds, BG_LAYERS)):
        scale = (CAMERA_DISTANCE - y) * BG_SCALE_PER_DISTANCE
        for tile in (-1, 0, 1):   # side tiles are mirrored so the edges meet
            spawn_sprite(sprite, "BG_Layer%d_%s" % (i + 1, "LCR"[tile + 1]), "Background",
                         (end / 2.0 + tile * BG_SIZE[0] * scale, y, BG_CENTER_Z),
                         (-scale if tile else scale, 1, scale), False, i - 10)
    for i, (x, scale) in enumerate(START_GROUND):
        spawn_sprite(pads["Pad_1"], "Ground_Start_%02d" % (i + 1), "Ground", (x, PAD_Y - 1 - i, 0),
                     (scale, 1, scale), True, i)
    for i, (pad, x, z, scale) in enumerate(platforms):
        goal = i == len(platforms) - 1
        spawn_sprite(pads[pad], "Ground_Goal_Pad_3" if goal else "Platform_%02d_%s" % (i + 1, pad),
                     "Ground" if goal else "Platforms", (x, PAD_Y, z), (scale, 1, scale), True, 5)
        unreal.log("LEVEL02 layout: %s x=%.0f z=%.0f scale=%.0f" % (pad, x, z, scale))
    left_wall()
    neutral_colours()
    spawn(unreal.PlayerStart, "PlayerStart", "Gameplay", (0, 0, 95))
    place_character(character)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("default_game_mode", mode)
    if not LEVELS.save_current_level():
        raise RuntimeError("Could not save the map")
    unreal.log("LEVEL02 done: " + MAP)


main()
