"""Create the Level 1 exit (UE 5.4): BP_Bonus_1 and its message WBP_MissingItems.

Already run for this project; add_bonus_exit_to_level01.py puts the exit in the level.
Creates new assets only and stops if one of them already exists. No level is changed.
Run it only as a commandlet (-run=pythonscript) with the editor closed: the engine reports a
crash while that process shuts down, after every asset has been saved.

BP_Bonus_1, when the player touches it, looks for the three item ids in
BP_CollectibleGameInstance.CollectedItems:
  all there   -> opens NextLevel (the Game Instance, and so the items, stay alive)
  some absent -> shows how many are missing for MessageSeconds
"""
import os
import sys
import tempfile
import unreal

sys.dont_write_bytecode = True
PROJECT = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
sys.path.insert(0, os.path.join(PROJECT, "Tools", "PinkMonster"))
import pink_monster_anim_graph as t3d     # writes blueprint graphs as editor copy/paste text

NAME, FOLDER = "BP_Bonus_1", "/Game/Levels/Level01"
WIDGET, UI = "WBP_MissingItems", "/Game/Art/UI"
PROPS = "/Game/Art/Props/Bonus"
NEXT_LEVEL = "/Game/Levels/L_Level02"
ITEMS = ("PurplePotion", "SealedLetter", "LeatherWaterskin")
MESSAGE_SECONDS = 2.0
ART_SIZE = (273, 152)                     # Bonus_1.png
PICTURE_Z = 110.0                         # centre of the picture above the ground
TRIGGER_HALF = (70.0, 100.0, 95.0)        # the arrow and the steps under it, not the wing tips
TRIGGER_Z = 95.0

CORE = "/Script/CoreUObject.Class'%s'"
GI = "/Script/Engine.BlueprintGeneratedClass'/Game/Art/Props/Collectibles/BP_CollectibleGameInstance.BP_CollectibleGameInstance_C'"
WBP = "/Script/UMG.WidgetBlueprintGeneratedClass'%s/%s.%s_C'" % (UI, WIDGET, WIDGET)
ACTOR, CHARACTER, WORLD = "/Script/Engine.Actor", "/Script/Engine.Character", "/Script/Engine.World"
OBJECT, TEXTBLOCK = "/Script/CoreUObject.Object", "/Script/UMG.TextBlock"
MATH, ARRAY = "/Script/Engine.KismetMathLibrary", "/Script/Engine.KismetArrayLibrary"
STRING, TEXT = "/Script/Engine.KismetStringLibrary", "/Script/Engine.KismetTextLibrary"
SYSTEM, GAME = "/Script/Engine.KismetSystemLibrary", "/Script/Engine.GameplayStatics"
LATENT = "/Script/CoreUObject.ScriptStruct'/Script/Engine.LatentActionInfo'"
VARIABLES = {     # name: (type text, flags); 5 = editable
    "MessageWidget": ('"object",PinSubCategoryObject="%s"' % WBP, 2053),
    "NextLevel": ('"softobject",PinSubCategoryObject="%s"' % (CORE % WORLD), 5),
    "MessageSeconds": ('"real",PinSubCategory="double"', 5),
}

EAL = unreal.EditorAssetLibrary
BEL = unreal.BlueprintEditorLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

_ptype = t3d.ptype


def ptype(kind):
    if kind in ("int", "name", "string", "text"):
        return kind, "", "None"
    if kind == "names":                   # array of names; the container is in the pin's extra text
        return "name", "", "None"
    if kind.startswith("soft:"):
        return "softobject", "", '"%s"' % (CORE % kind[5:])
    if kind.startswith("enum:"):
        return "byte", "", "\"/Script/CoreUObject.Enum'%s'\"" % kind[5:]
    if kind.startswith("raw:"):           # a blueprint class, already written out
        return "object", "", '"%s"' % kind[4:]
    return _ptype(kind)


t3d.ptype, t3d.BP = ptype, NAME


@unreal.uclass()
class BonusExitImportHolder(unreal.Actor):
    held = unreal.uproperty(unreal.Object)


def static(g, name, pos, owner, func, pins, pure=True, cls="K2Node_CallFunction"):
    head = [] if pure else [("execute", "in", "exec"), ("then", "out", "exec")]
    short = owner.rsplit(".", 1)[1]
    head.append(("self", "in", owner, 'bHidden=True,DefaultObject="/Script/Engine.Default__%s",' % short))
    props = (["bIsPureFunc=True"] if pure else []) + [
        'FunctionReference=(MemberParent="%s",MemberName="%s")' % (CORE % owner, func)]
    return g.node(name, "/Script/BlueprintGraph." + cls, pos, props, head + pins)


def get_list(g, name, pos):
    array = "PinType.ContainerType=Array,"
    return g.node(name, "/Script/BlueprintGraph.K2Node_VariableGet", pos, [
        'VariableReference=(MemberParent="%s",MemberName="CollectedItems")' % GI, "SelfContextInfo=NotSelfContext"],
        [("CollectedItems", "out", "names", array), ("self", "in", "raw:" + GI)])


def build_graph():
    g = t3d.Graph()
    widget = "raw:" + WBP
    g.node("Overlap", "/Script/BlueprintGraph.K2Node_Event", (0, 0), [
        'EventReference=(MemberParent="%s",MemberName="ReceiveActorBeginOverlap")' % (CORE % ACTOR),
        "bOverrideFunction=True"], [
        ("OutputDelegate", "out", "delegate"), ("then", "out", "exec"), ("OtherActor", "out", ACTOR)])
    g.node("IsPlayer", "/Script/BlueprintGraph.K2Node_DynamicCast", (260, 0), ['TargetType="%s"' % (CORE % CHARACTER)], [
        ("execute", "in", "exec"), ("then", "out", "exec"), ("CastFailed", "out", "exec"),
        ("Object", "in", OBJECT), ("AsCharacter", "out", CHARACTER)])
    static(g, "GameInst", (260, 200), GAME, "GetGameInstance", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("ReturnValue", "out", "/Script/Engine.GameInstance")])
    g.node("State", "/Script/BlueprintGraph.K2Node_DynamicCast", (540, 0), ['TargetType="%s"' % GI], [
        ("execute", "in", "exec"), ("then", "out", "exec"), ("CastFailed", "out", "exec"),
        ("Object", "in", OBJECT), ("AsBP Collectible Game Instance", "out", "raw:" + GI)])
    get_list(g, "List", (820, 220))
    ref = "PinType.bIsReference=True,PinType.bIsConst=True,"
    for i, item in enumerate(ITEMS):
        n = str(i + 1)
        static(g, "Has" + n, (1060, 160 + i * 160), ARRAY, "Array_Contains", [
            ("TargetArray", "in", "names", "PinType.ContainerType=Array," + ref),
            ("ItemToFind", "in", "name", ref + 'DefaultValue="%s",' % item), ("ReturnValue", "out", "bool")],
            cls="K2Node_CallArrayFunction")
        static(g, "One" + n, (1320, 160 + i * 160), MATH, "Conv_BoolToInt", [
            ("InBool", "in", "bool"), ("ReturnValue", "out", "int")])
        g.link("List.CollectedItems", "Has%s.TargetArray" % n)
        g.link("Has%s.ReturnValue" % n, "One%s.InBool" % n)
    two = [("A", "in", "int"), ("B", "in", "int"), ("ReturnValue", "out", "int")]
    static(g, "Sum12", (1560, 200), MATH, "Add_IntInt", two)
    static(g, "Found", (1760, 280), MATH, "Add_IntInt", two)
    static(g, "Missing", (1960, 280), MATH, "Subtract_IntInt", [
        ("A", "in", "int", 'DefaultValue="%d",' % len(ITEMS)), ("B", "in", "int"), ("ReturnValue", "out", "int")])
    static(g, "Complete", (2160, 140), MATH, "LessEqual_IntInt", [
        ("A", "in", "int"), ("B", "in", "int", 'DefaultValue="0",'), ("ReturnValue", "out", "bool")])
    g.branch("IfComplete", (2360, 0))
    g.get("GetNext", (2360, -120), "NextLevel", "soft:" + WORLD)
    static(g, "Open", (2640, -200), GAME, "OpenLevelBySoftObjectPtr", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("Level", "in", "soft:" + WORLD),
        ("bAbsolute", "in", "bool", 'DefaultValue="true",'), ("Options", "in", "string")], pure=False)

    # One message widget, made on first use and then shown / hidden.
    g.get("Old", (2400, 320), "MessageWidget", widget)
    static(g, "HasOld", (2580, 300), SYSTEM, "IsValid", [("Object", "in", OBJECT), ("ReturnValue", "out", "bool")])
    g.branch("IfOld", (2780, 120))
    g.node("Make", "/Script/UMGEditor.K2Node_CreateWidget", (3020, 220), [], [
        ("execute", "in", "exec"), ("then", "out", "exec"),
        ("Class", "in", "class:/Script/UMG.UserWidget", 'DefaultObject="%s/%s.%s_C",' % (UI, WIDGET, WIDGET)),
        ("ReturnValue", "out", widget), ("OwningPlayer", "in", "/Script/Engine.PlayerController")])
    g.node("Keep", "/Script/BlueprintGraph.K2Node_VariableSet", (3280, 220), [
        'VariableReference=(MemberName="MessageWidget",MemberGuid=%s,bSelfContext=True)' % t3d.guid("var", "MessageWidget")], [
        ("execute", "in", "exec"), ("then", "out", "exec"), ("MessageWidget", "in", widget), ("Output_Get", "out", widget)])
    g.call("Add", (3520, 220), "/Script/UMG.UserWidget", "AddToViewport", [("ZOrder", "in", "int", 'DefaultValue="20",')])

    static(g, "Number", (3300, 480), STRING, "Conv_IntToString", [("InInt", "in", "int"), ("ReturnValue", "out", "string")])
    join = lambda a, b: [("A", "in", "string", a), ("B", "in", "string", b), ("ReturnValue", "out", "string")]
    static(g, "Front", (3500, 480), STRING, "Concat_StrStr", join('DefaultValue="還缺少 ",', ""))
    static(g, "Whole", (3700, 480), STRING, "Concat_StrStr", join("", 'DefaultValue=" 樣道具",'))
    static(g, "AsText", (3900, 480), TEXT, "Conv_StringToText", [("InString", "in", "string"), ("ReturnValue", "out", "text")])
    g.get("W1", (3700, 340), "MessageWidget", widget)
    g.node("Label", "/Script/BlueprintGraph.K2Node_VariableGet", (3900, 340), [
        'VariableReference=(MemberParent="%s",MemberName="Message")' % WBP, "SelfContextInfo=NotSelfContext"],
        [("Message", "out", TEXTBLOCK), ("self", "in", widget)])
    g.call("SetText", (4140, 120), TEXTBLOCK, "SetText", [("InText", "in", "text")])
    enum = "/Script/UMG.ESlateVisibility"
    for name, x, value in (("Show", 4400, "HitTestInvisible"), ("Hide", 5000, "Collapsed")):
        g.call(name, (x, 120), "/Script/UMG.Widget", "SetVisibility", [("InVisibility", "in", "enum:" + enum, 'DefaultValue="%s",' % value)])
        g.get("W" + name, (x - 200, 300), "MessageWidget", widget)
        g.link("W%s.MessageWidget" % name, name + ".self")
    # Retriggerable: touching the exit again restarts the two seconds.
    static(g, "Wait", (4700, 120), SYSTEM, "RetriggerableDelay", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("Duration", "in", "float"),
        ("LatentInfo", "in", LATENT, 'bHidden=True,DefaultValue="LatentInfo",')], pure=False)
    g.get("Seconds", (4460, 420), "MessageSeconds", "real")
    for a, b in (
        ("Overlap.then", "IsPlayer.execute"), ("Overlap.OtherActor", "IsPlayer.Object"), ("IsPlayer.then", "State.execute"),
        ("GameInst.ReturnValue", "State.Object"), ("State.AsBP Collectible Game Instance", "List.self"),
        ("State.then", "IfComplete.execute"), ("One1.ReturnValue", "Sum12.A"), ("One2.ReturnValue", "Sum12.B"),
        ("Sum12.ReturnValue", "Found.A"), ("One3.ReturnValue", "Found.B"), ("Found.ReturnValue", "Missing.B"),
        ("Missing.ReturnValue", "Complete.A"), ("Complete.ReturnValue", "IfComplete.Condition"),
        ("IfComplete.then", "Open.execute"), ("GetNext.NextLevel", "Open.Level"), ("IfComplete.else", "IfOld.execute"),
        ("Old.MessageWidget", "HasOld.Object"), ("HasOld.ReturnValue", "IfOld.Condition"), ("IfOld.then", "SetText.execute"),
        ("IfOld.else", "Make.execute"), ("Make.then", "Keep.execute"), ("Make.ReturnValue", "Keep.MessageWidget"),
        ("Keep.then", "Add.execute"), ("Keep.Output_Get", "Add.self"), ("Add.then", "SetText.execute"),
        ("Missing.ReturnValue", "Number.InInt"), ("Number.ReturnValue", "Front.B"), ("Front.ReturnValue", "Whole.A"),
        ("Whole.ReturnValue", "AsText.InString"), ("AsText.ReturnValue", "SetText.InText"),
        ("W1.MessageWidget", "Label.self"), ("Label.Message", "SetText.self"), ("SetText.then", "Show.execute"),
        ("Show.then", "Wait.execute"), ("Seconds.MessageSeconds", "Wait.Duration"), ("Wait.then", "Hide.execute"),
    ):
        g.link(a, b)
    return g


def blueprint_text():
    g = build_graph()
    rows = ['NewVariables(%d)=(VarName="%s",VarGuid=%s,VarType=(PinCategory=%s),FriendlyName="%s",'
            'Category=NSLOCTEXT("Level01","Exit","Exit"),PropertyFlags=%d)' % (i, v, t3d.guid("var", v), kind, v, flags)
            for i, (v, (kind, flags)) in enumerate(VARIABLES.items())]
    nodes = ["Nodes(%d)=\"%s'%s'\"" % (i, v[0], n) for i, (n, v) in enumerate(g.nodes.items())]
    return "\n".join([
        'Begin Object Class=/Script/Engine.Blueprint Name="%s"' % NAME,
        'Begin Object Class=/Script/Engine.EdGraph Name="EventGraph"', g.text(1),
        'Schema="%s"' % (CORE % "/Script/BlueprintGraph.EdGraphSchema_K2"), *nodes,
        "bAllowDeletion=False", "GraphGuid=" + t3d.guid("graph"), "End Object",
        'ParentClass="%s"' % (CORE % ACTOR), "BlueprintSystemVersion=2",
        "UbergraphPages(0)=\"/Script/Engine.EdGraph'EventGraph'\"", *rows, "BlueprintGuid=" + t3d.guid("bp"), "End Object"])


def widget_text():
    tree = "%s:WidgetTree" % WIDGET
    return "\n".join([
        'Begin Object Class=/Script/UMGEditor.WidgetBlueprint Name="%s"' % WIDGET,
        'Begin Object Class=/Script/UMG.WidgetTree Name="WidgetTree"',
        'Begin Object Class=/Script/UMG.Overlay Name="Root"',
        'Begin Object Class=/Script/UMG.OverlaySlot Name="Slot1"', "End Object", "End Object",
        'Begin Object Class=/Script/UMG.TextBlock Name="Message"', "End Object",
        'Begin Object Name="Root"', 'Begin Object Name="Slot1"', "Padding=(Top=150.000000)",
        "HorizontalAlignment=HAlign_Center", "Parent=\"/Script/UMG.Overlay'%s.Root'\"" % tree,
        "Content=\"/Script/UMG.TextBlock'%s.Message'\"" % tree, "End Object",
        "Slots(0)=\"/Script/UMG.OverlaySlot'Slot1'\"", "Visibility=HitTestInvisible", "End Object",
        'Begin Object Name="Message"', "bIsVariable=True", 'Text=INVTEXT("還缺少道具")',
        "ColorAndOpacity=(SpecifiedColor=(R=1.0,G=0.75,B=0.2,A=1.0))",
        "Font=(OutlineSettings=(OutlineSize=5,OutlineColor=(R=0.1,G=0.05,B=0.02,A=1.0)),Size=48.0)",
        "Slot=\"/Script/UMG.OverlaySlot'%s.Root.Slot1'\"" % tree, "Visibility=HitTestInvisible", "End Object",
        "RootWidget=\"/Script/UMG.Overlay'Root'\"", "End Object",
        'WidgetTree="WidgetTree"', 'ParentClass="%s"' % (CORE % "/Script/UMG.UserWidget"),
        "BlueprintSystemVersion=2", "BlueprintGuid=" + t3d.guid("widget"), "End Object"])


def import_object(name, cls, body):
    """Import one object through a temporary actor and return it (see build_playable_pink_monster.py)."""
    holder = BonusExitImportHolder.static_class()
    path = os.path.join(tempfile.gettempdir(), "bonus_exit_t3d")      # no extension: see ULevelFactory
    with open(path, "w", encoding="utf-16") as f:
        f.write("\n".join([
            "Begin Map Name=/Temp/BonusExitImport", "Begin Level",
            "Begin Actor Class=%s Name=BonusExitImport" % holder.get_path_name(), body,
            "Held=\"%s'%s'\"" % (cls, name), "End Actor", "End Level", "End Map", ""]))
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(world, 'MAP IMPORTADD FILE="%s"' % path.replace("\\", "/"))
    os.remove(path)
    for actor in ACTORS.get_all_level_actors():
        if isinstance(actor, BonusExitImportHolder):
            held = actor.get_editor_property("held")
            if held and held.get_name() == name:
                return held
    raise RuntimeError("Could not import " + name)


def save(asset):
    if not EAL.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + asset.get_path_name())
    unreal.log("BONUS created: " + asset.get_path_name())


def picture():
    task = unreal.AssetImportTask()
    task.set_editor_properties({
        "filename": os.path.join(PROJECT, "ART", "Props", "Props", "Bonus_1.png"), "destination_path": PROPS,
        "destination_name": "T_Bonus_1", "automated": True, "replace_existing": False, "save": False,
        "factory": unreal.TextureFactory()})
    TOOLS.import_asset_tasks([task])
    tex = EAL.load_asset(PROPS + "/T_Bonus_1")
    tex.set_editor_properties({
        "filter": unreal.TextureFilter.TF_BILINEAR, "mip_gen_settings": unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS,
        "compression_settings": unreal.TextureCompressionSettings.TC_EDITOR_ICON,
        "lod_group": unreal.TextureGroup.TEXTUREGROUP_UI, "never_stream": True, "srgb": True})
    save(tex)
    sprite = TOOLS.create_asset("SPR_Bonus_1", PROPS, unreal.PaperSprite, unreal.PaperSpriteFactory())
    size = unreal.Vector2D(*ART_SIZE)
    sprite.set_editor_property("source_texture", tex)
    sprite.set_editor_property("source_texture_dimension", size)
    sprite.set_editor_property("source_uv", unreal.Vector2D(0, 0))
    sprite.set_editor_property("source_dimension", size)
    sprite.set_editor_property("pixels_per_unreal_unit", 1.0)
    geometry = sprite.get_editor_property("render_geometry")
    geometry.set_editor_property("geometry_type", unreal.SpritePolygonMode.SOURCE_BOUNDING_BOX)
    sprite.set_editor_property("render_geometry", geometry)
    sprite.set_editor_property("default_material", unreal.load_asset("/Paper2D/TranslucentUnlitSpriteMaterial"))
    sprite.set_editor_property("sprite_collision_domain", unreal.SpriteCollisionMode.NONE)
    save(sprite)
    return sprite


def add_component(bp, cls, name):
    subsystem = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    root = subsystem.k2_gather_subobject_data_for_blueprint(bp)[0]
    handle, reason = subsystem.add_new_subobject(
        unreal.AddNewSubobjectParams(parent_handle=root, new_class=cls, blueprint_context=bp))
    if not lib.is_handle_valid(handle):
        raise RuntimeError("Could not add %s: %s" % (name, reason))
    subsystem.rename_subobject(handle, unreal.Text(name))
    return lib.get_object(lib.get_data(handle))


def main():
    for path in (FOLDER + "/" + NAME, UI + "/" + WIDGET, PROPS + "/T_Bonus_1", PROPS + "/SPR_Bonus_1"):
        if EAL.does_asset_exist(path):
            raise RuntimeError(path + " already exists; nothing was changed.")
    if not EAL.does_asset_exist(NEXT_LEVEL):
        raise RuntimeError("Missing " + NEXT_LEVEL)
    sprite = picture()

    held = import_object(WIDGET, "/Script/UMGEditor.WidgetBlueprint", widget_text())
    widget = TOOLS.duplicate_asset(WIDGET, UI, held)
    BEL.compile_blueprint(widget)
    save(widget)

    held = import_object(NAME, "/Script/Engine.Blueprint", blueprint_text())
    BEL.compile_blueprint(held)      # an actor blueprint needs its class before it can be duplicated
    bp = TOOLS.duplicate_asset(NAME, FOLDER, held)
    scene = add_component(bp, unreal.SceneComponent, "Root")     # actor location = the ground under the exit
    box = add_component(bp, unreal.BoxComponent, "Trigger")
    box.set_editor_property("relative_location", unreal.Vector(0, 0, TRIGGER_Z))
    box.set_editor_property("box_extent", unreal.Vector(*TRIGGER_HALF))
    box.set_collision_profile_name("OverlapOnlyPawn")
    box.set_editor_property("generate_overlap_events", True)
    image = add_component(bp, unreal.PaperSpriteComponent, "Picture")
    image.set_editor_property("relative_location", unreal.Vector(0, -30, PICTURE_Z))
    image.set_editor_property("source_sprite", sprite)
    image.set_editor_property("cast_shadow", False)
    image.set_editor_property("translucency_sort_priority", 6)
    image.set_collision_profile_name("NoCollision")
    BEL.compile_blueprint(bp)
    cdo = unreal.get_default_object(bp.generated_class())
    cdo.set_editor_property("NextLevel", EAL.load_asset(NEXT_LEVEL))
    cdo.set_editor_property("MessageSeconds", MESSAGE_SECONDS)
    save(bp)
    unreal.log("BONUS done, opens " + str(cdo.get_editor_property("NextLevel")))


main()
