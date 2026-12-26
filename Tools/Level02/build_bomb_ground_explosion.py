"""Create BPC_BombGroundExplosion (UE 5.4): bombs explode when they land, as they do on the player.

Already run for this project; add_bomb_ground_explosion.py puts it on BP_FallingBomb.
Creates one new asset and stops if it already exists. No level is changed.
Run it only as a commandlet (-run=pythonscript) with the editor closed.

Runs before the bomb's own tick and looks ahead with the same trace. When the bomb is about to
land: marks it as exploding, so the bomb no longer falls or removes itself, switches its
collision off, so this explosion costs no heart, and plays the bomb's own explosion.
Bombs removed in the air by BP_MagicPot or below the level still disappear without one.
"""
import os
import sys
import unreal

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_falling_bombs import (
    BOMB, BOOK, COLOR, EXPLOSION_FPS, EXPLOSION_FRAMES, HIT, SCENE, SOLID_RADIUS, SPRITE, TWO_REAL, VEC,
    break_vector, make_vector, my_component)
from build_level02_timer import (
    ACTOR, COMPONENT, EAL, LEVEL02, MATH, OBJECT, SYSTEM, bp_class, create, event, get_on, links, owner_node, set_on, static, t3d)

NAME = "BPC_BombGroundExplosion"
BOMB_CLASS = bp_class(LEVEL02, BOMB)


def graph():
    g = t3d.Graph()
    event(g, "Begin", (0, -300), "ReceiveBeginPlay")
    owner_node(g, (0, 200))
    g.node("Me", "/Script/BlueprintGraph.K2Node_Self", (0, -140), [], [("self", "out", COMPONENT)])
    g.call("GoFirst", (300, -300), ACTOR, "AddTickPrerequisiteComponent", [("PrerequisiteComponent", "in", COMPONENT)])
    links(g, ("Begin.then", "GoFirst.execute"), ("Owner.ReturnValue", "GoFirst.self"), ("Me.self", "GoFirst.PrerequisiteComponent"))

    event(g, "Tick", (0, 0), "ReceiveTick", [("DeltaSeconds", "out", "float")])
    g.node("Bomb", "/Script/BlueprintGraph.K2Node_DynamicCast", (260, 0), ['TargetType="%s"' % BOMB_CLASS], [
        ("execute", "in", "exec"), ("then", "out", "exec"), ("CastFailed", "out", "exec"),
        ("Object", "in", OBJECT), ("AsBP Falling Bomb", "out", "raw:" + BOMB_CLASS)])
    bomb = "Bomb.AsBP Falling Bomb"
    get_on(g, "IsExploding", (480, 160), "Exploding", "bool", BOMB_CLASS)
    g.branch("IfExploding", (560, 0))
    g.call("Here", (260, 420), ACTOR, "K2_GetActorLocation", [("ReturnValue", "out", VEC)], pure=True)
    break_vector(g, "Split", (460, 420))
    get_on(g, "Speed", (260, 560), "FallSpeed", "real", BOMB_CLASS)
    static(g, "Step", (460, 600), MATH, "Multiply_DoubleDouble", TWO_REAL)
    static(g, "Lower", (640, 520), MATH, "Subtract_DoubleDouble", TWO_REAL)
    make_vector(g, "Next", (800, 420))
    static(g, "Trace", (860, 60), SYSTEM, "SphereTraceSingle", [          # the same as in BP_FallingBomb
        ("WorldContextObject", "in", OBJECT, "bHidden=True,"), ("Start", "in", VEC), ("End", "in", VEC),
        ("Radius", "in", "float", 'DefaultValue="%.1f",' % SOLID_RADIUS),
        ("TraceChannel", "in", "enum:/Script/Engine.ETraceTypeQuery", 'DefaultValue="TraceTypeQuery1",'),
        ("bTraceComplex", "in", "bool", 'DefaultValue="false",'),
        ("ActorsToIgnore", "in", ACTOR, "PinType.ContainerType=Array,PinType.bIsReference=True,PinType.bIsConst=True,"),
        ("DrawDebugType", "in", "enum:/Script/Engine.EDrawDebugTrace", 'DefaultValue="None",'), ("OutHit", "out", HIT),
        ("bIgnoreSelf", "in", "bool", 'DefaultValue="true",'), ("TraceColor", "in", COLOR), ("TraceHitColor", "in", COLOR),
        ("DrawTime", "in", "float", 'DefaultValue="5.0",'), ("ReturnValue", "out", "bool")], pure=False)
    g.branch("IfLanding", (1180, 60))
    set_on(g, "Explode", (1420, 60), "Exploding", "bool", BOMB_CLASS, 'DefaultValue="true",')
    g.call("Harmless", (1680, 60), ACTOR, "SetActorEnableCollision", [("bNewActorEnableCollision", "in", "bool", 'DefaultValue="false",')])
    my_component(g, "Picture", (1680, 280), SPRITE)
    my_component(g, "Fire", (1940, 280), BOOK)
    for name, x, value in (("HideBomb", 1940, "false"), ("ShowFire", 2200, "true")):
        g.call(name, (x, 60), SCENE, "SetVisibility", [
            ("bNewVisibility", "in", "bool", 'DefaultValue="%s",' % value), ("bPropagateToChildren", "in", "bool", 'DefaultValue="false",')])
    g.call("Once", (2460, 60), BOOK, "SetLooping", [("bNewLooping", "in", "bool", 'DefaultValue="false",')])
    g.call("PlayFire", (2700, 60), BOOK, "PlayFromStart", [])
    g.call("Expire", (2940, 60), ACTOR, "SetLifeSpan", [("InLifespan", "in", "float", 'DefaultValue="%.2f",' % (EXPLOSION_FRAMES / EXPLOSION_FPS))])
    links(g, ("Tick.then", "Bomb.execute"), ("Owner.ReturnValue", "Bomb.Object"), ("Bomb.then", "IfExploding.execute"),
          (bomb, "IsExploding.self"), ("IsExploding.Exploding", "IfExploding.Condition"), ("IfExploding.else", "Trace.execute"),
          ("Owner.ReturnValue", "Here.self"), ("Here.ReturnValue", "Split.InVec"), (bomb, "Speed.self"), ("Speed.FallSpeed", "Step.A"),
          ("Tick.DeltaSeconds", "Step.B"), ("Split.Z", "Lower.A"), ("Step.ReturnValue", "Lower.B"), ("Split.X", "Next.X"),
          ("Split.Y", "Next.Y"), ("Lower.ReturnValue", "Next.Z"), ("Here.ReturnValue", "Trace.Start"), ("Next.ReturnValue", "Trace.End"),
          ("Trace.then", "IfLanding.execute"), ("Trace.ReturnValue", "IfLanding.Condition"), ("IfLanding.then", "Explode.execute"),
          (bomb, "Explode.self"), ("Explode.then", "Harmless.execute"), ("Owner.ReturnValue", "Harmless.self"),
          ("Harmless.then", "HideBomb.execute"), ("HideBomb.then", "ShowFire.execute"), ("ShowFire.then", "Once.execute"),
          ("Once.then", "PlayFire.execute"), ("PlayFire.then", "Expire.execute"), ("Owner.ReturnValue", "Expire.self"),
          ("Owner.ReturnValue", "Picture.self"), ("Owner.ReturnValue", "Fire.self"), ("Picture.ReturnValue", "HideBomb.self"),
          ("Fire.ReturnValue", "ShowFire.self"), ("Fire.ReturnValue", "Once.self"), ("Fire.ReturnValue", "PlayFire.self"))
    return g


def main():
    if EAL.does_asset_exist(LEVEL02 + "/" + NAME):
        raise RuntimeError(NAME + " already exists; nothing was changed.")
    create(NAME, LEVEL02, COMPONENT, {}, graph, {}, "Bomb")
    unreal.log("BOMB ground explosion done")


if __name__ == "__main__":
    main()
