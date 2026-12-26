"""Text (T3D) description of the BPC_PinkMonsterAnim blueprint.

UE 5.4 Python cannot add blueprint nodes, so the graph is written as the same
text the editor uses for copy/paste and imported once. The result is an ordinary
blueprint that can be edited in the Blueprint editor.
"""
import hashlib

BP = "BPC_PinkMonsterAnim"
CLS = "/Script/CoreUObject.Class'%s'"
ACTOR, CHAR, MOVE = "/Script/Engine.Actor", "/Script/Engine.Character", "/Script/Engine.CharacterMovementComponent"
BOOK, BOOKCOMP = "/Script/Paper2D.PaperFlipbook", "/Script/Paper2D.PaperFlipbookComponent"
MATH = "/Script/Engine.KismetMathLibrary"
VEC = "/Script/CoreUObject.ScriptStruct'/Script/CoreUObject.Vector'"
ROT = "/Script/CoreUObject.ScriptStruct'/Script/CoreUObject.Rotator'"
BOOK_VARS = ("IdleFlipbook", "WalkFlipbook", "RunFlipbook", "JumpFlipbook")
SPEED_VARS = ("MoveThreshold", "RunThreshold")


def guid(*parts):
    return hashlib.md5("|".join((BP,) + parts).encode()).hexdigest().upper()


def ptype(kind):
    """'exec', 'bool', 'real', or a class/struct path -> (category, subcategory, object)."""
    if kind in ("exec", "bool", "delegate"):
        return kind, "", "None"
    if kind == "real":
        return "real", "double", "None"
    if kind == "float":
        return "real", "float", "None"
    if kind.startswith("class:"):
        return "class", "", '"%s"' % (CLS % kind[6:])
    if "ScriptStruct" in kind:
        return "struct", "", '"%s"' % kind
    return "object", "", '"%s"' % (CLS % kind)


class Graph:
    def __init__(self):
        self.nodes, self.links = {}, []

    def node(self, name, cls, pos, props, pins):
        # pins: (name, "in"/"out", kind[, extra text])
        self.nodes[name] = (cls, pos, props, pins)
        return name

    def call(self, name, pos, owner, func, pins, pure=False, self_kind=None):
        props = ["FunctionReference=(MemberParent=\"%s\",MemberName=\"%s\")" % (CLS % owner, func)]
        if pure:
            props.insert(0, "bIsPureFunc=True")
        hidden = owner == MATH
        head = [("self", "in", self_kind or owner, "bHidden=True," + 'DefaultObject="/Script/Engine.Default__KismetMathLibrary",' if hidden else "")]
        if not pure:
            head = [("execute", "in", "exec"), ("then", "out", "exec")] + head
        return self.node(name, "/Script/BlueprintGraph.K2Node_CallFunction", pos, props, head + pins)

    def branch(self, name, pos):
        return self.node(name, "/Script/BlueprintGraph.K2Node_IfThenElse", pos, [], [
            ("execute", "in", "exec"), ("Condition", "in", "bool"), ("then", "out", "exec"), ("else", "out", "exec")])

    def get(self, name, pos, var, kind, owner=None):
        if owner:
            props = ["VariableReference=(MemberParent=\"%s\",MemberName=\"%s\")" % (CLS % owner, var), "SelfContextInfo=NotSelfContext"]
            pins = [(var, "out", kind), ("self", "in", owner)]
        else:
            props = ["VariableReference=(MemberName=\"%s\",MemberGuid=%s,bSelfContext=True)" % (var, guid("var", var))]
            pins = [(var, "out", kind)]
        return self.node(name, "/Script/BlueprintGraph.K2Node_VariableGet", pos, props, pins)

    def link(self, a, b):
        self.links.append((tuple(a.split(".", 1)), tuple(b.split(".", 1))))

    def text(self, indent):
        known = {(n, p[0]) for n, v in self.nodes.items() for p in v[3]}
        linked = {}
        for a, b in self.links:
            for end in (a, b):
                if end not in known:
                    raise RuntimeError("Unknown pin %s.%s" % end)
            linked.setdefault(a, []).append(b)
            linked.setdefault(b, []).append(a)
        out = ["Begin Object Class=%s Name=\"%s\"\nEnd Object" % (v[0], n) for n, v in self.nodes.items()]
        for n, (cls, pos, props, pins) in self.nodes.items():
            rows = ["Begin Object Name=\"%s\"" % n] + ["   " + x for x in props]
            rows += ["   NodePosX=%d" % pos[0], "   NodePosY=%d" % pos[1], "   NodeGuid=" + guid("node", n)]
            for pin in pins:
                cat, sub, obj = ptype(pin[2])
                t = "PinId=%s,PinName=\"%s\"," % (guid("pin", n, pin[0]), pin[0])
                if pin[1] == "out":
                    t += "Direction=\"EGPD_Output\","
                t += "PinType.PinCategory=\"%s\",PinType.PinSubCategory=\"%s\",PinType.PinSubCategoryObject=%s," % (cat, sub, obj)
                t += pin[3] if len(pin) > 3 else ""
                if (n, pin[0]) in linked:
                    t += "LinkedTo=(%s)," % "".join("%s %s," % (m, guid("pin", m, q)) for m, q in linked[(n, pin[0])])
                rows.append("   CustomProperties Pin (%s)" % t)
            rows.append("End Object")
            out.append("\n".join(rows))
        return "\n".join(out)


def build_graph():
    g = Graph()
    g.node("Tick", "/Script/BlueprintGraph.K2Node_Event", (0, 0), [
        "EventReference=(MemberParent=\"%s\",MemberName=\"ReceiveTick\")" % (CLS % "/Script/Engine.ActorComponent"),
        "bOverrideFunction=True"], [("OutputDelegate", "out", "delegate"), ("then", "out", "exec"), ("DeltaSeconds", "out", "float")])
    g.call("Owner", (0, 160), "/Script/Engine.ActorComponent", "GetOwner", [("ReturnValue", "out", ACTOR)], pure=True)
    g.node("Cast", "/Script/BlueprintGraph.K2Node_DynamicCast", (260, 0), ["TargetType=\"%s\"" % (CLS % CHAR)], [
        ("execute", "in", "exec"), ("then", "out", "exec"), ("CastFailed", "out", "exec"),
        ("Object", "in", "/Script/CoreUObject.Object"), ("AsCharacter", "out", CHAR)])
    g.call("Book", (560, 420), ACTOR, "GetComponentByClass", [
        ("ComponentClass", "in", "class:/Script/Engine.ActorComponent", 'DefaultObject="%s",' % BOOKCOMP),
        ("ReturnValue", "out", BOOKCOMP)], pure=True)
    g.call("Velocity", (260, 260), ACTOR, "GetVelocity", [("ReturnValue", "out", VEC)], pure=True)
    g.call("Split", (480, 260), MATH, "BreakVector", [
        ("InVec", "in", VEC), ("X", "out", "real"), ("Y", "out", "real"), ("Z", "out", "real")], pure=True)
    g.call("Speed", (700, 260), MATH, "Abs", [("A", "in", "real"), ("ReturnValue", "out", "real")], pure=True)
    for n, y, var in (("IsMoving", 160, "MoveThreshold"), ("IsRunning", 300, "RunThreshold")):
        g.call(n, (920, y), MATH, "Greater_DoubleDouble", [("A", "in", "real"), ("B", "in", "real"), ("ReturnValue", "out", "bool")], pure=True)
        g.get("Get" + var, (700, y + 180), var, "real")
        g.link("Speed.ReturnValue", n + ".A")
        g.link("Get" + var + "." + var, n + ".B")
    g.call("IsRight", (700, -260), MATH, "Greater_DoubleDouble", [
        ("A", "in", "real"), ("B", "in", "real", 'DefaultValue="0.0",'), ("ReturnValue", "out", "bool")], pure=True)
    g.call("Yaw", (920, -260), MATH, "SelectFloat", [
        ("A", "in", "real", 'DefaultValue="0.0",'), ("B", "in", "real", 'DefaultValue="180.0",'),
        ("bPickA", "in", "bool"), ("ReturnValue", "out", "real")], pure=True)
    g.call("Rotation", (1140, -260), MATH, "MakeRotator", [
        ("Roll", "in", "float", 'DefaultValue="0.0",'), ("Pitch", "in", "float", 'DefaultValue="0.0",'),
        ("Yaw", "in", "float"), ("ReturnValue", "out", ROT)], pure=True)
    g.branch("IfMoving", (1180, 0))
    g.call("Face", (1420, -120), "/Script/Engine.SceneComponent", "K2_SetWorldRotation", [
        ("NewRotation", "in", ROT), ("bSweep", "in", "bool", 'DefaultValue="false",'),
        ("SweepHitResult", "out", "/Script/CoreUObject.ScriptStruct'/Script/Engine.HitResult'"),
        ("bTeleport", "in", "bool", 'DefaultValue="false",')])
    g.get("Movement", (1180, 220), "CharacterMovement", MOVE, owner=CHAR)
    g.call("Falling", (1400, 220), "/Script/Engine.NavMovementComponent", "IsFalling", [("ReturnValue", "out", "bool")], pure=True)
    g.branch("IfFalling", (1760, 0))
    g.branch("IfRunning", (2020, 120))
    g.branch("IfWalking", (2280, 240))
    for kind, pos in (("Jump", (2540, -160)), ("Run", (2540, 20)), ("Walk", (2540, 200)), ("Idle", (2540, 380))):
        g.call("Play" + kind, pos, BOOKCOMP, "SetFlipbook", [("NewFlipbook", "in", BOOK), ("ReturnValue", "out", "bool")])
        var = kind + "Flipbook"
        g.get("Get" + var, (2300, pos[1] + 110 if kind != "Walk" else pos[1] + 200), var, BOOK)
        g.link("Get" + var + "." + var, "Play" + kind + ".NewFlipbook")
        g.link("Book.ReturnValue", "Play" + kind + ".self")
    for a, b in (
        ("Tick.then", "Cast.execute"), ("Owner.ReturnValue", "Cast.Object"), ("Cast.then", "IfMoving.execute"),
        ("Cast.AsCharacter", "Velocity.self"), ("Cast.AsCharacter", "Book.self"), ("Cast.AsCharacter", "Movement.self"),
        ("Velocity.ReturnValue", "Split.InVec"), ("Split.X", "Speed.A"), ("Split.X", "IsRight.A"),
        ("IsRight.ReturnValue", "Yaw.bPickA"), ("Yaw.ReturnValue", "Rotation.Yaw"), ("Rotation.ReturnValue", "Face.NewRotation"),
        ("Book.ReturnValue", "Face.self"), ("IsMoving.ReturnValue", "IfMoving.Condition"), ("IfMoving.then", "Face.execute"),
        ("Face.then", "IfFalling.execute"), ("IfMoving.else", "IfFalling.execute"),
        ("Movement.CharacterMovement", "Falling.self"), ("Falling.ReturnValue", "IfFalling.Condition"),
        ("IfFalling.then", "PlayJump.execute"), ("IfFalling.else", "IfRunning.execute"),
        ("IsRunning.ReturnValue", "IfRunning.Condition"), ("IfRunning.then", "PlayRun.execute"), ("IfRunning.else", "IfWalking.execute"),
        ("IsMoving.ReturnValue", "IfWalking.Condition"), ("IfWalking.then", "PlayWalk.execute"), ("IfWalking.else", "PlayIdle.execute"),
    ):
        g.link(a, b)
    return g


def t3d(actor_class):
    g = build_graph()
    var_rows = []
    for i, var in enumerate(BOOK_VARS + SPEED_VARS):
        kind = '"object",PinSubCategoryObject="%s"' % (CLS % BOOK) if var in BOOK_VARS else '"real",PinSubCategory="double"'
        var_rows.append('NewVariables(%d)=(VarName="%s",VarGuid=%s,VarType=(PinCategory=%s),FriendlyName="%s",Category=NSLOCTEXT("PinkMonster","Animation","Animation"),PropertyFlags=5)'
                        % (i, var, guid("var", var), kind, var))
    node_rows = ['Nodes(%d)="%s\'%s\'"' % (i, v[0], n) for i, (n, v) in enumerate(g.nodes.items())]
    return "\n".join([
        "Begin Map Name=/Temp/PinkMonsterImport", "Begin Level", "Begin Actor Class=%s Name=PinkMonsterImport" % actor_class,
        'Begin Object Class=/Script/Engine.Blueprint Name="%s"' % BP,
        'Begin Object Class=/Script/Engine.EdGraph Name="EventGraph"', g.text(1),
        "Schema=\"%s\"" % (CLS % "/Script/BlueprintGraph.EdGraphSchema_K2"), *node_rows,
        "bAllowDeletion=False", "GraphGuid=" + guid("graph"), "End Object",
        "ParentClass=\"%s\"" % (CLS % "/Script/Engine.ActorComponent"),
        "BlueprintSystemVersion=2", "UbergraphPages(0)=\"/Script/Engine.EdGraph'EventGraph'\"", *var_rows,
        "BlueprintGuid=" + guid("bp"), "End Object",
        "Held=\"/Script/Engine.Blueprint'%s'\"" % BP,   # keeps it alive through the import's garbage collection
        "End Actor", "End Level", "End Map", ""])


