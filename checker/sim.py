"""Independent netlist checker + cycle simulator for the generated .circ files.
Reads the XML back (not the generator's objects), rebuilds connectivity from
Logisim pin geometry (geom.py), lints it, and simulates."""
import xml.etree.ElementTree as ET
from collections import defaultdict
from geom import ports, sub_ports

def P(s):
    x, y = s.strip("()").split(","); return (int(x), int(y))

class CircDef:
    def __init__(self, el):
        self.name = el.get("name"); self.comps = []; self.wires = []
        for ch in el:
            if ch.tag == "comp":
                a = {}
                for at in ch.findall("a"):
                    a[at.get("name")] = at.get("val") if at.get("val") is not None else (at.text or "")
                self.comps.append((ch.get("name"), P(ch.get("loc")), a, ch.get("lib")))
            elif ch.tag == "wire":
                self.wires.append((P(ch.get("from")), P(ch.get("to"))))
        self.pins = [(a.get("label", ""), loc[0], loc[1], int(a.get("width", 1)), a.get("output") == "true")
                     for (n, loc, a, _) in self.comps if n == "Pin"]
    def instance_ports(self): return sub_ports(self.pins)

def load(path):
    root = ET.parse(path).getroot()
    defs = {e.get("name"): CircDef(e) for e in root.findall("circuit")}
    return defs, root.find("main").get("name")

class UF:
    def __init__(self): self.p = {}
    def f(self, a):
        p = self.p
        if a not in p: p[a] = a; return a
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    def u(self, a, b):
        a, b = self.f(a), self.f(b)
        if a != b: self.p[a] = b

def parse_rom(text):
    lines = text.strip().split("\n"); aw, dw = map(int, lines[0].split(":")[1].split())
    vals = []
    for tok in " ".join(lines[1:]).split():
        if "*" in tok: n, v = tok.split("*"); vals += [int(v, 16)] * int(n)
        else: vals.append(int(tok, 16))
    vals += [0] * ((1 << aw) - len(vals))
    return vals

class Netlist:
    """Flatten from `root` circuit. Root input pins become harness inputs."""
    def __init__(self, defs, root, lint=True):
        self.defs = defs; self.uf = UF(); self.prims = []; self.errors = []; self.lintmsgs = []
        self.named = {}        # (path, label) -> list of bit ids  for tunnels/pins of every instance
        self.harness_in = {}   # label -> bits ; root input pins
        self.root_out = {}
        self.inst(root, (), lint)
        self.finish()

    def inst(self, cname, path, lint):
        C = self.defs[cname]
        puf = UF()
        for a, b in C.wires: puf.u(a, b)
        portrefs = []   # (point, compidx, portname, width)
        for i, (n, loc, a, lib) in enumerate(C.comps):
            pd = ports(n, a, self.defs)
            for pn, (dx, dy, w, d) in pd.items():
                pt = (loc[0] + dx, loc[1] + dy); puf.f(pt); portrefs.append((pt, i, pn, w))
            if n == "Tunnel": puf.u((loc[0], loc[1]), ("T", a["label"]))
        # ---- lint geometry
        if lint:
            ends = defaultdict(int)
            for a, b in C.wires: ends[a] += 1; ends[b] += 1
            pts = set(p for p, *_ in portrefs)
            for a, b in C.wires:
                for q in list(pts) + list(ends):
                    if q in (a, b): continue
                    if (a[0] == b[0] == q[0] and min(a[1], b[1]) < q[1] < max(a[1], b[1])) or \
                       (a[1] == b[1] == q[1] and min(a[0], b[0]) < q[0] < max(a[0], b[0])):
                        self.lintmsgs.append(f"{cname}: point {q} lies inside wire {a}-{b}")
            for q, k in ends.items():
                if q not in pts and k < 2: self.lintmsgs.append(f"{cname}: dangling wire end {q}")
            seen = defaultdict(list)
            for p, i, pn, w in portrefs: seen[p].append((C.comps[i][0], pn))
            for p, lst in seen.items():
                if len(lst) > 1: self.lintmsgs.append(f"{cname}: ports overlap at {p}: {lst}")
        # ---- widths per point net
        netw = {}
        for pt, i, pn, w in portrefs:
            r = puf.f(pt)
            if r in netw and netw[r] != w:
                self.errors.append(f"{cname}{path}: width clash at {pt} ({C.comps[i][0]}.{pn} {w} vs {netw[r]})")
            netw.setdefault(r, w)
        for n, loc, a, lib in C.comps:
            if n == "Tunnel":
                r = puf.f(loc); tw = int(a.get("width", 1))
                if netw.get(r, tw) != tw: self.errors.append(f"{cname}: tunnel {a['label']} width {tw} vs {netw[r]}")
        def bits(pt):
            r = puf.f(pt); return [(path, r, b) for b in range(netw[r])]
        for n, loc, a, lib in C.comps:
            if n in ("Tunnel", "Pin"):
                self.named.setdefault((path, a.get("label")), bits(loc))
        # ---- components
        for i, (n, loc, a, lib) in enumerate(C.comps):
            pd = ports(n, a, self.defs)
            pb = {pn: bits((loc[0] + dx, loc[1] + dy)) for pn, (dx, dy, w, d) in pd.items()}
            if n == "Splitter":
                ends = [int(a[f"bit{k}"]) for k in range(int(a["incoming"]))]
                pos = defaultdict(int)
                for k, e in enumerate(ends):
                    self.uf.u(pb["comb"][k], pb[f"e{e}"][pos[e]]); pos[e] += 1
            elif n in self.defs:
                child = path + (i,)
                self.inst(n, child, lint)
                for lab, (dx, dy, w, d) in pd.items():
                    inner = self.named[(child, lab)]
                    for x, y in zip(pb[lab], inner): self.uf.u(x, y)
            elif n == "Pin":
                if path == ():
                    if a.get("output") == "true": self.root_out[a["label"]] = pb["p"]
                    else:
                        self.harness_in[a["label"]] = pb["p"]
                        self.prims.append(("SRC", a["label"], {}, {"out": pb["p"]}, path))
            elif n in ("Tunnel", "Text", "LED", "Hex Digit Display"):
                if n in ("LED", "Hex Digit Display"):
                    self.prims.append(("SINK", a.get("label", n), {"in": pb["p"]}, {}, path))
            elif n in ("Clock", "Button"):
                self.prims.append(("SRC", a.get("label"), {}, {"out": pb["p"]}, path))
            elif n == "Constant":
                v = int(a.get("value", "0x1"), 16)
                self.prims.append(("CONST", v, {}, {"out": pb["p"]}, path))
            elif n in ("AND Gate", "OR Gate", "NOT Gate"):
                ins = {k: v for k, v in pb.items() if k != "out"}
                self.prims.append((n.split()[0], None, ins, {"out": pb["out"]}, path))
            elif n == "D Flip-Flop":
                self.prims.append(("DFF", a.get("label", ""), {"D": pb["D"], "CLK": pb["CLK"], "R": pb["R"], "S": pb["S"]},
                                   {"Q": pb["Q"], "nQ": pb["nQ"]}, path))
            elif n == "Register":
                self.prims.append(("REG", a.get("label", ""), {"D": pb["D"], "CLK": pb["CLK"], "EN": pb["EN"], "CLR": pb["CLR"]},
                                   {"Q": pb["Q"]}, path))
            elif n == "Comparator":
                assert a.get("mode") == "unsigned", "comparator must be unsigned"
                self.prims.append(("CMP", None, {"A": pb["A"], "B": pb["B"]},
                                   {"GT": pb["GT"], "EQ": pb["EQ"], "LT": pb["LT"]}, path))
            elif n == "Adder":
                self.prims.append(("ADD", None, {"A": pb["A"], "B": pb["B"], "Cin": pb["Cin"]},
                                   {"S": pb["S"], "Cout": pb["Cout"]}, path))
            elif n == "ROM":
                self.prims.append(("ROM", parse_rom(a["contents"]), {"A": pb["A"]}, {"D": pb["D"]}, path))
            else:
                self.errors.append(f"unknown component {n}")

    def finish(self):
        f = self.uf.f
        # canonical bit nets
        self.prims = [(t, x, {k: [f(b) for b in v] for k, v in ins.items()},
                       {k: [f(b) for b in v] for k, v in outs.items()}, path)
                      for (t, x, ins, outs, path) in self.prims]
        drivers = defaultdict(list); readers = defaultdict(list)
        for i, (t, x, ins, outs, path) in enumerate(self.prims):
            for k, v in outs.items():
                for b in v: drivers[b].append((i, k))
            for k, v in ins.items():
                for b in v: readers[b].append((i, k))
        for b, d in drivers.items():
            if len(d) > 1: self.errors.append(f"multiple drivers on a net: {[self.prims[i][0] + '.' + k for i, k in d]}")
        self.drivers = drivers; self.readers = readers
        allowed_float = {("REG", "EN"), ("REG", "CLR"), ("ADD", "Cin"), ("DFF", "R"), ("DFF", "S")}
        for b, rs in readers.items():
            if b not in drivers:
                for i, k in rs:
                    if (self.prims[i][0], k) not in allowed_float:
                        self.errors.append(f"floating input {self.prims[i][0]}.{k} in {self.path_name(self.prims[i][4])}")
        # combinational topo order (DFF outputs are sources; REG.Q depends on CLR only)
        comb = [i for i, p in enumerate(self.prims) if p[0] not in ("SINK",)]
        deps = {}
        for i in comb:
            t, x, ins, outs, path = self.prims[i]
            src_ins = []
            if t in ("DFF", "SRC", "CONST"): src_ins = []
            elif t == "REG": src_ins = ins["CLR"]
            else: src_ins = [b for v in ins.values() for b in v]
            deps[i] = set(j for b in src_ins for (j, _) in drivers.get(b, []))
        order, state = [], {}
        def visit(i, stack):
            if state.get(i) == 2: return
            if state.get(i) == 1: raise RuntimeError("combinational loop")
            state[i] = 1
            for j in deps[i]: visit(j, stack)
            state[i] = 2; order.append(i)
        import sys; sys.setrecursionlimit(100000)
        for i in comb: visit(i, [])
        self.order = order
        self.clk_nets = set()
        for t, x, ins, outs, path in self.prims:
            if t in ("DFF", "REG"): self.clk_nets.add(ins["CLK"][0])

    def path_name(self, path):
        return "/".join(map(str, path)) or "root"

class Sim:
    def __init__(self, nl):
        self.nl = nl; self.v = {}; self.inputs = {}; self.state = {}
        for i, p in enumerate(nl.prims):
            if p[0] in ("DFF", "REG"): self.state[i] = 0
        self.settle()
    def g(self, bits, allow_none=False):
        val = 0
        for k, b in enumerate(bits):
            x = self.v.get(b)
            if x is None:
                if allow_none: return None
                raise RuntimeError("read of floating net")
            val |= x << k
        return val
    def s(self, bits, val):
        for k, b in enumerate(bits): self.v[b] = (val >> k) & 1
    def settle(self):
        self.v = {}
        for i in self.nl.order:
            t, x, ins, outs, path = self.nl.prims[i]
            if t == "SRC": self.s(outs["out"], self.inputs.get(x, 0))
            elif t == "CONST": self.s(outs["out"], x)
            elif t == "AND": self.s(outs["out"], int(all(self.g(v) for v in ins.values())))
            elif t == "OR": self.s(outs["out"], int(any(self.g(v) for v in ins.values())))
            elif t == "NOT": self.s(outs["out"], 1 - self.g(ins["in"]))
            elif t == "DFF":
                self.s(outs["Q"], self.state[i]); self.s(outs["nQ"], 1 - self.state[i])
            elif t == "REG":
                clr = self.g(ins["CLR"], True)
                if clr: self.state[i] = 0
                self.s(outs["Q"], self.state[i])
            elif t == "CMP":
                a, b = self.g(ins["A"]), self.g(ins["B"])
                self.s(outs["GT"], int(a > b)); self.s(outs["EQ"], int(a == b)); self.s(outs["LT"], int(a < b))
            elif t == "ADD":
                w = len(outs["S"]); c = self.g(ins["Cin"], True) or 0
                r = self.g(ins["A"]) + self.g(ins["B"]) + c
                self.s(outs["S"], r & ((1 << w) - 1)); self.s(outs["Cout"], r >> w)
            elif t == "ROM":
                self.s(outs["D"], x[self.g(ins["A"])])
    def tick(self):
        new = {}
        for i, p in enumerate(self.nl.prims):
            t, x, ins, outs, path = p
            if t == "DFF": new[i] = self.g(ins["D"])
            elif t == "REG":
                if self.g(ins["CLR"], True): new[i] = 0
                elif self.g(ins["EN"], True) == 0: new[i] = self.state[i]
                else: new[i] = self.g(ins["D"])
        self.state.update(new); self.settle()
    def set(self, label, val): self.inputs[label] = val; self.settle()
    def read(self, label, path=()): return self.g([self.nl.uf.f(b) for b in self.nl.named[(path, label)]])
    def out(self, label): return self.g([self.nl.uf.f(b) for b in self.nl.root_out[label]])
    def ff(self, label):
        return [i for i, p in enumerate(self.nl.prims) if p[0] in ("DFF", "REG") and p[1] == label]
