"""Create the replay question that follows the END picture of Level 2 (UE 5.4).

Already run for this project; add_ending_replay_to_level02.py switches it on.
Creates new assets only and stops if one of them already exists. No level is changed.
Run it only as a commandlet (-run=pythonscript) with the editor closed.

WBP_ReplayPrompt    a click catcher over the whole screen, and the question with YES and NO
BPC_EndingReplay    on BP_Level02_GameMode: waits until BP_MagicPot shows END, then
    click anywhere -> END closes and the question opens
    YES            -> clears the items and the health in the Game Instance, opens FirstLevel
    NO             -> closes the question and gives the player the controls back
Everything else of a run (checkpoint, countdown, used pot) lives in the maps and starts new with them.
"""
import os
import sys
import unreal

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_magic_pot as pot
from build_magic_pot import (
    BUTTON, CENTER, CHARACTER, CONTROLLER, FILL, VISIBILITY, WIDGET, WIDGET_LIBRARY,
    box, button_style, chain, color, controller, custom_event, on_click, text)
from build_level02_timer import (
    ACTOR, BEL, CORE, COMPONENT, EAL, GAME, GI, HEALTH, LEVEL02, MATH, OBJECT, PINK, SYSTEM, TOOLS, UI, WBP_KIND,
    bp_class, create, event, get_on, import_object, links, save, set_on, static, t3d, valid)

FLOW, PROMPT = "BPC_EndingReplay", "WBP_ReplayPrompt"
FIRST_LEVEL = "/Game/Levels/L_Level01"
FULL_HEALTH = 3
END_SECONDS = 0.4           # END stays at least this long, so a double click on YES cannot skip it

WBP = bp_class(UI, PROMPT, WBP_KIND)
POT, END_WBP = bp_class(LEVEL02, pot.POT), bp_class(UI, pot.SCREEN, WBP_KIND)
ITEMS = bp_class("/Game/Art/Props/Collectibles", "BP_CollectibleGameInstance")
WORLD = "/Script/Engine.World"
LATENT = "/Script/CoreUObject.ScriptStruct'/Script/Engine.LatentActionInfo'"

_ptype = t3d.ptype


def ptype(kind):
    if kind == "names":                   # array of names; the container is in the pin's extra text
        return "name", "", "None"
    if kind.startswith("soft:"):
        return "softobject", "", '"%s"' % (CORE % kind[5:])
    return _ptype(kind)


t3d.ptype = ptype

# ---- screen ---------------------------------------------------------------------------------

CLEAR = box(color(0, 0, 0, 0))
LIGHT = color(1, 1, 1)


def answer(fill, over, down, line):
    return button_style(box(fill, line, 4, 14), box(over, LIGHT, 4, 14), box(down, line, 4, 14))


LABEL = CENTER + ["Padding=(Left=48.0,Top=10.0,Right=48.0,Bottom=10.0)"]
TREE = {
    "Root": ("Overlay", [], [("Shade", FILL), ("Backdrop", FILL), ("AskPanel", CENTER)]),
    "Shade": ("Image", ["Visibility=Collapsed", "ColorAndOpacity=" + color(0, 0, 0, .45)], []),
    # Under YES and NO, so a click on an answer never reaches it.
    "Backdrop": ("Button", ["IsFocusable=False", button_style(CLEAR, CLEAR, CLEAR)], []),
    "AskPanel": ("VerticalBox", ["Visibility=Collapsed"], [
        ("AskText", CENTER), ("Answers", CENTER + ["Padding=(Top=32.0)"])]),
    "AskText": ("TextBlock", text("是否要重玩", 64) + ["Visibility=HitTestInvisible"], []),
    "Answers": ("HorizontalBox", ["Visibility=SelfHitTestInvisible"], [
        ("YesButton", CENTER + ["Padding=(Right=28.0)"]), ("NoButton", CENTER + ["Padding=(Left=28.0)"])]),
    "YesButton": ("Button", [answer(color(.95, .55, .1), color(1, .75, .25), color(.7, .35, .05), pot.GOLD)], [("YesText", LABEL)]),
    "YesText": ("TextBlock", text("YES", 44, outline=4), []),
    "NoButton": ("Button", [answer(color(.2, .3, .5), color(.35, .5, .75), color(.12, .2, .35), color(.03, .06, .14))], [("NoText", LABEL)]),
    "NoText": ("TextBlock", text("NO", 44, outline=4), []),
}


# ---- graph ----------------------------------------------------------------------------------

def part(g, name, pos, widget, cls):
    """A named widget of the question, read through the variable Prompt."""
    g.get("P" + name, (pos[0] - 180, pos[1]), "Prompt", "raw:" + WBP)
    get_on(g, name, pos, widget, cls, WBP)
    g.link("P%s.Prompt" % name, name + ".self")
    return "%s.%s" % (name, widget)


def end_screen(g, n, pos):
    """WBP_MagicPot, read through the variable Pot."""
    g.get("Pot" + n, pos, "Pot", "raw:" + POT)
    get_on(g, "End" + n, (pos[0] + 160, pos[1]), "Screen", "raw:" + END_WBP, POT)
    g.link("Pot%s.Pot" % n, "End%s.self" % n)
    return "End%s.Screen" % n


def input_mode(g, name, pos, func, n, focus=None):
    pins = [("PlayerController", "in", CONTROLLER)]
    if func == "SetInputMode_UIOnlyEx":
        pins += [("InWidgetToFocus", "in", WIDGET), ("InMouseLockMode", "in", "enum:/Script/Engine.EMouseLockMode", 'DefaultValue="DoNotLock",')]
    static(g, name, pos, WIDGET_LIBRARY, func, pins + [("bFlushInput", "in", "bool", 'DefaultValue="true",')], pure=False)
    controller(g, n, (pos[0] - 60, pos[1] + 200))
    g.link("PC%s.ReturnValue" % n, name + ".PlayerController")
    if focus:
        g.link(focus, name + ".InWidgetToFocus")


def show(g, name, pos, target, value):
    g.call(name, pos, WIDGET, "SetVisibility", [("InVisibility", "in", VISIBILITY, 'DefaultValue="%s",' % value)])
    g.link(target, name + ".self")


def close_prompt(g, n, pos):
    """The question goes away and the game gets mouse and keyboard back."""
    set_on(g, "Answered" + n, pos, "Asking", "bool", default='DefaultValue="false",')
    g.get("Open" + n, (pos[0] + 240, pos[1] + 180), "Prompt", "raw:" + WBP)
    g.call("Close" + n, (pos[0] + 260, pos[1]), WIDGET, "RemoveFromParent", [])
    g.link("Open%s.Prompt" % n, "Close%s.self" % n)
    input_mode(g, "Play" + n, (pos[0] + 520, pos[1]), "SetInputMode_GameOnly", "Play" + n)
    chain(g, "Answered" + n, "Close" + n, "Play" + n)
    return "Play" + n


def player(g, n, pos):
    static(g, "Player" + n, pos, GAME, "GetPlayerCharacter", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("PlayerIndex", "in", "int", 'DefaultValue="0",'), ("ReturnValue", "out", CHARACTER)])
    return "Player%s.ReturnValue" % n


def graph():
    g = t3d.Graph()
    # --- wait for END, once ---
    event(g, "Tick", (0, 0), "ReceiveTick", [("DeltaSeconds", "out", "float")])
    g.get("IsAsking", (0, 180), "Asking", "bool")
    g.branch("IfAsking", (240, 0))
    g.get("IsStarted", (240, 180), "Started", "bool")
    g.branch("IfStarted", (500, 0))
    static(g, "FindPot", (760, 0), GAME, "GetActorOfClass", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"),
        ("ActorClass", "in", "class:" + ACTOR, 'DefaultObject="%s/%s.%s_C",' % (LEVEL02, pot.POT, pot.POT)),
        ("ReturnValue", "out", "raw:" + POT)], pure=False)
    set_on(g, "KeepPot", (1040, 0), "Pot", "raw:" + POT)
    valid(g, "HasPot", (1040, 180))
    g.branch("IfPot", (1300, 0))
    screen = end_screen(g, "1", (1300, 200))
    valid(g, "HasScreen", (1640, 180))
    g.branch("IfScreen", (1560, 0))
    get_on(g, "Panel", (1640, 300), "EndPanel", "/Script/UMG.VerticalBox", END_WBP)
    g.call("EndShown", (1820, 300), WIDGET, "IsVisible", [("ReturnValue", "out", "bool")], pure=True)
    g.branch("IfEnd", (1820, 0))
    set_on(g, "Start", (2080, 0), "Started", "bool", default='DefaultValue="true",')
    input_mode(g, "FreeMouse", (2320, 0), "SetInputMode_UIOnlyEx", "Free")
    static(g, "Wait", (2640, 0), SYSTEM, "Delay", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("Duration", "in", "float", 'DefaultValue="%s",' % END_SECONDS),
        ("LatentInfo", "in", LATENT, 'bHidden=True,DefaultValue="LatentInfo",')], pure=False)
    g.node("Create", "/Script/UMGEditor.K2Node_CreateWidget", (2900, 0), [], [
        ("execute", "in", "exec"), ("then", "out", "exec"),
        ("Class", "in", "class:/Script/UMG.UserWidget", 'DefaultObject="%s/%s.%s_C",' % (UI, PROMPT, PROMPT)),
        ("ReturnValue", "out", "raw:" + WBP), ("OwningPlayer", "in", CONTROLLER)])
    set_on(g, "Keep", (3160, 0), "Prompt", "raw:" + WBP)
    g.call("Show", (3400, 0), "/Script/UMG.UserWidget", "AddToViewport", [("ZOrder", "in", "int", 'DefaultValue="40",')])
    for i, (name, widget) in enumerate((("BackdropClicked", "Backdrop"), ("YesClicked", "YesButton"), ("NoClicked", "NoButton"))):
        custom_event(g, name, (0, 1100 + 600 * i))
        on_click(g, "Bind" + widget, (3660 + 280 * i, 0), part(g, "Button%d" % i, (3660 + 280 * i, 260), widget, BUTTON), name)
    chain(g, "Tick", "IfAsking")
    chain(g, "IfAsking.else", "IfStarted")
    chain(g, "IfStarted.else", "FindPot", "KeepPot", "IfPot", "IfScreen", "IfEnd", "Start", "FreeMouse", "Wait", "Create", "Keep", "Show",
          "BindBackdrop", "BindYesButton", "BindNoButton")
    links(g, ("IsAsking.Asking", "IfAsking.Condition"), ("IsStarted.Started", "IfStarted.Condition"), ("FindPot.ReturnValue", "KeepPot.Pot"),
          ("FindPot.ReturnValue", "HasPot.Object"), ("HasPot.ReturnValue", "IfPot.Condition"), (screen, "HasScreen.Object"),
          ("HasScreen.ReturnValue", "IfScreen.Condition"), (screen, "Panel.self"), ("Panel.EndPanel", "EndShown.self"),
          ("EndShown.ReturnValue", "IfEnd.Condition"), ("Create.ReturnValue", "Keep.Prompt"), ("Keep.Output_Get", "Show.self"))

    # --- while the question is open: the answer the keyboard (or mouse) is on is bright, the other one dim ---
    y, before = 520, "IfAsking.then"
    for i, widget in enumerate(("YesButton", "NoButton")):
        n, x = widget[:-6], 500 + i * 1000
        target = part(g, "Lit" + n, (x, y + 180), widget, BUTTON)
        g.call("Focus" + n, (x + 200, y + 160), WIDGET, "HasKeyboardFocus", [("ReturnValue", "out", "bool")], pure=True)
        g.call("Hover" + n, (x + 200, y + 260), WIDGET, "IsHovered", [("ReturnValue", "out", "bool")], pure=True)
        static(g, "On" + n, (x + 420, y + 200), MATH, "BooleanOR", [("A", "in", "bool"), ("B", "in", "bool"), ("ReturnValue", "out", "bool")])
        static(g, "Alpha" + n, (x + 600, y + 200), MATH, "SelectFloat", [
            ("A", "in", "real", 'DefaultValue="1.0",'), ("B", "in", "real", 'DefaultValue="0.5",'),
            ("bPickA", "in", "bool"), ("ReturnValue", "out", "real")])
        g.call("Light" + n, (x + 700, y), WIDGET, "SetRenderOpacity", [("InOpacity", "in", "float")])
        links(g, (target, "Focus%s.self" % n), (target, "Hover%s.self" % n), ("Focus%s.ReturnValue" % n, "On%s.A" % n),
              ("Hover%s.ReturnValue" % n, "On%s.B" % n), ("On%s.ReturnValue" % n, "Alpha%s.bPickA" % n),
              ("Alpha%s.ReturnValue" % n, "Light%s.InOpacity" % n), (target, "Light%s.self" % n), (before, "Light%s.execute" % n))
        before = "Light%s.then" % n

    # --- a click on an empty place: END -> question; later it only gives the keyboard back to YES ---
    y = 1100
    g.get("Asked", (0, y + 180), "Asking", "bool")
    g.branch("IfAsked", (260, y))
    g.call("Refocus", (520, y - 160), WIDGET, "SetKeyboardFocus", [])
    g.link(part(g, "YesAgain", (520, y - 60), "YesButton", BUTTON), "Refocus.self")
    set_on(g, "Ask", (520, y), "Asking", "bool", default='DefaultValue="true",')
    g.call("CloseEnd", (780, y), WIDGET, "RemoveFromParent", [])
    g.link(end_screen(g, "2", (620, y + 180)), "CloseEnd.self")
    show(g, "ShadeOn", (1040, y), part(g, "Dark", (1060, y + 180), "Shade", "/Script/UMG.Image"), "HitTestInvisible")
    show(g, "AskOn", (1300, y), part(g, "Question", (1320, y + 300), "AskPanel", "/Script/UMG.VerticalBox"), "SelfHitTestInvisible")
    input_mode(g, "Keyboard", (1580, y), "SetInputMode_UIOnlyEx", "Keys", part(g, "YesFirst", (1620, y + 320), "YesButton", BUTTON))
    chain(g, "BackdropClicked", "IfAsked")
    chain(g, "IfAsked.then", "Refocus")
    chain(g, "IfAsked.else", "Ask", "CloseEnd", "ShadeOn", "AskOn", "Keyboard")
    g.link("Asked.Asking", "IfAsked.Condition")

    # --- YES: a new run from the start of Level 1 ---
    y = 1700
    last = close_prompt(g, "Yes", (260, y))
    static(g, "Instance", (960, y + 160), GAME, "GetGameInstance", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("ReturnValue", "out", "/Script/Engine.GameInstance")])
    g.node("Run", "/Script/BlueprintGraph.K2Node_DynamicCast", (1060, y), ['TargetType="%s"' % ITEMS], [
        ("execute", "in", "exec"), ("then", "out", "exec"), ("CastFailed", "out", "exec"),
        ("Object", "in", OBJECT), ("AsBP Collectible Game Instance", "out", "raw:" + ITEMS)])
    array = "PinType.ContainerType=Array,"
    g.node("Items", "/Script/BlueprintGraph.K2Node_VariableGet", (1320, y + 180), [
        'VariableReference=(MemberParent="%s",MemberName="CollectedItems")' % ITEMS, "SelfContextInfo=NotSelfContext"],
        [("CollectedItems", "out", "names", array), ("self", "in", "raw:" + ITEMS)])
    arrays = "/Script/Engine.KismetArrayLibrary"
    g.node("ForgetItems", "/Script/BlueprintGraph.K2Node_CallArrayFunction", (1380, y), [
        'FunctionReference=(MemberParent="%s",MemberName="Array_Clear")' % (CORE % arrays)], [
        ("execute", "in", "exec"), ("then", "out", "exec"),
        ("self", "in", arrays, 'bHidden=True,DefaultObject="/Script/Engine.Default__KismetArrayLibrary",'),
        ("TargetArray", "in", "names", array + "PinType.bIsReference=True,PinType.bIsConst=True,")])
    set_on(g, "FullSaved", (1640, y), "SavedHealth", "int", GI, 'DefaultValue="%d",' % FULL_HEALTH)
    # The character too: BPC_HealthCarry copies its health to SavedHealth until the map closes.
    g.call("Body", (1640, y + 260), ACTOR, "GetComponentByClass", [
        ("ComponentClass", "in", "class:" + COMPONENT, 'DefaultObject="%s/BPC_PinkMonsterHealth.BPC_PinkMonsterHealth_C",' % PINK),
        ("ReturnValue", "out", "raw:" + HEALTH)], pure=True)
    valid(g, "HasBody", (1880, y + 200))
    g.branch("IfBody", (1900, y))
    set_on(g, "FullNow", (2160, y), "Health", "int", HEALTH, 'DefaultValue="%d",' % FULL_HEALTH)
    g.get("First", (2300, y + 200), "FirstLevel", "soft:" + WORLD)
    static(g, "Restart", (2460, y), GAME, "OpenLevelBySoftObjectPtr", [
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("Level", "in", "soft:" + WORLD),
        ("bAbsolute", "in", "bool", 'DefaultValue="true",'), ("Options", "in", "string")], pure=False)
    chain(g, "YesClicked", "AnsweredYes")
    chain(g, last, "Run", "ForgetItems", "FullSaved", "IfBody", "FullNow", "Restart")
    chain(g, "IfBody.else", "Restart")
    links(g, ("Run.CastFailed", "IfBody.execute"), ("Instance.ReturnValue", "Run.Object"),
          ("Run.AsBP Collectible Game Instance", "Items.self"), ("Items.CollectedItems", "ForgetItems.TargetArray"),
          ("Run.AsBP Collectible Game Instance", "FullSaved.self"), (player(g, "Yes", (1400, y + 300)), "Body.self"),
          ("Body.ReturnValue", "HasBody.Object"), ("HasBody.ReturnValue", "IfBody.Condition"), ("Body.ReturnValue", "FullNow.self"),
          ("First.FirstLevel", "Restart.Level"))

    # --- NO: stay at the end of the level and move freely ---
    y = 2300
    last = close_prompt(g, "No", (260, y))
    controller(g, "Walk", (960, y + 200))
    set_on(g, "NoCursor", (1060, y), "bShowMouseCursor", "bool", CORE % CONTROLLER, 'DefaultValue="false",')
    g.call("Walk", (1320, y), ACTOR, "EnableInput", [("PlayerController", "in", CONTROLLER)])
    chain(g, "NoClicked", "AnsweredNo")
    chain(g, last, "NoCursor", "Walk")
    links(g, ("PCWalk.ReturnValue", "NoCursor.self"), ("PCWalk.ReturnValue", "Walk.PlayerController"), (player(g, "No", (1140, y + 280)), "Walk.self"))
    return g


# ---- assets ---------------------------------------------------------------------------------

def main():
    for path in (LEVEL02 + "/" + FLOW, UI + "/" + PROMPT):
        if EAL.does_asset_exist(path):
            raise RuntimeError(path + " already exists; nothing was changed.")
    if not EAL.does_asset_exist(FIRST_LEVEL):
        raise RuntimeError("Missing " + FIRST_LEVEL)
    pot.SCREEN, pot.TREE = PROMPT, TREE
    pot.SLOTS["HorizontalBox"] = "HorizontalBoxSlot"
    t3d.BP = PROMPT
    prompt = TOOLS.duplicate_asset(PROMPT, UI, import_object(PROMPT, "/Script/UMGEditor.WidgetBlueprint", pot.screen_text()))
    BEL.compile_blueprint(prompt)
    save(prompt)
    obj = '"object",PinSubCategoryObject="%s"'
    create(FLOW, LEVEL02, COMPONENT, {
        "FirstLevel": ('"softobject",PinSubCategoryObject="%s"' % (CORE % WORLD), 5), "Pot": (obj % POT, 2053),
        "Prompt": (obj % WBP, 2053), "Started": ('"bool"', 2053), "Asking": ('"bool"', 2053)},
        graph, {"FirstLevel": EAL.load_asset(FIRST_LEVEL)}, "Ending")
    unreal.log("ENDING done")


if __name__ == "__main__":
    main()
