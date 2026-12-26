"""Create the ending of Level 2 (UE 5.4): BP_MagicPot and its screen WBP_MagicPot.

Already run for this project; add_magic_pot_to_level02.py puts the pot in the level.
Creates new assets only and stops if one of them already exists. No level is changed.
Run it only as a commandlet (-run=pythonscript) with the editor closed.

BP_MagicPot, when the player touches it: stops the countdown and the bombs, takes away the
player's input and shows the question. YES (mouse, Enter or Space) shows the treasure and END.
"""
import os
import sys
import unreal

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_falling_bombs as bombs
from build_level02_timer import (
    ACTOR, BEL, CORE, COMPONENT, EAL, GAME, HEALTH, LEVEL02, MATH, OBJECT, PINK, TIMER, TOOLS, UI, WBP_KIND,
    bp_class, create, event, get_on, import_object, links, save, set_on, static, t3d, valid)

POT, SCREEN, ART = "BP_MagicPot", "WBP_MagicPot", "/Game/Art/Props/MagicPot"
POT_SIZE, POT_SCALE = (506, 462), 0.28
TRIGGER_HALF = (50.0, 60.0, 60.0)
TREASURE_SIZE = 320

WBP = bp_class(UI, SCREEN, WBP_KIND)
BUTTON, WIDGET = "/Script/UMG.Button", "/Script/UMG.Widget"
CONTROLLER, CHARACTER, MOVEMENT = "/Script/Engine.PlayerController", "/Script/Engine.Character", "/Script/Engine.CharacterMovementComponent"
VISIBILITY = "enum:/Script/UMG.ESlateVisibility"
KEY = "/Script/CoreUObject.ScriptStruct'/Script/InputCore.Key'"
WIDGET_LIBRARY = "/Script/UMG.WidgetBlueprintLibrary"


# ---- screen ---------------------------------------------------------------------------------

def color(r, g, b, a=1.0):
    return "(R=%s,G=%s,B=%s,A=%s)" % (r, g, b, a)


def box(fill, line="(R=0,G=0,B=0,A=0)", width=0, radius=0):
    corners = ",".join("%s=%.1f" % (c, radius) for c in "XYZW")
    return ("(TintColor=(SpecifiedColor=%s),DrawAs=RoundedBox,OutlineSettings=(CornerRadii=(%s),Color=(SpecifiedColor=%s),"
            "Width=%.1f,RoundingType=FixedRadius))" % (fill, corners, line, width))


def button_style(normal, hovered, pressed):
    return "WidgetStyle=(Normal=%s,Hovered=%s,Pressed=%s,NormalPadding=(),PressedPadding=(Top=3.0))" % (normal, hovered, pressed)


def text(value, size, fill=color(1, 1, 1), outline=5):
    return ['Text=INVTEXT("%s")' % value, "Justification=Center", "ColorAndOpacity=(SpecifiedColor=%s)" % fill,
            "Font=(OutlineSettings=(OutlineSize=%d,OutlineColor=%s),Size=%.1f)" % (outline, color(.02, .02, .03), size)]


# name: (class, properties, [(child, slot properties)])
CENTER = ["HorizontalAlignment=HAlign_Center", "VerticalAlignment=VAlign_Center"]
FILL = ["HorizontalAlignment=HAlign_Fill", "VerticalAlignment=VAlign_Fill"]
DIM = box(color(0, 0, 0, .45))
GOLD = color(.35, .16, .02)
TREE = {
    "Root": ("Overlay", [], [("Backdrop", FILL), ("AskPanel", CENTER + ["Padding=(Bottom=250.0)"]), ("EndPanel", CENTER)]),
    # Covers the screen, so a click next to YES cannot take the keyboard focus away for good.
    "Backdrop": ("Button", ["IsFocusable=False", button_style(DIM, DIM, DIM)], []),
    "AskPanel": ("VerticalBox", ["Visibility=SelfHitTestInvisible"], [
        ("AskText", CENTER), ("YesButton", CENTER + ["Padding=(Top=24.0)"])]),
    "AskText": ("TextBlock", text("提煉寶物", 64) + ["Visibility=HitTestInvisible"], []),
    "YesButton": ("Button", [button_style(box(color(.95, .55, .1), GOLD, 4, 14), box(color(1, .75, .25), color(1, 1, 1), 4, 14),
                                          box(color(.7, .35, .05), GOLD, 4, 14))],
                  [("YesText", CENTER + ["Padding=(Left=48.0,Top=10.0,Right=48.0,Bottom=10.0)"])]),
    "YesText": ("TextBlock", text("YES", 44, outline=4), []),
    "EndPanel": ("VerticalBox", ["Visibility=Collapsed"], [("Treasure", CENTER), ("EndText", CENTER)]),
    "Treasure": ("Image", ["Brush=(ImageSize=(X=%d,Y=%d),ResourceObject=\"/Script/Engine.Texture2D'%s/T_Treasure.T_Treasure'\")"
                           % (TREASURE_SIZE, TREASURE_SIZE, ART)], []),
    "EndText": ("TextBlock", text("END", 110, color(1, .8, .25), 7), []),
}
SLOTS = {"Overlay": "OverlaySlot", "VerticalBox": "VerticalBoxSlot", "Button": "ButtonSlot"}


def screen_text():
    tree, umg = SCREEN + ":WidgetTree", "/Script/UMG."
    head, body, slot_of = [], [], {}
    for name, (cls, _, children) in TREE.items():
        head.append('Begin Object Class=%s%s Name="%s"' % (umg, cls, name))
        for i, (child, _) in enumerate(children):
            head += ['Begin Object Class=%s%s Name="Slot%d"' % (umg, SLOTS[cls], i + 1), "End Object"]
            slot_of[child] = "Slot=\"%s%s'%s.%s.Slot%d'\"" % (umg, SLOTS[cls], tree, name, i + 1)
        head.append("End Object")
    for name, (cls, props, children) in TREE.items():
        body.append('Begin Object Name="%s"' % name)
        for i, (child, slot) in enumerate(children):
            body += ['Begin Object Name="Slot%d"' % (i + 1), *slot, "Parent=\"%s%s'%s.%s'\"" % (umg, cls, tree, name),
                     "Content=\"%s%s'%s.%s'\"" % (umg, TREE[child][0], tree, child), "End Object"]
        body += ["Slots(%d)=\"%s%s'Slot%d'\"" % (i, umg, SLOTS[cls], i + 1) for i in range(len(children))]
        body += ["bIsVariable=True", *props] + ([slot_of[name]] if name in slot_of else []) + ["End Object"]
    return "\n".join([
        'Begin Object Class=/Script/UMGEditor.WidgetBlueprint Name="%s"' % SCREEN,
        'Begin Object Class=/Script/UMG.WidgetTree Name="WidgetTree"', *head, *body,
        "RootWidget=\"/Script/UMG.Overlay'Root'\"", "End Object", 'WidgetTree="WidgetTree"',
        'ParentClass="%s"' % (CORE % "/Script/UMG.UserWidget"), "BlueprintSystemVersion=2",
        "BlueprintGuid=" + t3d.guid("widget"), "End Object"])


# ---- graph ----------------------------------------------------------------------------------

def find_part(g, name, pos, cls):
    g.call(name, pos, ACTOR, "GetComponentByClass", [
        ("ComponentClass", "in", "class:" + COMPONENT, 'DefaultObject="%s",' % cls), ("ReturnValue", "out", COMPONENT)], pure=True)


def controller(g, n, pos):
    static(g, "PC" + n, pos, GAME, "GetPlayerController", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("PlayerIndex", "in", "int", 'DefaultValue="0",'), ("ReturnValue", "out", CONTROLLER)])


def widget_part(g, name, pos, part, cls):
    """A named widget of the screen, read through the variable Screen."""
    g.get("S" + name, (pos[0] - 180, pos[1]), "Screen", "raw:" + WBP)
    get_on(g, name, pos, part, cls, WBP)
    g.link("S%s.Screen" % name, name + ".self")


def on_click(g, name, pos, button, handler):
    g.node(name, "/Script/BlueprintGraph.K2Node_AddDelegate", pos, [
        'DelegateReference=(MemberParent="%s",MemberName="OnClicked")' % (CORE % BUTTON)], [
        ("execute", "in", "exec"), ("then", "out", "exec"), ("self", "in", BUTTON),
        ("Delegate", "in", "delegate", "PinType.PinSubCategoryMemberReference=(MemberParent=\"/Script/CoreUObject.Package'/Script/UMG'\","
         "MemberName=\"OnButtonClickedEvent__DelegateSignature\"),PinType.bIsReference=True,PinType.bIsConst=True,")])
    links(g, (button, name + ".self"), (handler + ".OutputDelegate", name + ".Delegate"))


def custom_event(g, name, pos):
    g.node(name, "/Script/BlueprintGraph.K2Node_CustomEvent", pos, ['CustomFunctionName="%s"' % name], [
        ("OutputDelegate", "out", "delegate"), ("then", "out", "exec")])


def chain(g, *names):
    for a, b in zip(names, names[1:]):
        g.link(a if "." in a else a + ".then", b + ".execute")


def graph():
    g = t3d.Graph()
    # --- the player touches the pot (once, and only alive) ---
    event(g, "Overlap", (0, 0), "ReceiveActorBeginOverlap", [("OtherActor", "out", ACTOR)], owner=ACTOR)
    g.node("IsPlayer", "/Script/BlueprintGraph.K2Node_DynamicCast", (240, 0), ['TargetType="%s"' % (CORE % CHARACTER)], [
        ("execute", "in", "exec"), ("then", "out", "exec"), ("CastFailed", "out", "exec"),
        ("Object", "in", OBJECT), ("AsCharacter", "out", CHARACTER)])
    g.get("WasUsed", (480, 160), "Used", "bool")
    g.branch("IfUsed", (520, 0))
    g.call("HealthPart", (480, 260), ACTOR, "GetComponentByClass", [
        ("ComponentClass", "in", "class:" + COMPONENT, 'DefaultObject="%s/BPC_PinkMonsterHealth.BPC_PinkMonsterHealth_C",' % PINK),
        ("ReturnValue", "out", "raw:" + HEALTH)], pure=True)
    get_on(g, "Health", (720, 260), "Health", "int", HEALTH)
    static(g, "Alive", (720, 360), MATH, "Greater_IntInt", [
        ("A", "in", "int"), ("B", "in", "int", 'DefaultValue="0",'), ("ReturnValue", "out", "bool")])
    g.branch("IfAlive", (760, 0))
    set_on(g, "Use", (1000, 0), "Used", "bool", default='DefaultValue="true",')
    # Countdown and bombs stop.
    static(g, "Mode", (1000, 260), GAME, "GetGameMode", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("ReturnValue", "out", "/Script/Engine.GameModeBase")])
    for name, x, part in (("Timer", 1240, TIMER), ("Spawner", 1500, bombs.SPAWNER)):
        find_part(g, name, (x, 260), "%s/%s.%s_C" % (LEVEL02, part, part))
        g.call("Stop" + name, (x, 0), COMPONENT, "SetComponentTickEnabled", [("bEnabled", "in", "bool", 'DefaultValue="false",')])
        links(g, ("Mode.ReturnValue", name + ".self"), (name + ".ReturnValue", "Stop%s.self" % name))
    # The player keeps standing (or lands straight below when touching the pot in a jump).
    controller(g, "1", (1760, 260))
    g.call("NoInput", (1760, 0), ACTOR, "DisableInput", [("PlayerController", "in", CONTROLLER)])
    g.call("NoJump", (2000, 0), CHARACTER, "StopJumping", [])
    g.get("Move", (2000, 200), "CharacterMovement", MOVEMENT, owner=CHARACTER)
    g.call("Halt", (2240, 0), "/Script/Engine.MovementComponent", "StopMovementImmediately", [])
    # The question.
    g.node("Create", "/Script/UMGEditor.K2Node_CreateWidget", (2500, 0), [], [
        ("execute", "in", "exec"), ("then", "out", "exec"),
        ("Class", "in", "class:/Script/UMG.UserWidget", 'DefaultObject="%s/%s.%s_C",' % (UI, SCREEN, SCREEN)),
        ("ReturnValue", "out", "raw:" + WBP), ("OwningPlayer", "in", CONTROLLER)])
    set_on(g, "Keep", (2760, 0), "Screen", "raw:" + WBP)
    g.call("Show", (3000, 0), "/Script/UMG.UserWidget", "AddToViewport", [("ZOrder", "in", "int", 'DefaultValue="30",')])
    widget_part(g, "Yes1", (3240, 260), "YesButton", BUTTON)
    widget_part(g, "Back1", (3500, 360), "Backdrop", BUTTON)
    custom_event(g, "YesClicked", (0, 1100))
    custom_event(g, "BackdropClicked", (0, 1500))
    on_click(g, "BindYes", (3260, 0), "Yes1.YesButton", "YesClicked")
    on_click(g, "BindBack", (3520, 0), "Back1.Backdrop", "BackdropClicked")
    pc_class = CORE % CONTROLLER
    controller(g, "2", (3780, 200))
    set_on(g, "Cursor", (3800, 0), "bShowMouseCursor", "bool", pc_class, 'DefaultValue="true",')
    set_on(g, "WaitOn", (4060, 0), "WaitingForKeys", "bool", default='DefaultValue="true",')
    chain(g, "Overlap", "IsPlayer", "IfUsed")
    chain(g, "IfUsed.else", "IfAlive", "Use", "StopTimer", "StopSpawner", "NoInput", "NoJump", "Halt", "Create", "Keep",
          "Show", "BindYes", "BindBack", "Cursor", "WaitOn")
    links(g, ("Overlap.OtherActor", "IsPlayer.Object"), ("WasUsed.Used", "IfUsed.Condition"), ("IsPlayer.AsCharacter", "HealthPart.self"),
          ("HealthPart.ReturnValue", "Health.self"), ("Health.Health", "Alive.A"), ("Alive.ReturnValue", "IfAlive.Condition"),
          ("IsPlayer.AsCharacter", "NoInput.self"), ("PC1.ReturnValue", "NoInput.PlayerController"), ("IsPlayer.AsCharacter", "NoJump.self"),
          ("IsPlayer.AsCharacter", "Move.self"), ("Move.CharacterMovement", "Halt.self"), ("Create.ReturnValue", "Keep.Screen"),
          ("Keep.Output_Get", "Show.self"), ("PC2.ReturnValue", "Cursor.self"))

    # --- every frame after that ---
    y = 600
    event(g, "Tick", (0, y), "ReceiveTick", [("DeltaSeconds", "out", "float")], owner=ACTOR)
    g.get("IsUsed", (0, y + 160), "Used", "bool")
    g.branch("IfEnding", (240, y))
    static(g, "FindBomb", (480, y), GAME, "GetActorOfClass", [       # clears the bombs still in the air
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"),
        ("ActorClass", "in", "class:" + ACTOR, 'DefaultObject="%s/%s.%s_C",' % (LEVEL02, bombs.BOMB, bombs.BOMB)),
        ("ReturnValue", "out", ACTOR)], pure=False)
    valid(g, "HasBomb", (740, y + 160))
    g.branch("IfBomb", (760, y))
    g.call("ClearBomb", (1000, y - 80), ACTOR, "K2_DestroyActor", [])
    # Space is jump and also presses a focused button, so the button gets the keyboard only
    # when the jump key is up: holding it must not answer the question.
    g.get("Waiting", (1000, y + 180), "WaitingForKeys", "bool")
    g.branch("IfWaiting", (1260, y))
    controller(g, "3", (1000, y + 280))
    for n, key, dy in (("1", "SpaceBar", 180), ("2", "Gamepad_FaceButton_Bottom", 300)):
        g.call("Down" + n, (1260, y + dy), CONTROLLER, "IsInputKeyDown", [
            ("Key", "in", KEY, 'DefaultValue="%s",' % key), ("ReturnValue", "out", "bool")], pure=True)
        g.link("PC3.ReturnValue", "Down%s.self" % n)
    static(g, "AnyDown", (1520, y + 220), MATH, "BooleanOR", [("A", "in", "bool"), ("B", "in", "bool"), ("ReturnValue", "out", "bool")])
    g.branch("IfDown", (1520, y))
    set_on(g, "WaitOff", (1780, y), "WaitingForKeys", "bool", default='DefaultValue="false",')
    widget_part(g, "Yes2", (1960, y + 240), "YesButton", BUTTON)
    static(g, "Focus", (2040, y), WIDGET_LIBRARY, "SetInputMode_UIOnlyEx", [
        ("PlayerController", "in", CONTROLLER), ("InWidgetToFocus", "in", WIDGET),
        ("InMouseLockMode", "in", "enum:/Script/Engine.EMouseLockMode", 'DefaultValue="DoNotLock",'),
        ("bFlushInput", "in", "bool", 'DefaultValue="true",')], pure=False)
    chain(g, "Tick", "IfEnding", "FindBomb", "IfBomb", "ClearBomb", "IfWaiting", "IfDown")
    chain(g, "IfBomb.else", "IfWaiting")
    chain(g, "IfDown.else", "WaitOff", "Focus")
    links(g, ("IsUsed.Used", "IfEnding.Condition"), ("FindBomb.ReturnValue", "HasBomb.Object"), ("HasBomb.ReturnValue", "IfBomb.Condition"),
          ("FindBomb.ReturnValue", "ClearBomb.self"), ("Waiting.WaitingForKeys", "IfWaiting.Condition"), ("Down1.ReturnValue", "AnyDown.A"),
          ("Down2.ReturnValue", "AnyDown.B"), ("AnyDown.ReturnValue", "IfDown.Condition"), ("PC3.ReturnValue", "Focus.PlayerController"),
          ("Yes2.YesButton", "Focus.InWidgetToFocus"))

    # --- YES ---
    panel = "/Script/UMG.VerticalBox"
    widget_part(g, "Yes3", (260, 1280), "YesButton", BUTTON)
    g.call("YesOff", (260, 1100), WIDGET, "SetIsEnabled", [("bInIsEnabled", "in", "bool", 'DefaultValue="false",')])
    widget_part(g, "Ask", (700, 1280), "AskPanel", panel)
    g.call("HideAsk", (540, 1100), WIDGET, "SetVisibility", [("InVisibility", "in", VISIBILITY, 'DefaultValue="Collapsed",')])
    widget_part(g, "Final", (1100, 1280), "EndPanel", panel)
    g.call("ShowEnd", (820, 1100), WIDGET, "SetVisibility", [("InVisibility", "in", VISIBILITY, 'DefaultValue="HitTestInvisible",')])
    # Nothing to click any more: the keyboard goes back to the game. The player's own input stays off.
    controller(g, "4", (1100, 1180))
    static(g, "GameInput", (1300, 1100), WIDGET_LIBRARY, "SetInputMode_GameOnly", [
        ("PlayerController", "in", CONTROLLER), ("bFlushInput", "in", "bool", 'DefaultValue="true",')], pure=False)
    chain(g, "YesClicked", "YesOff", "HideAsk", "ShowEnd", "GameInput")
    g.link("PC4.ReturnValue", "GameInput.PlayerController")
    links(g, ("Yes3.YesButton", "YesOff.self"), ("Ask.AskPanel", "HideAsk.self"), ("Final.EndPanel", "ShowEnd.self"))

    # --- a click next to the button: give the keyboard back to YES while the question is open ---
    widget_part(g, "Yes4", (260, 1680), "YesButton", BUTTON)
    g.call("IsOpen", (440, 1680), WIDGET, "GetIsEnabled", [("ReturnValue", "out", "bool")], pure=True)
    g.branch("IfOpen", (440, 1500))
    g.call("Refocus", (700, 1500), WIDGET, "SetKeyboardFocus", [])
    chain(g, "BackdropClicked", "IfOpen")
    chain(g, "IfOpen.then", "Refocus")
    links(g, ("Yes4.YesButton", "IsOpen.self"), ("IsOpen.ReturnValue", "IfOpen.Condition"), ("Yes4.YesButton", "Refocus.self"))

    # --- level start: the keyboard belongs to the game, also when the level is opened again ---
    event(g, "Begin", (0, 2400), "ReceiveBeginPlay", owner=ACTOR)
    controller(g, "5", (0, 2580))
    static(g, "StartInput", (260, 2400), WIDGET_LIBRARY, "SetInputMode_GameOnly", [
        ("PlayerController", "in", CONTROLLER), ("bFlushInput", "in", "bool", 'DefaultValue="false",')], pure=False)
    chain(g, "Begin", "StartInput")
    g.link("PC5.ReturnValue", "StartInput.PlayerController")
    return g


# ---- assets ---------------------------------------------------------------------------------

def main():
    paths = [LEVEL02 + "/" + POT, UI + "/" + SCREEN] + [ART + "/" + n for n in ("T_MagicPot", "SPR_MagicPot", "T_Treasure")]
    for path in paths:
        if EAL.does_asset_exist(path):
            raise RuntimeError(path + " already exists; nothing was changed.")
    bombs.ART = ART
    tex = bombs.texture("Magic_Pot.png", "T_MagicPot")
    tex.set_editor_property("filter", unreal.TextureFilter.TF_BILINEAR)      # shown smaller than it is
    save(tex)
    picture = bombs.sprite(tex, "SPR_MagicPot", POT_SIZE, (0, 0), POT_SIZE)
    bombs.texture("Treasure.png", "T_Treasure")

    t3d.BP = SCREEN
    screen = TOOLS.duplicate_asset(SCREEN, UI, import_object(SCREEN, "/Script/UMGEditor.WidgetBlueprint", screen_text()))
    BEL.compile_blueprint(screen)
    save(screen)

    pot = create(POT, LEVEL02, ACTOR, {
        "Screen": ('"object",PinSubCategoryObject="%s"' % WBP, 2053), "Used": ('"bool"', 2053), "WaitingForKeys": ('"bool"', 2053)},
        graph, {}, "Pot")
    bombs.add_component(pot, unreal.SceneComponent, "Root")          # actor location = the ground under the pot
    trigger = bombs.add_component(pot, unreal.BoxComponent, "Trigger")
    trigger.set_editor_property("relative_location", unreal.Vector(0, 0, TRIGGER_HALF[2]))
    trigger.set_editor_property("box_extent", unreal.Vector(*TRIGGER_HALF))
    trigger.set_collision_profile_name("OverlapOnlyPawn")
    trigger.set_editor_property("generate_overlap_events", True)
    image = bombs.add_component(pot, unreal.PaperSpriteComponent, "Picture")
    image.set_editor_property("relative_location", unreal.Vector(0, -30, POT_SIZE[1] * POT_SCALE / 2 - 2))
    image.set_editor_property("relative_scale3d", unreal.Vector(POT_SCALE, 1, POT_SCALE))
    image.set_editor_property("source_sprite", picture)
    image.set_editor_property("cast_shadow", False)
    image.set_editor_property("translucency_sort_priority", 6)
    image.set_collision_profile_name("NoCollision")
    BEL.compile_blueprint(pot)
    save(pot)
    unreal.log("POT done")


if __name__ == "__main__":
    main()
