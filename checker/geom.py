"""Port geometry of Logisim-evolution 3.9.0 components, transcribed from its source
(AbstractGate, NotGate, AbstractFlipFlop, Register, Comparator, Adder, Rom/RamAppearance,
SplitterParameters, DefaultEvolutionAppearance).  All components face east (default)."""

def gate_inputs(n, size=50):
    if n <= 3:
        if size < 40: ss, sd, sl = -5, 10, 10
        elif size < 60 or n <= 2: ss, sd, sl = -10, 20, 20
        else: ss, sd, sl = -15, 30, 30
    elif n == 4 and size >= 60: ss, sd, sl = -5, 20, 0
    else: ss, sd, sl = -5, 10, 10
    out = []
    for i in range(n):
        if n & 1: dy = ss * (n - 1) + sd * i
        else:
            dy = ss * n + sd * i
            if i >= n // 2: dy += sl
            if n == 4 and size >= 60: dy -= 10
        out.append((-size, dy))
    return out

def ports(name, a, circuits=None):
    """-> dict portname -> (dx, dy, width, dir) ; dir in 'in','out','io'."""
    w = int(a.get("width", 1))
    if name in ("AND Gate", "OR Gate", "XOR Gate"):
        n = int(a.get("inputs", 2)); size = int(a.get("size", 50))
        assert name != "XOR Gate"
        d = {"out": (0, 0, w, "out")}
        for i, (dx, dy) in enumerate(gate_inputs(n, size)):
            d[f"in{i}"] = (dx, dy, w, "in")
        return d
    if name == "NOT Gate":
        size = a.get("size", "30")
        return {"out": (0, 0, w, "out"), "in": (-20 if size == "20" else -30, 0, w, "in")}
    if name == "D Flip-Flop":
        assert a.get("appearance") == "logisim_evolution"
        return {"D": (-10, 10, 1, "in"), "CLK": (-10, 50, 1, "in"), "Q": (50, 10, 1, "out"),
                "nQ": (50, 50, 1, "out"), "R": (20, 60, 1, "in"), "S": (20, 0, 1, "in")}
    if name == "Register":
        assert a.get("appearance") == "logisim_evolution"
        return {"Q": (60, 30, w, "out"), "D": (0, 30, w, "in"), "CLK": (0, 70, 1, "in"),
                "CLR": (30, 90, 1, "in"), "EN": (0, 50, 1, "in")}
    if name == "Comparator":
        return {"A": (-40, -10, w, "in"), "B": (-40, 10, w, "in"), "GT": (0, -10, 1, "out"),
                "EQ": (0, 0, 1, "out"), "LT": (0, 10, 1, "out")}
    if name == "Adder":
        return {"A": (-40, -10, w, "in"), "B": (-40, 10, w, "in"), "S": (0, 0, w, "out"),
                "Cin": (-20, -20, 1, "in"), "Cout": (-20, 20, 1, "out")}
    if name == "ROM":
        aw, dw = int(a["addrWidth"]), int(a["dataWidth"])
        assert dw > 1
        return {"A": (0, 10, aw, "in"), "D": (240, 60, dw, "out")}
    if name in ("Pin",):
        return {"p": (0, 0, w, "pin")}
    if name == "Tunnel":
        return {"p": (0, 0, w, "io")}
    if name == "Constant":
        return {"p": (0, 0, w, "out")}
    if name == "Clock":
        return {"p": (0, 0, 1, "out")}
    if name == "Button":
        return {"p": (0, 0, 1, "out")}
    if name == "LED":
        return {"p": (0, 0, 1, "in")}
    if name == "Hex Digit Display":
        return {"p": (0, 0, 4, "in")}
    if name == "Splitter":
        f = int(a["fanout"]); inc = int(a["incoming"]); sp = int(a.get("spacing", 1))
        assert a.get("appear", "left") == "left" and a.get("facing", "east") == "east"
        gap = 10 * sp
        d = {"comb": (0, 0, inc, "io")}
        ends = [int(a[f"bit{i}"]) for i in range(inc)]
        for k in range(f):
            wk = sum(1 for e in ends if e == k)
            d[f"e{k}"] = (20, -(10 + gap * (f - 1)) + gap * k, wk, "io")
        return d
    if name == "Text":
        return {}
    if circuits is not None and name in circuits:
        return circuits[name].instance_ports()
    raise KeyError(name)

SUB_WIDTH = 220   # evolution appearance, fixed-size named box: 25*8 -> 220

def sub_ports(pins):
    """pins: list of (label, x, y, width, is_output). Returns port dict for an instance."""
    ins = sorted([p for p in pins if not p[4]], key=lambda p: (p[2], p[1]))
    outs = sorted([p for p in pins if p[4]], key=lambda p: (p[2], p[1]))
    assert outs, "need at least one output"
    d = {}
    for i, p in enumerate(ins):
        d[p[0]] = (-SUB_WIDTH, 20 * i, p[3], "in")
    for j, p in enumerate(outs):
        d[p[0]] = (0, 20 * j, p[3], "out")
    return d
