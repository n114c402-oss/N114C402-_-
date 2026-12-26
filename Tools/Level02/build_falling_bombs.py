"""Create the falling bombs of Level 2 (UE 5.4).

Already run for this project; add_bombs_to_level02.py switches them on.
Creates new assets only and stops if one of them already exists. No level is changed.
Run it only as a commandlet (-run=pythonscript) with the editor closed.

BP_FallingBomb   child of BP_DamageZone, so touching it costs one heart through the normal
                 rules of BPC_PinkMonsterHealth, including the invulnerable time.
                 Falls at FallSpeed. Ground, platforms or Z below DestroyBelowZ: disappears.
                 The player: explodes, and cannot hurt any more a few frames later.
BPC_BombSpawner  on BP_Level02_GameMode: every MinInterval to MaxInterval seconds one bomb,
                 above the screen, up to HalfRange to the left or right of the player.
"""
import os
import random
import struct
import sys
import zlib
import unreal

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_level02_timer import (
    ACTOR, COMPONENT, EAL, BEL, GAME, LEVEL02, MATH, OBJECT, PROJECT, SYSTEM, TOOLS,
    create, event, links, owner_node, save, set_on, static, t3d, valid)

BOMB, SPAWNER, ART = "BP_FallingBomb", "BPC_BombSpawner", "/Game/Art/Props/Bombs"
PICTURES = os.path.join(PROJECT, "ART", "Props", "Props")
DAMAGE_ZONE = "/Script/Engine.BlueprintGeneratedClass'/Game/Levels/Level01/BP_DamageZone.BP_DamageZone_C'"

# Obstacle01.png is 200 px; the round part is centred at (118, 140) with a radius of 57 px.
BOMB_SCALE = 0.5
BALL_FROM_CENTRE = (18.0, 40.0)           # px right of / below the middle of the picture
HURT_HALF, SOLID_RADIUS = 24.0, 22.0      # world units; the round part has a radius of 28
EXPLOSION_CELL, EXPLOSION_FRAMES, EXPLOSION_FPS, EXPLOSION_SCALE = 32, 6, 12.0, 4.0

BOMB_DEFAULTS = {"FallSpeed": 420.0, "DestroyBelowZ": -500.0}
# Platforms in L_Level02 reach from X -386 to 8511; FallRespawnZone begins at Z -450.
SPAWNER_DEFAULTS = {"MinInterval": 2.0, "MaxInterval": 5.0, "MinX": -340.0, "MaxX": 8460.0,
                    "HalfRange": 600.0, "SpawnHeight": 700.0, "LowestPlayerZ": -300.0}

VEC = "/Script/CoreUObject.ScriptStruct'/Script/CoreUObject.Vector'"
ROT = "/Script/CoreUObject.ScriptStruct'/Script/CoreUObject.Rotator'"
TRANSFORM = "/Script/CoreUObject.ScriptStruct'/Script/CoreUObject.Transform'"
HIT = "/Script/CoreUObject.ScriptStruct'/Script/Engine.HitResult'"
COLOR = "/Script/CoreUObject.ScriptStruct'/Script/CoreUObject.LinearColor'"
SCENE, BOX = "/Script/Engine.SceneComponent", "/Script/Engine.BoxComponent"
SPRITE, BOOK = "/Script/Paper2D.PaperSpriteComponent", "/Script/Paper2D.PaperFlipbookComponent"
CHARACTER, PAWN = "/Script/Engine.Character", "/Script/Engine.Pawn"

_ptype = t3d.ptype


def ptype(kind):
    if kind.startswith("enum:"):
        return "byte", "", "\"/Script/CoreUObject.Enum'%s'\"" % kind[5:]
    return _ptype(kind)


t3d.ptype = ptype

TWO_REAL = [("A", "in", "real"), ("B", "in", "real"), ("ReturnValue", "out", "real")]
COMPARE = [("A", "in", "real"), ("B", "in", "real"), ("ReturnValue", "out", "bool")]


# ---- explosion picture ----------------------------------------------------------------------

def draw_explosion(path):
    """A small pixel explosion: flash, fireball, then smoke that breaks up. One row of frames."""
    cell, width = EXPLOSION_CELL, EXPLOSION_CELL * EXPLOSION_FRAMES
    dark, smoke = (60, 50, 60, 255), (120, 110, 120, 255)
    red, orange, yellow, white = (200, 50, 30, 255), (245, 130, 30, 255), (255, 215, 80, 255), (255, 255, 235, 255)
    # per frame: rings from the outside in (radius, colour), radius of the hole, share of missing pixels
    frames = [([(6, yellow), (4, white)], 0, 0), ([(11, orange), (9, yellow), (6, white)], 0, 0),
              ([(15, red), (13, orange), (10, yellow), (5, white)], 0, 0),
              ([(15, dark), (13, red), (11, orange), (7, yellow)], 3, .05),
              ([(15, dark), (13, smoke), (9, red)], 7, .25), ([(15, smoke), (13, dark)], 10, .55)]
    rnd = random.Random(1)
    pixels = [[(0, 0, 0, 0)] * width for _ in range(cell)]
    for f, (rings, hole, missing) in enumerate(frames):
        for y in range(cell):
            for x in range(cell):
                r = ((x - cell / 2 + .5) ** 2 + (y - cell / 2 + .5) ** 2) ** .5 + rnd.uniform(-1, 1)
                inside = [c for radius, c in rings if r <= radius]
                if inside and r >= hole and rnd.random() >= missing:
                    pixels[y][f * cell + x] = inside[-1]
    raw = b"".join(b"\0" + b"".join(bytes(p) for p in row) for row in pixels)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    with open(path, "wb") as out:
        out.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, cell, 8, 6, 0, 0, 0))
                  + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def texture(file, name):
    task = unreal.AssetImportTask()
    task.set_editor_properties({
        "filename": os.path.join(PICTURES, file), "destination_path": ART, "destination_name": name,
        "automated": True, "replace_existing": False, "save": False, "factory": unreal.TextureFactory()})
    TOOLS.import_asset_tasks([task])
    tex = EAL.load_asset(ART + "/" + name)
    if tex is None:
        raise RuntimeError("Import failed: " + file)
    tex.set_editor_properties({
        "filter": unreal.TextureFilter.TF_NEAREST, "mip_gen_settings": unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS,
        "compression_settings": unreal.TextureCompressionSettings.TC_EDITOR_ICON,
        "lod_group": unreal.TextureGroup.TEXTUREGROUP_PIXELS2D, "never_stream": True, "srgb": True})
    save(tex)
    return tex


def sprite(tex, name, sheet, corner, size):
    asset = TOOLS.create_asset(name, ART, unreal.PaperSprite, unreal.PaperSpriteFactory())
    asset.set_editor_property("source_texture", tex)      # first: it resets the region
    asset.set_editor_property("source_texture_dimension", unreal.Vector2D(*sheet))
    asset.set_editor_property("source_uv", unreal.Vector2D(*corner))
    asset.set_editor_property("source_dimension", unreal.Vector2D(*size))
    asset.set_editor_property("pixels_per_unreal_unit", 1.0)
    geometry = asset.get_editor_property("render_geometry")
    geometry.set_editor_property("geometry_type", unreal.SpritePolygonMode.SOURCE_BOUNDING_BOX)
    asset.set_editor_property("render_geometry", geometry)
    asset.set_editor_property("sprite_collision_domain", unreal.SpriteCollisionMode.NONE)
    save(asset)
    return asset


def flipbook(sprites, name):
    book = TOOLS.create_asset(name, ART, unreal.PaperFlipbook, unreal.PaperFlipbookFactory())
    keys = []
    for s in sprites:
        key = unreal.PaperFlipbookKeyFrame()
        key.set_editor_property("sprite", s)
        key.set_editor_property("frame_run", 1)
        keys.append(key)
    book.set_editor_property("key_frames", keys)
    book.set_editor_property("frames_per_second", EXPLOSION_FPS)
    save(book)
    return book


# ---- graphs ---------------------------------------------------------------------------------

def my_component(g, name, pos, cls):
    g.call(name, pos, ACTOR, "GetComponentByClass", [
        ("ComponentClass", "in", "class:" + COMPONENT, 'DefaultObject="%s",' % cls), ("ReturnValue", "out", cls)], pure=True)


def break_vector(g, name, pos):
    static(g, name, pos, MATH, "BreakVector", [
        ("InVec", "in", VEC), ("X", "out", "real"), ("Y", "out", "real"), ("Z", "out", "real")])


def make_vector(g, name, pos, y=""):
    static(g, name, pos, MATH, "MakeVector", [
        ("X", "in", "real"), ("Y", "in", "real", y), ("Z", "in", "real"), ("ReturnValue", "out", VEC)])


def bomb_graph():
    g = t3d.Graph()
    # Touching the player: stop, show the explosion, disappear when it has played.
    event(g, "Overlap", (0, 0), "ReceiveActorBeginOverlap", [("OtherActor", "out", ACTOR)], owner=ACTOR)
    g.node("IsPlayer", "/Script/BlueprintGraph.K2Node_DynamicCast", (260, 0), ['TargetType="/Script/CoreUObject.Class\'%s\'"' % CHARACTER], [
        ("execute", "in", "exec"), ("then", "out", "exec"), ("CastFailed", "out", "exec"),
        ("Object", "in", OBJECT), ("AsCharacter", "out", CHARACTER)])
    g.get("E0", (460, 160), "Exploding", "bool")
    g.branch("IfExploding", (540, 0))
    set_on(g, "Explode", (760, 0), "Exploding", "bool", default='DefaultValue="true",')
    # A wider box keeps the contact until the health component has looked at it.
    my_component(g, "Box", (760, 220), BOX)
    g.call("Widen", (1000, 0), BOX, "SetBoxExtent", [
        ("InBoxExtent", "in", VEC, 'DefaultValue="70.0, 60.0, 70.0",'), ("bUpdateOverlaps", "in", "bool", 'DefaultValue="true",')])
    my_component(g, "Picture", (1000, 220), SPRITE)
    my_component(g, "Fire", (1260, 220), BOOK)
    for name, x, value in (("HideBomb", 1260, "false"), ("ShowFire", 1520, "true")):
        g.call(name, (x, 0), SCENE, "SetVisibility", [
            ("bNewVisibility", "in", "bool", 'DefaultValue="%s",' % value), ("bPropagateToChildren", "in", "bool", 'DefaultValue="false",')])
    g.call("Once", (1780, 160), BOOK, "SetLooping", [("bNewLooping", "in", "bool", 'DefaultValue="false",')])
    g.call("PlayFire", (2040, 0), BOOK, "PlayFromStart", [])
    g.call("Expire", (2300, 0), ACTOR, "SetLifeSpan", [
        ("InLifespan", "in", "float", 'DefaultValue="%.2f",' % (EXPLOSION_FRAMES / EXPLOSION_FPS))])
    links(g, ("Overlap.then", "IsPlayer.execute"), ("Overlap.OtherActor", "IsPlayer.Object"), ("IsPlayer.then", "IfExploding.execute"),
          ("E0.Exploding", "IfExploding.Condition"), ("IfExploding.else", "Explode.execute"), ("Explode.then", "Widen.execute"),
          ("Box.ReturnValue", "Widen.self"), ("Widen.then", "HideBomb.execute"), ("Picture.ReturnValue", "HideBomb.self"),
          ("HideBomb.then", "ShowFire.execute"), ("Fire.ReturnValue", "ShowFire.self"), ("ShowFire.then", "Once.execute"), ("Fire.ReturnValue", "Once.self"),
          ("Once.then", "PlayFire.execute"),
          ("Fire.ReturnValue", "PlayFire.self"), ("PlayFire.then", "Expire.execute"))

    y = 600
    event(g, "Tick", (0, y), "ReceiveTick", [("DeltaSeconds", "out", "float")], owner=ACTOR)
    g.get("E1", (0, y + 180), "Exploding", "bool")
    g.branch("IfHit", (260, y))
    # After the hit: three frames are enough for one heart, then the bomb is harmless.
    g.get("T0", (300, y - 160), "HitTicks", "int")
    static(g, "Plus1", (460, y - 160), MATH, "Add_IntInt", [
        ("A", "in", "int"), ("B", "in", "int", 'DefaultValue="1",'), ("ReturnValue", "out", "int")])
    set_on(g, "Count", (640, y - 200), "HitTicks", "int")
    static(g, "Enough", (880, y - 100), MATH, "GreaterEqual_IntInt", [
        ("A", "in", "int"), ("B", "in", "int", 'DefaultValue="3",'), ("ReturnValue", "out", "bool")])
    g.branch("IfEnough", (1060, y - 200))
    g.call("Harmless", (1300, y - 200), ACTOR, "SetActorEnableCollision", [("bNewActorEnableCollision", "in", "bool", 'DefaultValue="false",')])
    links(g, ("Tick.then", "IfHit.execute"), ("E1.Exploding", "IfHit.Condition"), ("IfHit.then", "Count.execute"),
          ("T0.HitTicks", "Plus1.A"), ("Plus1.ReturnValue", "Count.HitTicks"), ("Count.Output_Get", "Enough.A"),
          ("Count.then", "IfEnough.execute"), ("Enough.ReturnValue", "IfEnough.Condition"), ("IfEnough.then", "Harmless.execute"))
    # Falling: look ahead for something solid, otherwise move down.
    g.call("Here", (200, y + 400), ACTOR, "K2_GetActorLocation", [("ReturnValue", "out", VEC)], pure=True)
    break_vector(g, "Split", (400, y + 400))
    g.get("Speed", (200, y + 560), "FallSpeed", "real")
    static(g, "Step", (400, y + 560), MATH, "Multiply_DoubleDouble", TWO_REAL)
    static(g, "Lower", (600, y + 480), MATH, "Subtract_DoubleDouble", TWO_REAL)
    make_vector(g, "Next", (780, y + 400))
    static(g, "Trace", (1000, y + 60), SYSTEM, "SphereTraceSingle", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("Start", "in", VEC), ("End", "in", VEC),
        ("Radius", "in", "float", 'DefaultValue="%.1f",' % SOLID_RADIUS),
        ("TraceChannel", "in", "enum:/Script/Engine.ETraceTypeQuery", 'DefaultValue="TraceTypeQuery1",'),     # Visibility
        ("bTraceComplex", "in", "bool", 'DefaultValue="false",'),
        ("ActorsToIgnore", "in", ACTOR, "PinType.ContainerType=Array,PinType.bIsReference=True,PinType.bIsConst=True,"),
        ("DrawDebugType", "in", "enum:/Script/Engine.EDrawDebugTrace", 'DefaultValue="None",'), ("OutHit", "out", HIT),
        ("bIgnoreSelf", "in", "bool", 'DefaultValue="true",'), ("TraceColor", "in", COLOR), ("TraceHitColor", "in", COLOR),
        ("DrawTime", "in", "float", 'DefaultValue="5.0",'), ("ReturnValue", "out", "bool")], pure=False)
    g.branch("IfSolid", (1320, y + 60))
    g.call("Landed", (1580, y - 20), ACTOR, "K2_DestroyActor", [])
    g.call("Move", (1580, y + 160), ACTOR, "K2_SetActorLocation", [
        ("NewLocation", "in", VEC), ("bSweep", "in", "bool", 'DefaultValue="false",'), ("SweepHitResult", "out", HIT),
        ("bTeleport", "in", "bool", 'DefaultValue="false",'), ("ReturnValue", "out", "bool")])
    g.get("Bottom", (1580, y + 480), "DestroyBelowZ", "real")
    static(g, "TooLow", (1780, y + 400), MATH, "Less_DoubleDouble", COMPARE)
    g.branch("IfTooLow", (1900, y + 160))
    g.call("Gone", (2140, y + 160), ACTOR, "K2_DestroyActor", [])
    links(g, ("IfHit.else", "Trace.execute"), ("Here.ReturnValue", "Split.InVec"), ("Speed.FallSpeed", "Step.A"), ("Tick.DeltaSeconds", "Step.B"),
          ("Split.Z", "Lower.A"), ("Step.ReturnValue", "Lower.B"), ("Split.X", "Next.X"), ("Split.Y", "Next.Y"), ("Lower.ReturnValue", "Next.Z"),
          ("Here.ReturnValue", "Trace.Start"), ("Next.ReturnValue", "Trace.End"), ("Trace.then", "IfSolid.execute"),
          ("Trace.ReturnValue", "IfSolid.Condition"), ("IfSolid.then", "Landed.execute"), ("IfSolid.else", "Move.execute"),
          ("Next.ReturnValue", "Move.NewLocation"), ("Move.then", "IfTooLow.execute"), ("Split.Z", "TooLow.A"),
          ("Bottom.DestroyBelowZ", "TooLow.B"), ("TooLow.ReturnValue", "IfTooLow.Condition"), ("IfTooLow.then", "Gone.execute"))
    return g


def random_between(g, name, pos):
    static(g, name, pos, MATH, "RandomFloatInRange", [("Min", "in", "real"), ("Max", "in", "real"), ("ReturnValue", "out", "real")])


def spawner_graph():
    g = t3d.Graph()
    event(g, "Begin", (0, 0), "ReceiveBeginPlay")
    for n, y in (("A", 120), ("B", 620)):
        g.get("Min" + n, (0, y), "MinInterval", "real")
        g.get("Max" + n, (0, y + 80), "MaxInterval", "real")
        random_between(g, "Wait" + n, (200, y))
        links(g, ("Min%s.MinInterval" % n, "Wait%s.Min" % n), ("Max%s.MaxInterval" % n, "Wait%s.Max" % n))
    set_on(g, "First", (420, 0), "NextAt", "real")
    links(g, ("Begin.then", "First.execute"), ("WaitA.ReturnValue", "First.NextAt"))

    y = 420
    event(g, "Tick", (0, y), "ReceiveTick", [("DeltaSeconds", "out", "float")])
    owner_node(g, (0, y + 420))
    g.call("Age", (200, y + 420), ACTOR, "GetGameTimeSinceCreation", [("ReturnValue", "out", "float")], pure=True)
    g.get("Due", (200, y + 520), "NextAt", "real")
    static(g, "IsDue", (400, y + 420), MATH, "GreaterEqual_DoubleDouble", COMPARE)
    g.branch("IfDue", (420, y))
    static(g, "Later", (420, y + 200), MATH, "Add_DoubleDouble", TWO_REAL)
    set_on(g, "SetNext", (660, y), "NextAt", "real")
    static(g, "Player", (660, y + 300), GAME, "GetPlayerPawn", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("PlayerIndex", "in", "int", 'DefaultValue="0",'), ("ReturnValue", "out", PAWN)])
    valid(g, "HasPlayer", (860, y + 200))
    g.branch("IfPlayer", (920, y))
    g.call("Where", (860, y + 360), ACTOR, "K2_GetActorLocation", [("ReturnValue", "out", VEC)], pure=True)
    break_vector(g, "At", (1060, y + 360))
    g.get("Low", (1060, y + 260), "LowestPlayerZ", "real")
    static(g, "IsUp", (1240, y + 200), MATH, "Greater_DoubleDouble", COMPARE)       # not while falling out of the level
    g.branch("IfUp", (1300, y))
    g.get("Half", (1060, y + 560), "HalfRange", "real")
    g.get("LeftEnd", (1240, y + 660), "MinX", "real")
    g.get("RightEnd", (1240, y + 760), "MaxX", "real")
    static(g, "FromLeft", (1260, y + 460), MATH, "Subtract_DoubleDouble", TWO_REAL)
    static(g, "ToRight", (1260, y + 560), MATH, "Add_DoubleDouble", TWO_REAL)
    static(g, "Left", (1460, y + 460), MATH, "FMax", TWO_REAL)
    static(g, "Right", (1460, y + 580), MATH, "FMin", TWO_REAL)
    random_between(g, "PickX", (1640, y + 500))
    g.get("Height", (1460, y + 360), "SpawnHeight", "real")
    static(g, "Above", (1640, y + 340), MATH, "Add_DoubleDouble", TWO_REAL)
    make_vector(g, "Spot", (1820, y + 400), 'DefaultValue="0.0",')                  # the plane the player moves in
    static(g, "Place", (2000, y + 300), MATH, "MakeTransform", [
        ("Location", "in", VEC), ("Rotation", "in", ROT, 'DefaultValue="0, 0, 0",'),
        ("Scale", "in", VEC, 'DefaultValue="1.0, 1.0, 1.0",'), ("ReturnValue", "out", TRANSFORM)])
    g.node("Drop", "/Script/BlueprintGraph.K2Node_SpawnActorFromClass", (2240, y), [], [
        ("execute", "in", "exec"), ("then", "out", "exec"),
        ("Class", "in", "class:" + ACTOR, 'DefaultObject="%s/%s.%s_C",' % (LEVEL02, BOMB, BOMB)),
        ("SpawnTransform", "in", TRANSFORM),
        ("CollisionHandlingOverride", "in", "enum:/Script/Engine.ESpawnActorCollisionHandlingMethod", 'DefaultValue="AlwaysSpawn",'),
        ("Owner", "in", ACTOR), ("ReturnValue", "out", ACTOR)])
    links(g, ("Tick.then", "IfDue.execute"), ("Owner.ReturnValue", "Age.self"), ("Age.ReturnValue", "IsDue.A"), ("Due.NextAt", "IsDue.B"),
          ("IsDue.ReturnValue", "IfDue.Condition"), ("IfDue.then", "SetNext.execute"), ("Age.ReturnValue", "Later.A"), ("WaitB.ReturnValue", "Later.B"),
          ("Later.ReturnValue", "SetNext.NextAt"), ("SetNext.then", "IfPlayer.execute"), ("Player.ReturnValue", "HasPlayer.Object"),
          ("HasPlayer.ReturnValue", "IfPlayer.Condition"), ("IfPlayer.then", "IfUp.execute"), ("Player.ReturnValue", "Where.self"),
          ("Where.ReturnValue", "At.InVec"), ("At.Z", "IsUp.A"), ("Low.LowestPlayerZ", "IsUp.B"), ("IsUp.ReturnValue", "IfUp.Condition"),
          ("At.X", "FromLeft.A"), ("Half.HalfRange", "FromLeft.B"), ("At.X", "ToRight.A"), ("Half.HalfRange", "ToRight.B"),
          ("FromLeft.ReturnValue", "Left.A"), ("LeftEnd.MinX", "Left.B"), ("ToRight.ReturnValue", "Right.A"), ("RightEnd.MaxX", "Right.B"),
          ("Left.ReturnValue", "PickX.Min"), ("Right.ReturnValue", "PickX.Max"), ("At.Z", "Above.A"), ("Height.SpawnHeight", "Above.B"),
          ("PickX.ReturnValue", "Spot.X"), ("Above.ReturnValue", "Spot.Z"), ("Spot.ReturnValue", "Place.Location"),
          ("Place.ReturnValue", "Drop.SpawnTransform"), ("IfUp.then", "Drop.execute"))
    return g


# ---- assets ---------------------------------------------------------------------------------

def add_component(bp, cls, name):
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    root = subsystem.k2_gather_subobject_data_for_blueprint(bp)[0]
    handle, reason = subsystem.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=cls, blueprint_context=bp))
    if not lib.is_handle_valid(handle):
        raise RuntimeError("Could not add %s: %s" % (name, reason))
    subsystem.rename_subobject(handle, unreal.Text(name))
    return lib.get_object(lib.get_data(handle))


def dress_bomb(bp, picture, explosion):
    """The actor's location is the middle of the round part of the bomb."""
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    for handle in subsystem.k2_gather_subobject_data_for_blueprint(bp):
        own = lib.get_object_for_blueprint(lib.get_data(handle), bp)      # the bomb's own copy, not BP_DamageZone's
        if isinstance(own, unreal.BoxComponent):
            own.set_editor_property("box_extent", unreal.Vector(HURT_HALF, HURT_HALF, HURT_HALF))
    image = add_component(bp, unreal.PaperSpriteComponent, "Picture")
    image.set_editor_property("relative_location", unreal.Vector(-BALL_FROM_CENTRE[0] * BOMB_SCALE, 60, BALL_FROM_CENTRE[1] * BOMB_SCALE))
    image.set_editor_property("relative_scale3d", unreal.Vector(BOMB_SCALE, 1, BOMB_SCALE))
    image.set_editor_property("source_sprite", picture)
    fire = add_component(bp, unreal.PaperFlipbookComponent, "Explosion")
    fire.set_editor_property("relative_location", unreal.Vector(0, 62, 0))
    fire.set_editor_property("relative_scale3d", unreal.Vector(EXPLOSION_SCALE, 1, EXPLOSION_SCALE))
    fire.set_editor_property("source_flipbook", explosion)
    fire.set_editor_property("visible", False)
    for part in (image, fire):
        part.set_editor_property("cast_shadow", False)
        part.set_editor_property("translucency_sort_priority", 8)
        part.set_collision_profile_name("NoCollision")
    BEL.compile_blueprint(bp)
    save(bp)


def main():
    names = ["T_Obstacle01", "SPR_Obstacle01", "T_Explosion01", "FB_Explosion01"] + ["SPR_Explosion01_%02d" % i for i in range(EXPLOSION_FRAMES)]
    for path in [LEVEL02 + "/" + BOMB, LEVEL02 + "/" + SPAWNER] + [ART + "/" + n for n in names]:
        if EAL.does_asset_exist(path):
            raise RuntimeError(path + " already exists; nothing was changed.")
    draw_explosion(os.path.join(PICTURES, "Explosion01.png"))
    picture = sprite(texture("Obstacle01.png", "T_Obstacle01"), "SPR_Obstacle01", (200, 200), (0, 0), (200, 200))
    sheet, c = texture("Explosion01.png", "T_Explosion01"), EXPLOSION_CELL
    explosion = flipbook([sprite(sheet, "SPR_Explosion01_%02d" % i, (c * EXPLOSION_FRAMES, c), (i * c, 0), (c, c))
                          for i in range(EXPLOSION_FRAMES)], "FB_Explosion01")
    real = '"real",PinSubCategory="double"'
    bomb = create(BOMB, LEVEL02, DAMAGE_ZONE, {
        "FallSpeed": (real, 5), "DestroyBelowZ": (real, 5), "Exploding": ('"bool"', 2053), "HitTicks": ('"int"', 2053)},
        bomb_graph, BOMB_DEFAULTS, "Bomb")
    dress_bomb(bomb, picture, explosion)
    create(SPAWNER, LEVEL02, COMPONENT, dict({k: (real, 5) for k in SPAWNER_DEFAULTS}, NextAt=(real, 2053)),
           spawner_graph, SPAWNER_DEFAULTS, "Bomb")
    unreal.log("BOMB done")


if __name__ == "__main__":
    main()
