"""Create the Level 2 countdown assets (UE 5.4).

Already run for this project; add_timer_to_level02.py connects them.
Creates new assets only and stops if one of them already exists. No level is changed.
Run it only as a commandlet (-run=pythonscript) with the editor closed.

BP_PinkMonsterGameInstance  holds SavedHealth; becomes the parent of BP_CollectibleGameInstance
BPC_HealthCarry             on BP_PinkMonster: keeps SavedHealth up to date in every level and
                            gives it back to the character when L_Level02 starts
BPC_Level02Timer            on BP_Level02_GameMode: counts down TimeLimit seconds, then reopens
                            the level
WBP_Level02Timer            the number at the top centre of the screen
"""
import os
import sys
import tempfile
import unreal

sys.dont_write_bytecode = True
PROJECT = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
sys.path.insert(0, os.path.join(PROJECT, "Tools", "PinkMonster"))
import pink_monster_anim_graph as t3d     # writes blueprint graphs as editor copy/paste text

PINK, LEVEL02, UI = "/Game/Art/Characters/PinkMonster/Blueprints", "/Game/Levels/Level02", "/Game/Art/UI"
STATE, CARRY, TIMER, WIDGET = "BP_PinkMonsterGameInstance", "BPC_HealthCarry", "BPC_Level02Timer", "WBP_Level02Timer"
TIME_LIMIT = 60.0
KEEP_IN_LEVEL = "L_Level02"

CORE = "/Script/CoreUObject.Class'%s'"


def bp_class(folder, name, kind="/Script/Engine.BlueprintGeneratedClass"):
    return "%s'%s/%s.%s_C'" % (kind, folder, name, name)


GI = bp_class(PINK, STATE)
HEALTH = bp_class(PINK, "BPC_PinkMonsterHealth")
WBP_KIND = "/Script/UMG.WidgetBlueprintGeneratedClass"
HEARTS, TIMER_UI = bp_class(UI, "WBP_PinkMonsterHealth", WBP_KIND), bp_class(UI, WIDGET, WBP_KIND)
ACTOR, COMPONENT, OBJECT = "/Script/Engine.Actor", "/Script/Engine.ActorComponent", "/Script/CoreUObject.Object"
TEXTBLOCK, IMAGE, WIDGET_BASE = "/Script/UMG.TextBlock", "/Script/UMG.Image", "/Script/UMG.Widget"
MATH, STRING, TEXT = ("/Script/Engine.Kismet%sLibrary" % x for x in ("Math", "String", "Text"))
SYSTEM, GAME = "/Script/Engine.KismetSystemLibrary", "/Script/Engine.GameplayStatics"

EAL = unreal.EditorAssetLibrary
BEL = unreal.BlueprintEditorLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ACTORS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

_ptype = t3d.ptype


def ptype(kind):
    if kind in ("int", "name", "string", "text"):
        return kind, "", "None"
    if kind.startswith("raw:"):           # a blueprint class, already written out
        return "object", "", '"%s"' % kind[4:]
    return _ptype(kind)


t3d.ptype = ptype


@unreal.uclass()
class Level02TimerImportHolder(unreal.Actor):
    held = unreal.uproperty(unreal.Object)


# ---- node helpers ---------------------------------------------------------------------------

def static(g, name, pos, owner, func, pins, pure=True):
    head = [] if pure else [("execute", "in", "exec"), ("then", "out", "exec")]
    head.append(("self", "in", owner, 'bHidden=True,DefaultObject="/Script/Engine.Default__%s",' % owner.rsplit(".", 1)[1]))
    props = (["bIsPureFunc=True"] if pure else []) + [
        'FunctionReference=(MemberParent="%s",MemberName="%s")' % (CORE % owner, func)]
    return g.node(name, "/Script/BlueprintGraph.K2Node_CallFunction", pos, props, head + pins)


def event(g, name, pos, func, pins=(), owner=COMPONENT):
    g.node(name, "/Script/BlueprintGraph.K2Node_Event", pos, [
        'EventReference=(MemberParent="%s",MemberName="%s")' % (CORE % owner, func), "bOverrideFunction=True"],
        [("OutputDelegate", "out", "delegate"), ("then", "out", "exec"), *pins])


def get_on(g, name, pos, var, kind, owner):
    g.node(name, "/Script/BlueprintGraph.K2Node_VariableGet", pos, [
        'VariableReference=(MemberParent="%s",MemberName="%s")' % (owner, var), "SelfContextInfo=NotSelfContext"],
        [(var, "out", kind), ("self", "in", "raw:" + owner)])


def set_on(g, name, pos, var, kind, owner=None, default=""):
    """Set a variable of this blueprint, or of another one when owner is given."""
    if owner:
        props = ['VariableReference=(MemberParent="%s",MemberName="%s")' % (owner, var), "SelfContextInfo=NotSelfContext"]
        extra = [("self", "in", "raw:" + owner)]
    else:
        props, extra = ['VariableReference=(MemberName="%s",MemberGuid=%s,bSelfContext=True)' % (var, t3d.guid("var", var))], []
    g.node(name, "/Script/BlueprintGraph.K2Node_VariableSet", pos, props, [
        ("execute", "in", "exec"), ("then", "out", "exec"), (var, "in", kind, default), ("Output_Get", "out", kind)] + extra)


def valid(g, name, pos):
    static(g, name, pos, SYSTEM, "IsValid", [("Object", "in", OBJECT), ("ReturnValue", "out", "bool")])


def saved_state(g, n, pos):
    """Cast the Game Instance to the class that holds SavedHealth."""
    static(g, "GameInst" + n, (pos[0] - 260, pos[1] + 160), GAME, "GetGameInstance", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("ReturnValue", "out", "/Script/Engine.GameInstance")])
    g.node("State" + n, "/Script/BlueprintGraph.K2Node_DynamicCast", pos, ['TargetType="%s"' % GI], [
        ("execute", "in", "exec"), ("then", "out", "exec"), ("CastFailed", "out", "exec"),
        ("Object", "in", OBJECT), ("AsBP Pink Monster Game Instance", "out", "raw:" + GI)])
    g.link("GameInst%s.ReturnValue" % n, "State%s.Object" % n)


def level_name(g, pos):
    static(g, "LevelName", pos, GAME, "GetCurrentLevelName", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("bRemovePrefixString", "in", "bool", 'DefaultValue="true",'),
        ("ReturnValue", "out", "string")], pure=False)


def owner_node(g, pos):
    g.call("Owner", pos, COMPONENT, "GetOwner", [("ReturnValue", "out", ACTOR)], pure=True)


def links(g, *pairs):
    for a, b in pairs:
        g.link(a, b)


# ---- graphs ---------------------------------------------------------------------------------

def carry_graph():
    g = t3d.Graph()
    state_pin, health = "AsBP Pink Monster Game Instance", "raw:" + HEALTH
    # Level start: find the health component; in KeepInLevel give it the saved value.
    event(g, "Begin", (0, 0), "ReceiveBeginPlay")
    owner_node(g, (0, 180))
    g.call("FindHealth", (220, 180), ACTOR, "GetComponentByClass", [
        ("ComponentClass", "in", "class:" + COMPONENT, 'DefaultObject="%s/BPC_PinkMonsterHealth.BPC_PinkMonsterHealth_C",' % PINK),
        ("ReturnValue", "out", health)], pure=True)
    set_on(g, "SetHealthRef", (480, 0), "PlayerHealth", health)
    g.call("TickAfter", (740, 0), COMPONENT, "AddTickPrerequisiteComponent", [("PrerequisiteComponent", "in", COMPONENT)])
    level_name(g, (1020, 0))
    g.get("KeepIn", (1020, 220), "KeepInLevel", "string")
    static(g, "IsKeepLevel", (1300, 180), STRING, "EqualEqual_StriStri", [
        ("A", "in", "string"), ("B", "in", "string"), ("ReturnValue", "out", "bool")])
    g.branch("IfKeepLevel", (1300, 0))
    saved_state(g, "1", (1560, 0))
    get_on(g, "Saved", (1820, 180), "SavedHealth", "int", GI)
    static(g, "HasSaved", (2020, 180), MATH, "Greater_IntInt", [
        ("A", "in", "int"), ("B", "in", "int", 'DefaultValue="0",'), ("ReturnValue", "out", "bool")])
    g.branch("IfSaved", (2060, 0))
    g.get("H1", (2060, 340), "PlayerHealth", health)
    set_on(g, "GiveBack", (2320, 0), "Health", "int", HEALTH)
    links(g, ("Begin.then", "SetHealthRef.execute"), ("Owner.ReturnValue", "FindHealth.self"),
          ("FindHealth.ReturnValue", "SetHealthRef.PlayerHealth"), ("SetHealthRef.then", "TickAfter.execute"),
          ("SetHealthRef.Output_Get", "TickAfter.PrerequisiteComponent"), ("TickAfter.then", "LevelName.execute"),
          ("LevelName.then", "IfKeepLevel.execute"), ("LevelName.ReturnValue", "IsKeepLevel.A"),
          ("KeepIn.KeepInLevel", "IsKeepLevel.B"), ("IsKeepLevel.ReturnValue", "IfKeepLevel.Condition"),
          ("IfKeepLevel.then", "State1.execute"), ("State1." + state_pin, "Saved.self"), ("State1.then", "IfSaved.execute"),
          ("Saved.SavedHealth", "HasSaved.A"), ("HasSaved.ReturnValue", "IfSaved.Condition"),
          ("IfSaved.then", "GiveBack.execute"), ("Saved.SavedHealth", "GiveBack.Health"), ("H1.PlayerHealth", "GiveBack.self"))

    # Every frame, after the health component: remember the value. Never below 1, because a
    # level that starts with 0 hearts would restart forever.
    y = 700
    event(g, "Tick", (0, y), "ReceiveTick", [("DeltaSeconds", "out", "float")])
    g.get("H2", (0, y + 200), "PlayerHealth", health)
    valid(g, "HasHealth", (220, y + 160))
    g.branch("IfHealth", (460, y))
    saved_state(g, "2", (720, y))
    get_on(g, "Now", (720, y + 360), "Health", "int", HEALTH)
    static(g, "AtLeast1", (940, y + 360), MATH, "Max", [
        ("A", "in", "int"), ("B", "in", "int", 'DefaultValue="1",'), ("ReturnValue", "out", "int")])
    set_on(g, "Remember", (1020, y), "SavedHealth", "int", GI)
    # The hearts are only redrawn on damage, so draw them once for the value given back.
    g.get("Drawn", (1020, y + 220), "HeartsDrawn", "bool")
    g.branch("IfDrawn", (1280, y))
    get_on(g, "Hud", (1280, y + 260), "HealthWidget", "raw:" + HEARTS, HEALTH)
    valid(g, "HasHud", (1480, y + 160))
    g.branch("IfHud", (1560, y + 20))
    links(g, ("Tick.then", "IfHealth.execute"), ("H2.PlayerHealth", "HasHealth.Object"), ("HasHealth.ReturnValue", "IfHealth.Condition"),
          ("IfHealth.then", "State2.execute"), ("H2.PlayerHealth", "Now.self"), ("Now.Health", "AtLeast1.A"),
          ("State2.then", "Remember.execute"), ("State2." + state_pin, "Remember.self"), ("AtLeast1.ReturnValue", "Remember.SavedHealth"),
          ("Remember.then", "IfDrawn.execute"), ("Drawn.HeartsDrawn", "IfDrawn.Condition"), ("IfDrawn.else", "IfHud.execute"),
          ("H2.PlayerHealth", "Hud.self"), ("Hud.HealthWidget", "HasHud.Object"), ("HasHud.ReturnValue", "IfHud.Condition"))
    before = "IfHud.then"
    for i in (1, 2, 3):
        n, x = str(i), 1560 + i * 300
        static(g, "Has" + n, (x - 160, y + 420), MATH, "GreaterEqual_IntInt", [
            ("A", "in", "int"), ("B", "in", "int", 'DefaultValue="%d",' % i), ("ReturnValue", "out", "bool")])
        static(g, "Alpha" + n, (x - 20, y + 260), MATH, "SelectFloat", [      # same values as BPC_PinkMonsterHealth
            ("A", "in", "real", 'DefaultValue="1.0",'), ("B", "in", "real", 'DefaultValue="0.2",'),
            ("bPickA", "in", "bool"), ("ReturnValue", "out", "real")])
        get_on(g, "Heart" + n, (x - 160, y + 160), "Heart" + n, IMAGE, HEARTS)
        g.call("Show" + n, (x, y), WIDGET_BASE, "SetRenderOpacity", [("InOpacity", "in", "float")])
        links(g, ("Now.Health", "Has%s.A" % n), ("Has%s.ReturnValue" % n, "Alpha%s.bPickA" % n),
              ("Alpha%s.ReturnValue" % n, "Show%s.InOpacity" % n), ("Hud.HealthWidget", "Heart%s.self" % n),
              ("Heart%s.Heart%s" % (n, n), "Show%s.self" % n), (before, "Show%s.execute" % n))
        before = "Show%s.then" % n
    set_on(g, "SetDrawn", (2760, y), "HeartsDrawn", "bool", default='DefaultValue="true",')
    g.link(before, "SetDrawn.execute")
    return g


def timer_graph():
    g = t3d.Graph()
    ui = "raw:" + TIMER_UI
    event(g, "Tick", (0, 0), "ReceiveTick", [("DeltaSeconds", "out", "float")])
    g.get("W0", (0, 200), "TimerWidget", ui)
    valid(g, "HasWidget", (180, 160))
    g.branch("IfWidget", (300, 0))
    g.node("Create", "/Script/UMGEditor.K2Node_CreateWidget", (560, 160), [], [
        ("execute", "in", "exec"), ("then", "out", "exec"),
        ("Class", "in", "class:/Script/UMG.UserWidget", 'DefaultObject="%s/%s.%s_C",' % (UI, WIDGET, WIDGET)),
        ("ReturnValue", "out", ui), ("OwningPlayer", "in", "/Script/Engine.PlayerController")])
    set_on(g, "Keep", (820, 160), "TimerWidget", ui)
    g.call("Show", (1080, 160), "/Script/UMG.UserWidget", "AddToViewport", [("ZOrder", "in", "int", 'DefaultValue="10",')])
    # The owner (the game mode) is new each time the level is opened, so its age starts at 0.
    owner_node(g, (300, 480))
    g.call("Age", (500, 480), ACTOR, "GetGameTimeSinceCreation", [("ReturnValue", "out", "float")], pure=True)
    g.get("Limit", (500, 400), "TimeLimit", "real")
    static(g, "Left", (720, 420), MATH, "Subtract_DoubleDouble", [
        ("A", "in", "real"), ("B", "in", "real"), ("ReturnValue", "out", "real")])
    static(g, "Whole", (920, 480), MATH, "FCeil", [("A", "in", "real"), ("ReturnValue", "out", "int")])
    static(g, "NotNegative", (1080, 480), MATH, "Max", [
        ("A", "in", "int"), ("B", "in", "int", 'DefaultValue="0",'), ("ReturnValue", "out", "int")])
    static(g, "Digits", (1240, 480), STRING, "Conv_IntToString", [("InInt", "in", "int"), ("ReturnValue", "out", "string")])
    static(g, "AsText", (1400, 480), TEXT, "Conv_StringToText", [("InString", "in", "string"), ("ReturnValue", "out", "text")])
    g.get("W1", (1200, 340), "TimerWidget", ui)
    get_on(g, "Label", (1380, 340), "TimeText", TEXTBLOCK, TIMER_UI)
    g.call("SetText", (1600, 0), TEXTBLOCK, "SetText", [("InText", "in", "text")])
    static(g, "TimeUp", (1600, 220), MATH, "LessEqual_DoubleDouble", [
        ("A", "in", "real"), ("B", "in", "real", 'DefaultValue="0.0",'), ("ReturnValue", "out", "bool")])
    g.branch("IfTimeUp", (1860, 0))
    level_name(g, (2100, 0))
    static(g, "ToName", (2380, 180), STRING, "Conv_StringToName", [("InString", "in", "string"), ("ReturnValue", "out", "name")])
    static(g, "Restart", (2560, 0), GAME, "OpenLevel", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("LevelName", "in", "name"),
        ("bAbsolute", "in", "bool", 'DefaultValue="true",'), ("Options", "in", "string")], pure=False)
    links(g, ("Tick.then", "IfWidget.execute"), ("W0.TimerWidget", "HasWidget.Object"), ("HasWidget.ReturnValue", "IfWidget.Condition"),
          ("IfWidget.then", "SetText.execute"), ("IfWidget.else", "Create.execute"), ("Create.then", "Keep.execute"),
          ("Create.ReturnValue", "Keep.TimerWidget"), ("Keep.then", "Show.execute"), ("Keep.Output_Get", "Show.self"),
          ("Show.then", "SetText.execute"), ("Owner.ReturnValue", "Age.self"), ("Limit.TimeLimit", "Left.A"),
          ("Age.ReturnValue", "Left.B"), ("Left.ReturnValue", "Whole.A"), ("Left.ReturnValue", "TimeUp.A"),
          ("Whole.ReturnValue", "NotNegative.A"), ("NotNegative.ReturnValue", "Digits.InInt"),
          ("Digits.ReturnValue", "AsText.InString"), ("AsText.ReturnValue", "SetText.InText"), ("W1.TimerWidget", "Label.self"),
          ("Label.TimeText", "SetText.self"), ("SetText.then", "IfTimeUp.execute"), ("TimeUp.ReturnValue", "IfTimeUp.Condition"),
          ("IfTimeUp.then", "LevelName.execute"), ("LevelName.ReturnValue", "ToName.InString"),
          ("LevelName.then", "Restart.execute"), ("ToName.ReturnValue", "Restart.LevelName"))
    return g


# ---- assets ---------------------------------------------------------------------------------

def blueprint_text(name, parent, variables, graph, category="Timer"):
    """variables: name -> (type text, property flags); 5 = editable, 2053 = internal."""
    rows = ['NewVariables(%d)=(VarName="%s",VarGuid=%s,VarType=(PinCategory=%s),FriendlyName="%s",'
            'Category=NSLOCTEXT("Level02","%s","%s"),PropertyFlags=%d)' % (i, v, t3d.guid("var", v), kind, v, category, category, flags)
            for i, (v, (kind, flags)) in enumerate(variables.items())]
    nodes = ["Nodes(%d)=\"%s'%s'\"" % (i, v[0], n) for i, (n, v) in enumerate(graph.nodes.items())]
    return "\n".join([
        'Begin Object Class=/Script/Engine.Blueprint Name="%s"' % name,
        'Begin Object Class=/Script/Engine.EdGraph Name="EventGraph"', graph.text(1),
        'Schema="%s"' % (CORE % "/Script/BlueprintGraph.EdGraphSchema_K2"), *nodes,
        "bAllowDeletion=False", "GraphGuid=" + t3d.guid("graph"), "End Object",
        'ParentClass="%s"' % (parent if "'" in parent else CORE % parent), "BlueprintSystemVersion=2",
        "UbergraphPages(0)=\"/Script/Engine.EdGraph'EventGraph'\"", *rows, "BlueprintGuid=" + t3d.guid("bp"), "End Object"])


def widget_text():
    tree = "%s:WidgetTree" % WIDGET
    return "\n".join([
        'Begin Object Class=/Script/UMGEditor.WidgetBlueprint Name="%s"' % WIDGET,
        'Begin Object Class=/Script/UMG.WidgetTree Name="WidgetTree"',
        'Begin Object Class=/Script/UMG.Overlay Name="Root"',
        'Begin Object Class=/Script/UMG.OverlaySlot Name="Slot1"', "End Object", "End Object",
        'Begin Object Class=/Script/UMG.TextBlock Name="TimeText"', "End Object",
        'Begin Object Name="Root"', 'Begin Object Name="Slot1"', "Padding=(Top=16.000000)",
        "HorizontalAlignment=HAlign_Center", "VerticalAlignment=VAlign_Top", "Parent=\"/Script/UMG.Overlay'%s.Root'\"" % tree,
        "Content=\"/Script/UMG.TextBlock'%s.TimeText'\"" % tree, "End Object",
        "Slots(0)=\"/Script/UMG.OverlaySlot'Slot1'\"", "Visibility=HitTestInvisible", "End Object",
        'Begin Object Name="TimeText"', "bIsVariable=True", 'Text=INVTEXT("%d")' % TIME_LIMIT,
        "Justification=Center",
        "Font=(OutlineSettings=(OutlineSize=5,OutlineColor=(R=0.02,G=0.02,B=0.03,A=1.0)),Size=64.0)",
        "Slot=\"/Script/UMG.OverlaySlot'%s.Root.Slot1'\"" % tree, "Visibility=HitTestInvisible", "End Object",
        "RootWidget=\"/Script/UMG.Overlay'Root'\"", "End Object",
        'WidgetTree="WidgetTree"', 'ParentClass="%s"' % (CORE % "/Script/UMG.UserWidget"),
        "BlueprintSystemVersion=2", "BlueprintGuid=" + t3d.guid("widget"), "End Object"])


def import_object(name, cls, body):
    """Import one object through a temporary actor and return it (see build_playable_pink_monster.py)."""
    path = os.path.join(tempfile.gettempdir(), "level02_timer_t3d")      # no extension: see ULevelFactory
    with open(path, "w", encoding="utf-16") as f:
        f.write("\n".join([
            "Begin Map Name=/Temp/Level02TimerImport", "Begin Level",
            "Begin Actor Class=%s Name=Level02TimerImport" % Level02TimerImportHolder.static_class().get_path_name(), body,
            "Held=\"%s'%s'\"" % (cls, name), "End Actor", "End Level", "End Map", ""]))
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(world, 'MAP IMPORTADD FILE="%s"' % path.replace("\\", "/"))
    os.remove(path)
    for actor in ACTORS.get_all_level_actors():
        if isinstance(actor, Level02TimerImportHolder):
            held = actor.get_editor_property("held")
            if held and held.get_name() == name:
                return held
    raise RuntimeError("Could not import " + name)


def create(name, folder, parent, variables, graph, defaults, category="Timer"):
    t3d.BP = name                         # the ids of nodes, pins and variables are made from it
    held = import_object(name, "/Script/Engine.Blueprint", blueprint_text(name, parent, variables, graph(), category))
    BEL.compile_blueprint(held)
    bp = TOOLS.duplicate_asset(name, folder, held)
    BEL.compile_blueprint(bp)
    cdo = unreal.get_default_object(bp.generated_class())
    for key, value in defaults.items():
        cdo.set_editor_property(key, value)
    save(bp)
    return bp


def save(asset):
    if not EAL.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError("Could not save " + asset.get_path_name())
    unreal.log("LEVEL02 created: " + asset.get_path_name())


def main():
    for path in (PINK + "/" + STATE, PINK + "/" + CARRY, LEVEL02 + "/" + TIMER, UI + "/" + WIDGET):
        if EAL.does_asset_exist(path):
            raise RuntimeError(path + " already exists; nothing was changed.")
    t3d.BP = WIDGET
    widget = TOOLS.duplicate_asset(WIDGET, UI, import_object(WIDGET, "/Script/UMGEditor.WidgetBlueprint", widget_text()))
    BEL.compile_blueprint(widget)
    save(widget)

    obj = '"object",PinSubCategoryObject="%s"'
    create(STATE, PINK, "/Script/Engine.GameInstance", {"SavedHealth": ('"int"', 5)}, t3d.Graph, {})
    create(CARRY, PINK, COMPONENT, {
        "KeepInLevel": ('"string"', 5), "PlayerHealth": (obj % HEALTH, 2053), "HeartsDrawn": ('"bool"', 2053)},
        carry_graph, {"KeepInLevel": KEEP_IN_LEVEL})
    create(TIMER, LEVEL02, COMPONENT, {
        "TimeLimit": ('"real",PinSubCategory="double"', 5), "TimerWidget": (obj % TIMER_UI, 2053)},
        timer_graph, {"TimeLimit": TIME_LIMIT})
    unreal.log("TIMER done")


if __name__ == "__main__":      # build_falling_bombs.py uses the helpers above
    main()
