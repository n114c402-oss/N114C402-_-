"""Build L_Level01 for Project2DFinal (UE 5.4, Paper2D).

Creates new assets only. Existing assets are never overwritten; if the map
already exists the script stops. Layout values are grouped at the top.
"""
import os
import unreal

PROJECT = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
ART = os.path.join(PROJECT, "ART")
BG_DIR, PAD_DIR, LEVEL_DIR = "/Game/Art/Backgrounds/Level01", "/Game/Art/Platforms", "/Game/Levels"
MAP = LEVEL_DIR + "/L_Level01"
SUPPORT = LEVEL_DIR + "/Level01"
CHARACTER = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter"
GAME_MODE = "/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode"

# The level runs along +X, Z is up, the camera looks along -Y.
CAMERA_DISTANCE = 900.0
LEFT_WALL, RIGHT_WALL = -450.0, 5300.0
PAD_Y = -40.0          # artwork sits just behind the character

# Layers back to front: (file, world Y). Every layer is 576x324; scale grows with
# distance so one source pixel has the same on-screen size in all layers.
BG_SIZE = (576, 324)
BG_LAYERS = [("1.png", -5600.0), ("2.png", -3900.0), ("3.png", -2400.0), ("4.png", -1500.0)]
BG_SCALE_PER_DISTANCE = 0.005
BG_CENTER_Z = 350.0

# name: (size, walk-surface row, collision left, collision right), in source pixels.
PADS = {
    "Pad_1": ((386, 154), 50, 4, 382),
    "Pad_2": ((386, 256), 160, 4, 382),
    "Pad_3": ((418, 113), 28, 4, 413),
    "Pad_4": ((417, 240), 168, 4, 413),
}
PAD_BOX_DEPTH = 25     # collision height below the walk surface, in pixels
PAD_THICKNESS = 240.0  # collision depth along Y

# The character jumps about 143 high and 408 far: rises stay <= 110, gaps <= 160.
GROUND = [(x, 0.0, 2.0) for x in range(-200, 5401, 620)]
PLATFORMS = [
    ("Pad_1", 900, 105), ("Pad_3", 1430, 215), ("Pad_2", 1960, 315), ("Pad_4", 2510, 220),
    ("Pad_1", 3050, 320), ("Pad_3", 3590, 420), ("Pad_2", 4120, 310), ("Pad_4", 4660, 410),
]

EAL = unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LEVELS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
created = []


def save(asset):
    if not EAL.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + asset.get_path_name())
    created.append(asset.get_path_name())


def texture(source, folder, name, pixel_art):
    path = folder + "/" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    task = unreal.AssetImportTask()
    task.set_editor_properties({
        "filename": source, "destination_path": folder, "destination_name": name,
        "automated": True, "replace_existing": False, "save": False, "factory": unreal.TextureFactory()})
    TOOLS.import_asset_tasks([task])
    tex = EAL.load_asset(path)
    if tex is None:
        raise RuntimeError("Import failed: " + source)
    tex.set_editor_properties({
        "filter": unreal.TextureFilter.TF_NEAREST if pixel_art else unreal.TextureFilter.TF_BILINEAR,
        "mip_gen_settings": unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS,
        "compression_settings": unreal.TextureCompressionSettings.TC_EDITOR_ICON,
        "lod_group": unreal.TextureGroup.TEXTUREGROUP_PIXELS2D if pixel_art else unreal.TextureGroup.TEXTUREGROUP_UI,
        "address_x": unreal.TextureAddress.TA_CLAMP, "address_y": unreal.TextureAddress.TA_CLAMP,
        "never_stream": True, "srgb": True})
    save(tex)
    return tex


def new_sprite(tex, size, folder, name):
    sprite = TOOLS.create_asset(name, folder, unreal.PaperSprite, unreal.PaperSpriteFactory())
    if sprite is None:
        raise RuntimeError("Could not create sprite " + name)
    sprite.set_editor_property("source_texture", tex)
    sprite.set_editor_property("source_texture_dimension", unreal.Vector2D(*size))
    sprite.set_editor_property("source_uv", unreal.Vector2D(0, 0))
    sprite.set_editor_property("source_dimension", unreal.Vector2D(*size))
    sprite.set_editor_property("pixels_per_unreal_unit", 1.0)
    geometry = sprite.get_editor_property("render_geometry")
    geometry.set_editor_property("geometry_type", unreal.SpritePolygonMode.SOURCE_BOUNDING_BOX)
    sprite.set_editor_property("render_geometry", geometry)
    return sprite


def background_sprite(index, file):
    name = "Level01_Layer%d" % index
    tex = texture(os.path.join(ART, "background 1", "background 1", file), BG_DIR, "T_" + name, True)
    path = BG_DIR + "/SPR_" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    sprite = new_sprite(tex, BG_SIZE, BG_DIR, "SPR_" + name)
    sprite.set_editor_property("sprite_collision_domain", unreal.SpriteCollisionMode.NONE)
    save(sprite)
    return sprite


def pad_sprite(pad):
    size, surface, left, right = PADS[pad]
    tex = texture(os.path.join(ART, "Pads", "PNG", "Pads", pad + ".png"), PAD_DIR, "T_" + pad, False)
    path = PAD_DIR + "/SPR_" + pad
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path)
    sprite = new_sprite(tex, size, PAD_DIR, "SPR_" + pad)
    # Pivot on the walk surface: an actor's Z is the height the character stands at.
    sprite.set_editor_property("pivot_mode", unreal.SpritePivotMode.CUSTOM)
    sprite.set_editor_property("custom_pivot_point", unreal.Vector2D(size[0] / 2.0, surface))
    sprite.set_editor_property("default_material", unreal.load_asset("/Paper2D/TranslucentUnlitSpriteMaterial"))
    w, h = float(right - left), float(PAD_BOX_DEPTH)
    # Shape fields are read-only in Python, so the struct is filled from text.
    corners = ",".join("(X=%f,Y=%f)" % (x * w / 2, y * h / 2) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)))
    geometry = unreal.SpriteGeometryCollection()
    geometry.import_text(
        "(Shapes=((ShapeType=Box,Vertices=(%s),BoxSize=(X=%f,Y=%f),BoxPosition=(X=%f,Y=%f))),GeometryType=FullyCustom)"
        % (corners, w, h, (left + right) / 2.0, surface + h / 2.0))
    sprite.set_editor_property("collision_geometry", geometry)
    sprite.set_editor_property("collision_thickness", PAD_THICKNESS)
    sprite.set_editor_property("sprite_collision_domain", unreal.SpriteCollisionMode.USE3D_PHYSICS)
    save(sprite)
    return sprite


def child_blueprint(name, parent, defaults):
    path = SUPPORT + "/" + name
    if EAL.does_asset_exist(path):
        return EAL.load_blueprint_class(path)
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", parent)
    bp = TOOLS.create_asset(name, SUPPORT, unreal.Blueprint, factory)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    cdo = unreal.get_default_object(bp.generated_class())
    for key, value in defaults.items():
        cdo.set_editor_property(key, value)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    save(bp)
    return bp.generated_class()


def spawn(cls, label, folder, location, rotation=None):
    actor = ACTORS.spawn_actor_from_class(cls, unreal.Vector(*location), rotation or unreal.Rotator())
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
    return actor


def wall(label, x):
    actor = spawn(unreal.StaticMeshActor, label, "Boundaries", (x, 0, 1500))
    actor.set_actor_scale3d(unreal.Vector(1, 4, 40))
    comp = actor.static_mesh_component
    comp.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube"))
    comp.set_collision_profile_name("InvisibleWall")
    comp.set_editor_property("cast_shadow", False)
    actor.set_actor_hidden_in_game(True)


def place_character(cls):
    actor = spawn(cls, "Player_ThirdPersonCharacter", "Gameplay", (0, 0, 95))
    actor.set_editor_property("auto_possess_player", unreal.AutoReceiveInput.PLAYER0)
    # Overrides on this placed instance only; the blueprint asset is not touched.
    arm = actor.get_component_by_class(unreal.SpringArmComponent)
    arm.set_editor_property("target_arm_length", CAMERA_DISTANCE)
    arm.set_editor_property("do_collision_test", False)
    cam = actor.get_component_by_class(unreal.CameraComponent)
    cam.set_editor_property("constrain_aspect_ratio", True)
    cam.set_editor_property("aspect_ratio", 16.0 / 9.0)
    move = actor.get_component_by_class(unreal.CharacterMovementComponent)
    move.set_editor_property("constrain_to_plane", True)
    move.set_editor_property("plane_constraint_axis_setting", unreal.PlaneConstraintAxisSetting.Y)


def environment():
    sun = spawn(unreal.DirectionalLight, "Light_Key", "Environment", (0, 500, 1500), unreal.Rotator(pitch=-40, yaw=-60, roll=0))
    light = sun.get_component_by_class(unreal.DirectionalLightComponent)
    light.set_mobility(unreal.ComponentMobility.MOVABLE)
    light.set_intensity(3.0)
    sky = spawn(unreal.SkyLight, "Light_Fill", "Environment", (0, 500, 1700))
    sky.get_component_by_class(unreal.SkyLightComponent).set_mobility(unreal.ComponentMobility.MOVABLE)
    # Fixed exposure and a neutral tone curve keep the artwork's own colours.
    ppv = spawn(unreal.PostProcessVolume, "PostProcess_Neutral", "Environment", (0, 0, 0))
    ppv.set_editor_property("unbound", True)
    s = ppv.get_editor_property("settings")
    for key, value in {
        "auto_exposure_method": unreal.AutoExposureMethod.AEM_MANUAL,
        "auto_exposure_apply_physical_camera_exposure": False,
        "auto_exposure_bias": 0.0, "bloom_intensity": 0.0, "vignette_intensity": 0.0,
        "motion_blur_amount": 0.0, "tone_curve_amount": 0.0, "expand_gamut": 0.0, "blue_correction": 0.0,
    }.items():
        s.set_editor_property("override_" + key, True)
        s.set_editor_property(key, value)
    ppv.set_editor_property("settings", s)


def main():
    if EAL.does_asset_exist(MAP):
        raise RuntimeError(MAP + " already exists; nothing was changed.")
    for needed in (CHARACTER, GAME_MODE):
        if not EAL.does_asset_exist(needed):
            raise RuntimeError("Missing " + needed)

    bg = [background_sprite(i + 1, f) for i, (f, _) in enumerate(BG_LAYERS)]
    pads = {name: pad_sprite(name) for name in PADS}
    camera = child_blueprint("BP_Level01_CameraManager", unreal.PlayerCameraManager, {
        "view_yaw_min": -90.0, "view_yaw_max": -90.0, "view_pitch_min": 0.0, "view_pitch_max": 0.0})
    controller = child_blueprint("BP_Level01_PlayerController", unreal.PlayerController, {"player_camera_manager_class": camera})
    mode = child_blueprint("BP_Level01_GameMode", EAL.load_blueprint_class(GAME_MODE), {"player_controller_class": controller})

    if not LEVELS.new_level(MAP):
        raise RuntimeError("Could not create " + MAP)
    center = (LEFT_WALL + RIGHT_WALL) / 2.0
    for i, (sprite, (_, y)) in enumerate(zip(bg, BG_LAYERS)):
        scale = (CAMERA_DISTANCE - y) * BG_SCALE_PER_DISTANCE
        for tile in (-1, 0, 1):   # side tiles are mirrored so the edges meet
            spawn_sprite(sprite, "BG_Layer%d_%s" % (i + 1, "LCR"[tile + 1]), "Background",
                         (center + tile * BG_SIZE[0] * scale, y, BG_CENTER_Z),
                         (-scale if tile else scale, 1, scale), False, i - 10)
    for i, (x, z, scale) in enumerate(GROUND):
        spawn_sprite(pads["Pad_1"], "Ground_%02d" % (i + 1), "Ground", (x, PAD_Y - 1 - i % 2, z), (scale, 1, scale), True, i % 2)
    for i, (pad, x, z) in enumerate(PLATFORMS):
        spawn_sprite(pads[pad], "Platform_%02d_%s" % (i + 1, pad), "Platforms", (x, PAD_Y, z), (1, 1, 1), True, 5)
    wall("Wall_Left", LEFT_WALL - 50)
    wall("Wall_Right", RIGHT_WALL + 50)
    environment()
    spawn(unreal.PlayerStart, "PlayerStart", "Gameplay", (-250, 0, 95))
    place_character(EAL.load_blueprint_class(CHARACTER))
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("default_game_mode", mode)
    if not LEVELS.save_current_level():
        raise RuntimeError("Could not save the map")
    created.append(MAP)
    for path in created:
        unreal.log("LEVEL01 created: " + path)
    unreal.log("LEVEL01 done: %d assets" % len(created))


main()
