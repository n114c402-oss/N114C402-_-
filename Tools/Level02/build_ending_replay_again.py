"""Create BPC_EndingReplayAgain (UE 5.4): BPC_EndingReplay, plus the question again after NO.

Already run for this project; switch_to_replay_again.py puts it on BP_Level02_GameMode.
Creates one new asset and stops if it already exists. No level is changed.
Run it only as a commandlet (-run=pythonscript) with the editor closed.

After NO, once the player has left the Magic Pot, touching it again opens the same question.
"""
import os
import sys
import unreal

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_ending_replay as first
from build_ending_replay import (
    ACTOR, BUTTON, CHARACTER, CONTROLLER, CORE, COMPONENT, EAL, FIRST_LEVEL, LEVEL02, MATH, POT, WBP, WORLD,
    chain, controller, create, input_mode, links, part, player, set_on, static)
from build_magic_pot import KEY, MOVEMENT

FLOW = "BPC_EndingReplayAgain"


def flag(g, name, pos, var, value):
    set_on(g, name, pos, var, "bool", default='DefaultValue="%s",' % value)


def graph():
    g = first.graph()
    # --- NO: from now on the pot may ask again ---
    flag(g, "Decline", (1600, 2300), "Declined", "true")
    flag(g, "StillHere", (1840, 2300), "Away", "false")
    chain(g, "Walk", "Decline", "StillHere")

    # --- after NO: away from the pot, then touching it ---
    y = -900
    g.get("IsDeclined", (500, y + 180), "Declined", "bool")
    g.branch("IfDeclined", (760, y))
    g.get("PotHere", (760, y + 180), "Pot", "raw:" + POT)
    g.call("Touching", (960, y + 180), ACTOR, "IsOverlappingActor", [("Other", "in", ACTOR), ("ReturnValue", "out", "bool")], pure=True)
    g.branch("IfTouching", (1060, y))
    flag(g, "Left", (1320, y + 160), "Away", "true")
    g.get("WasAway", (1060, y + 320), "Away", "bool")
    g.branch("IfAway", (1320, y))
    flag(g, "NotDeclined", (1580, y), "Declined", "false")
    flag(g, "AskAgain", (1820, y), "Asking", "true")
    flag(g, "WaitOn", (2060, y), "WaitingForKeys", "true")
    body = player(g, "Again", (1900, y + 240))
    controller(g, "Again", (1900, y + 360))
    g.call("NoInput", (2300, y), ACTOR, "DisableInput", [("PlayerController", "in", CONTROLLER)])
    g.call("NoJump", (2540, y), CHARACTER, "StopJumping", [])
    g.get("Move", (2540, y + 200), "CharacterMovement", MOVEMENT, owner=CHARACTER)
    g.call("Halt", (2780, y), "/Script/Engine.MovementComponent", "StopMovementImmediately", [])
    g.get("SamePrompt", (2900, y + 200), "Prompt", "raw:" + WBP)
    g.call("ShowAgain", (3020, y), "/Script/UMG.UserWidget", "AddToViewport", [("ZOrder", "in", "int", 'DefaultValue="40",')])
    set_on(g, "CursorOn", (3260, y), "bShowMouseCursor", "bool", CORE % CONTROLLER, 'DefaultValue="true",')
    chain(g, "IfStarted.then", "IfDeclined", "IfTouching", "IfAway", "NotDeclined", "AskAgain", "WaitOn", "NoInput", "NoJump", "Halt",
          "ShowAgain", "CursorOn")
    chain(g, "IfTouching.else", "Left")
    links(g, ("IsDeclined.Declined", "IfDeclined.Condition"), ("PotHere.Pot", "Touching.self"), (body, "Touching.Other"),
          ("Touching.ReturnValue", "IfTouching.Condition"), ("WasAway.Away", "IfAway.Condition"), (body, "NoInput.self"),
          ("PCAgain.ReturnValue", "NoInput.PlayerController"), (body, "NoJump.self"), (body, "Move.self"),
          ("Move.CharacterMovement", "Halt.self"), ("SamePrompt.Prompt", "ShowAgain.self"), ("PCAgain.ReturnValue", "CursorOn.self"))

    # --- as at the pot: YES gets the keyboard only when the jump key is up, so holding it answers nothing ---
    y = 520
    g.get("Waiting", (2400, y + 180), "WaitingForKeys", "bool")
    g.branch("IfWaiting", (2460, y))
    controller(g, "Down", (2460, y + 280))
    for n, key, dy in (("1", "SpaceBar", 180), ("2", "Gamepad_FaceButton_Bottom", 300)):
        g.call("Down" + n, (2700, y + dy), CONTROLLER, "IsInputKeyDown", [
            ("Key", "in", KEY, 'DefaultValue="%s",' % key), ("ReturnValue", "out", "bool")], pure=True)
        g.link("PCDown.ReturnValue", "Down%s.self" % n)
    static(g, "AnyDown", (2940, y + 220), MATH, "BooleanOR", [("A", "in", "bool"), ("B", "in", "bool"), ("ReturnValue", "out", "bool")])
    g.branch("IfDown", (2940, y))
    flag(g, "WaitOff", (3200, y), "WaitingForKeys", "false")
    input_mode(g, "KeyboardAgain", (3460, y), "SetInputMode_UIOnlyEx", "KeysAgain", part(g, "YesSecond", (3640, y + 320), "YesButton", BUTTON))
    chain(g, "LightNo", "IfWaiting", "IfDown")
    chain(g, "IfDown.else", "WaitOff", "KeyboardAgain")
    links(g, ("Waiting.WaitingForKeys", "IfWaiting.Condition"), ("Down1.ReturnValue", "AnyDown.A"), ("Down2.ReturnValue", "AnyDown.B"),
          ("AnyDown.ReturnValue", "IfDown.Condition"))
    return g


def main():
    if EAL.does_asset_exist(LEVEL02 + "/" + FLOW):
        raise RuntimeError(FLOW + " already exists; nothing was changed.")
    obj, flag_type = '"object",PinSubCategoryObject="%s"', ('"bool"', 2053)
    create(FLOW, LEVEL02, COMPONENT, {
        "FirstLevel": ('"softobject",PinSubCategoryObject="%s"' % (CORE % WORLD), 5), "Pot": (obj % POT, 2053), "Prompt": (obj % WBP, 2053),
        "Started": flag_type, "Asking": flag_type, "Declined": flag_type, "Away": flag_type, "WaitingForKeys": flag_type},
        graph, {"FirstLevel": EAL.load_asset(FIRST_LEVEL)}, "Ending")
    unreal.log("ENDING again done")


if __name__ == "__main__":
    main()
