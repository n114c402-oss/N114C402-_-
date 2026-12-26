"""Create BPC_PinkMonsterHurt, the hurt animation of Pink_Monster (UE 5.4).

Already run for this project; add_hurt_to_pink_monster.py puts it on the character.
Creates one new asset and stops if it already exists.
Run it only as a commandlet (-run=pythonscript) with the editor closed.

Spikes and bombs both take hearts through BPC_PinkMonsterHealth. This component looks at the
health right after it: a new invulnerable time while still alive = real damage, which calls the
event PlayHurt. While HurtFlipbook plays, BPC_PinkMonsterAnim is paused; afterwards
it picks Idle / Walk / Run / Jump again. At 0 hearts the death animation is left alone.
"""
import os
import sys
import unreal

sys.dont_write_bytecode = True
PROJECT = os.path.abspath(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
sys.path.insert(0, os.path.join(PROJECT, "Tools", "Level02"))
from build_level02_timer import (
    ACTOR, COMPONENT, EAL, HEALTH, MATH, PINK, create, event, get_on, links, owner_node, set_on, static, t3d, valid)

NAME = "BPC_PinkMonsterHurt"
HURT_BOOK = "/Game/Art/Characters/PinkMonster/Flipbooks/FB_PinkMonster_Hurt"
SCENE, BOOKCOMP, BOOK = "/Script/Engine.SceneComponent", t3d.BOOKCOMP, t3d.BOOK
ANIM = "BPC_PinkMonsterAnim"


def part(g, name, pos, cls, kind):
    g.call(name, pos, ACTOR, "GetComponentByClass", [
        ("ComponentClass", "in", "class:" + COMPONENT, 'DefaultObject="%s",' % cls), ("ReturnValue", "out", kind)], pure=True)
    g.link("Owner.ReturnValue", name + ".self")


def tick_enabled(g, name, pos, value):
    g.call(name, pos, COMPONENT, "SetComponentTickEnabled", [("bEnabled", "in", "bool", 'DefaultValue="%s",' % value)])
    g.link("Anim.ReturnValue", name + ".self")


def sprite_call(g, name, pos, func, pins=(), owner=BOOKCOMP):
    g.call(name, pos, owner, func, list(pins))
    g.link("Sprite.ReturnValue", name + ".self")


def looping(value):
    return [("bNewLooping", "in", "bool", 'DefaultValue="%s",' % value)]


def compare_int(g, name, pos, func, b=""):
    static(g, name, pos, MATH, func, [("A", "in", "int"), ("B", "in", "int", b), ("ReturnValue", "out", "bool")])


def compare_real(g, name, pos, func, b=""):
    static(g, name, pos, MATH, func, [("A", "in", "real"), ("B", "in", "real", b), ("ReturnValue", "out", "bool")])


def build():
    g = t3d.Graph()
    health = "raw:" + HEALTH
    owner_node(g, (0, 200))
    part(g, "FindHealth", (220, 200), "%s/BPC_PinkMonsterHealth.BPC_PinkMonsterHealth_C" % PINK, health)
    part(g, "Anim", (220, 340), "%s/%s.%s_C" % (PINK, ANIM, ANIM), COMPONENT)
    part(g, "Sprite", (220, 480), BOOKCOMP, BOOKCOMP)
    g.call("Now", (220, 620), ACTOR, "GetGameTimeSinceCreation", [("ReturnValue", "out", "float")], pure=True)
    g.link("Owner.ReturnValue", "Now.self")

    # Start: run after the health and the animation component in every frame.
    event(g, "Begin", (0, 0), "ReceiveBeginPlay")
    set_on(g, "SetHealthRef", (480, 0), "PlayerHealth", health)
    for name, x in (("AfterHealth", 740), ("AfterAnim", 1040)):
        g.call(name, (x, 0), COMPONENT, "AddTickPrerequisiteComponent", [("PrerequisiteComponent", "in", COMPONENT)])
    links(g, ("Begin.then", "SetHealthRef.execute"), ("FindHealth.ReturnValue", "SetHealthRef.PlayerHealth"),
          ("SetHealthRef.then", "AfterHealth.execute"), ("SetHealthRef.Output_Get", "AfterHealth.PrerequisiteComponent"),
          ("AfterHealth.then", "AfterAnim.execute"), ("Anim.ReturnValue", "AfterAnim.PrerequisiteComponent"))

    # Every frame: was there real damage? Only that starts a new invulnerable time. Falling out of
    # the level ends it instead, so it does not count: it leads to the death animation.
    y = 900
    event(g, "Tick", (0, y), "ReceiveTick", [("DeltaSeconds", "out", "float")])
    g.get("Ref", (0, y + 220), "PlayerHealth", health)
    valid(g, "HasHealth", (200, y + 160))
    g.branch("IfHealth", (420, y))
    get_on(g, "Health", (200, y + 300), "Health", "int", HEALTH)
    get_on(g, "Until", (200, y + 420), "InvulnerableUntil", "real", HEALTH)
    g.get("Before", (420, y + 220), "LastUntil", "real")
    compare_real(g, "Renewed", (620, y + 200), "Greater_DoubleDouble")
    compare_int(g, "Alive", (620, y + 320), "Greater_IntInt", 'DefaultValue="0",')
    compare_real(g, "Safe", (620, y + 440), "Greater_DoubleDouble")
    both = [("A", "in", "bool"), ("B", "in", "bool"), ("ReturnValue", "out", "bool")]
    static(g, "And1", (820, y + 240), MATH, "BooleanAND", both)
    static(g, "And2", (980, y + 300), MATH, "BooleanAND", both)
    g.branch("IfDamaged", (1140, y))
    set_on(g, "Keep1", (1400, y - 120), "LastUntil", "real")
    set_on(g, "Keep2", (1400, y + 120), "LastUntil", "real")
    g.node("CallHurt", "/Script/BlueprintGraph.K2Node_CallFunction", (1640, y - 120), [
        'FunctionReference=(MemberName="PlayHurt",bSelfContext=True)'], [
        ("execute", "in", "exec"), ("then", "out", "exec"), ("self", "in", COMPONENT, "bHidden=True,")])
    links(g, ("Tick.then", "IfHealth.execute"), ("Ref.PlayerHealth", "HasHealth.Object"), ("HasHealth.ReturnValue", "IfHealth.Condition"),
          ("Ref.PlayerHealth", "Health.self"), ("Ref.PlayerHealth", "Until.self"), ("IfHealth.then", "IfDamaged.execute"),
          ("Until.InvulnerableUntil", "Renewed.A"), ("Before.LastUntil", "Renewed.B"), ("Health.Health", "Alive.A"),
          ("Until.InvulnerableUntil", "Safe.A"), ("Now.ReturnValue", "Safe.B"), ("Renewed.ReturnValue", "And1.A"),
          ("Alive.ReturnValue", "And1.B"), ("And1.ReturnValue", "And2.A"), ("Safe.ReturnValue", "And2.B"),
          ("And2.ReturnValue", "IfDamaged.Condition"), ("IfDamaged.then", "Keep1.execute"), ("IfDamaged.else", "Keep2.execute"),
          ("Until.InvulnerableUntil", "Keep1.LastUntil"), ("Until.InvulnerableUntil", "Keep2.LastUntil"), ("Keep1.then", "CallHurt.execute"))

    # While the hurt animation plays.
    g.get("Busy", (1900, y + 180), "Hurting", "bool")
    g.branch("IfHurting", (1900, y))
    g.branch("IfAlive", (2140, y))
    set_on(g, "Cancel", (2400, y + 260), "Hurting", "bool", default='DefaultValue="false",')     # death goes first
    g.get("End", (2140, y + 260), "HurtUntil", "real")
    compare_real(g, "Over", (2140, y + 360), "GreaterEqual_DoubleDouble")
    g.branch("IfOver", (2400, y))
    links(g, ("CallHurt.then", "IfHurting.execute"), ("Keep2.then", "IfHurting.execute"), ("Busy.Hurting", "IfHurting.Condition"),
          ("IfHurting.then", "IfAlive.execute"), ("Alive.ReturnValue", "IfAlive.Condition"), ("IfAlive.else", "Cancel.execute"),
          ("IfAlive.then", "IfOver.execute"), ("Now.ReturnValue", "Over.A"), ("End.HurtUntil", "Over.B"), ("Over.ReturnValue", "IfOver.Condition"))
    # Finished: the animation component takes over again.
    set_on(g, "Finish", (2660, y - 160), "Hurting", "bool", default='DefaultValue="false",')
    sprite_call(g, "LoopOn", (2900, y - 160), "SetLooping", looping("true"))
    sprite_call(g, "Resume", (3140, y - 160), "Play")
    tick_enabled(g, "AnimOn", (3380, y - 160), "true")
    links(g, ("IfOver.then", "Finish.execute"), ("Finish.then", "LoopOn.execute"), ("LoopOn.then", "Resume.execute"), ("Resume.then", "AnimOn.execute"))
    # Not finished: stay visible (the blinking would hide every other frame) and face the way it moves.
    sprite_call(g, "Visible", (2660, y + 120), "SetVisibility", [
        ("bNewVisibility", "in", "bool", 'DefaultValue="true",'), ("bPropagateToChildren", "in", "bool", 'DefaultValue="false",')], SCENE)
    g.call("Velocity", (2660, y + 320), ACTOR, "GetVelocity", [("ReturnValue", "out", t3d.VEC)], pure=True)
    static(g, "Split", (2860, y + 320), MATH, "BreakVector", [
        ("InVec", "in", t3d.VEC), ("X", "out", "real"), ("Y", "out", "real"), ("Z", "out", "real")])
    static(g, "Speed", (3040, y + 260), MATH, "Abs", [("A", "in", "real"), ("ReturnValue", "out", "real")])
    compare_real(g, "Moving", (3040, y + 360), "Greater_DoubleDouble", 'DefaultValue="10.0",')
    g.branch("IfMoving", (3040, y + 120))
    compare_real(g, "IsRight", (3040, y + 480), "Greater_DoubleDouble", 'DefaultValue="0.0",')
    static(g, "Yaw", (3240, y + 440), MATH, "SelectFloat", [
        ("A", "in", "real", 'DefaultValue="0.0",'), ("B", "in", "real", 'DefaultValue="180.0",'),
        ("bPickA", "in", "bool"), ("ReturnValue", "out", "real")])
    static(g, "Rotation", (3240, y + 300), MATH, "MakeRotator", [
        ("Roll", "in", "float", 'DefaultValue="0.0",'), ("Pitch", "in", "float", 'DefaultValue="0.0",'),
        ("Yaw", "in", "float"), ("ReturnValue", "out", t3d.ROT)])
    sprite_call(g, "Face", (3380, y + 120), "K2_SetWorldRotation", [
        ("NewRotation", "in", t3d.ROT), ("bSweep", "in", "bool", 'DefaultValue="false",'),
        ("SweepHitResult", "out", "/Script/CoreUObject.ScriptStruct'/Script/Engine.HitResult'"),
        ("bTeleport", "in", "bool", 'DefaultValue="false",')], SCENE)
    links(g, ("IfOver.else", "Visible.execute"), ("Visible.then", "IfMoving.execute"), ("Owner.ReturnValue", "Velocity.self"),
          ("Velocity.ReturnValue", "Split.InVec"), ("Split.X", "Speed.A"), ("Speed.ReturnValue", "Moving.A"),
          ("Moving.ReturnValue", "IfMoving.Condition"), ("IfMoving.then", "Face.execute"), ("Split.X", "IsRight.A"),
          ("IsRight.ReturnValue", "Yaw.bPickA"), ("Yaw.ReturnValue", "Rotation.Yaw"), ("Rotation.ReturnValue", "Face.NewRotation"))

    # The shared event.
    y = 1800
    g.node("PlayHurt", "/Script/BlueprintGraph.K2Node_CustomEvent", (0, y), ['CustomFunctionName="PlayHurt"'], [
        ("OutputDelegate", "out", "delegate"), ("then", "out", "exec")])
    tick_enabled(g, "AnimOff", (260, y), "false")
    sprite_call(g, "LoopOff", (520, y), "SetLooping", looping("false"))
    g.get("Book", (520, y + 180), "HurtFlipbook", BOOK)
    sprite_call(g, "SetBook", (760, y), "SetFlipbook", [("NewFlipbook", "in", BOOK), ("ReturnValue", "out", "bool")])
    sprite_call(g, "FromStart", (1000, y), "PlayFromStart")
    g.call("Length", (1000, y + 220), BOOKCOMP, "GetFlipbookLength", [("ReturnValue", "out", "float")], pure=True)
    static(g, "EndTime", (1200, y + 180), MATH, "Add_DoubleDouble", [("A", "in", "real"), ("B", "in", "real"), ("ReturnValue", "out", "real")])
    set_on(g, "SetEnd", (1380, y), "HurtUntil", "real")
    set_on(g, "SetBusy", (1620, y), "Hurting", "bool", default='DefaultValue="true",')
    links(g, ("PlayHurt.then", "AnimOff.execute"), ("AnimOff.then", "LoopOff.execute"), ("LoopOff.then", "SetBook.execute"),
          ("Book.HurtFlipbook", "SetBook.NewFlipbook"), ("SetBook.then", "FromStart.execute"), ("FromStart.then", "SetEnd.execute"),
          ("Sprite.ReturnValue", "Length.self"), ("Now.ReturnValue", "EndTime.A"), ("Length.ReturnValue", "EndTime.B"),
          ("EndTime.ReturnValue", "SetEnd.HurtUntil"), ("SetEnd.then", "SetBusy.execute"))
    return g


def main():
    if EAL.does_asset_exist(PINK + "/" + NAME):
        raise RuntimeError(PINK + "/" + NAME + " already exists; nothing was changed.")
    book = EAL.load_asset(HURT_BOOK)
    if book is None:
        raise RuntimeError("Missing " + HURT_BOOK)
    obj = '"object",PinSubCategoryObject="%s"'
    create(NAME, PINK, COMPONENT, {
        "HurtFlipbook": (obj % ("/Script/CoreUObject.Class'%s'" % BOOK), 5), "PlayerHealth": (obj % HEALTH, 2053),
        "LastUntil": ('"real",PinSubCategory="double"', 2053), "HurtUntil": ('"real",PinSubCategory="double"', 2053), "Hurting": ('"bool"', 2053)},
        build, {"HurtFlipbook": book}, "Hurt")
    unreal.log("HURT done")


if __name__ == "__main__":
    main()
