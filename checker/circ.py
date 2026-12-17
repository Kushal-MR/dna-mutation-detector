"""Tiny .circ writer: components + tunnel stubs, Logisim-evolution 3.9.0 format."""
from geom import ports, sub_ports

LIB = {"Pin": 0, "Tunnel": 0, "Splitter": 0, "Constant": 0, "Clock": 0,
       "AND Gate": 1, "OR Gate": 1, "NOT Gate": 1,
       "Comparator": 3, "Adder": 3,
       "D Flip-Flop": 4, "Register": 4, "ROM": 4,
       "Button": 5, "LED": 5, "Hex Digit Display": 5, "Text": 8}

def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))

class Circuit:
    def __init__(self, name, registry):
        self.name = name; self.comps = []; self.wires = []; self.pins = []
        self.reg = registry; registry[name] = self
        self.freq = "1.0"
        self.tunnel_font = None   # e.g. "SansSerif plain 10" for small tunnel tags   # Logisim tick frequency remembered for this circuit

    # ---- primitives
    def comp(self, name, loc, **attrs):
        attrs = {k: str(v) for k, v in attrs.items()}
        self.comps.append((name, loc, attrs))
        return (name, loc, attrs)

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            if a != b:
                assert a[0] == b[0] or a[1] == b[1], (a, b)
                self.wires.append((a, b))

    def text(self, loc, s):
        self.comp("Text", loc, text=s)

    def tunnel(self, loc, label, width, facing):
        a = {"label": label}
        if width != 1: a["width"] = width
        if facing != "west": a["facing"] = facing
        if self.tunnel_font: a["labelfont"] = self.tunnel_font
        self.comp("Tunnel", loc, **a)

    def instance_ports(self):
        return sub_ports(self.pins)

    # ---- component with every listed port taken to a tunnel
    def place(self, name, loc, conn, stub=20, stubs=None, **attrs):
        """conn: {port: tunnel label}.  stubs: per-port stub length overrides."""
        attrs = {k: str(v) for k, v in attrs.items()}
        pd = ports(name, attrs, self.reg)
        xs = [p[0] for p in pd.values()]
        lo, hi = min(xs), max(xs)
        self.comps.append((name, loc, attrs))
        for pn, label in conn.items():
            dx, dy, w, _ = pd[pn]
            p = (loc[0] + dx, loc[1] + dy)
            L = (stubs or {}).get(pn, stub)
            if dx == lo and lo != hi: q, f = (p[0] - L, p[1]), "east"
            elif dx == hi and lo != hi: q, f = (p[0] + L, p[1]), "west"
            elif dy > 0: q, f = (p[0], p[1] + L), "north"
            else: q, f = (p[0], p[1] - L), "south"
            self.wire(p, q)
            self.tunnel(q, label, w, f)
        return pd

    def pin_in(self, loc, label, width=1, net=None):
        """Input pin; its wire ends in a tunnel named `net` (default: the pin label)."""
        self.pins.append((label, loc[0], loc[1], width, False))
        a = {"label": label, "facing": "east"}
        if width != 1: a["width"] = width
        self.comp("Pin", loc, **a)
        self.wire(loc, (loc[0] + 30, loc[1]))
        self.tunnel((loc[0] + 30, loc[1]), net or label, width, "west")

    def pin_out(self, loc, label, width=1, net=None):
        self.pins.append((label, loc[0], loc[1], width, True))
        a = {"label": label, "facing": "west", "output": "true"}
        if width != 1: a["width"] = width
        self.comp("Pin", loc, **a)
        self.wire((loc[0] - 30, loc[1]), loc)
        self.tunnel((loc[0] - 30, loc[1]), net or label, width, "east")

    def const(self, loc, label, width, value):
        """Constant driving a tunnel."""
        a = {"value": hex(value)}
        if width != 1: a["width"] = width
        self.comp("Constant", loc, **a)
        self.wire(loc, (loc[0] + 20, loc[1]))
        self.tunnel((loc[0] + 20, loc[1]), label, width, "west")

    def xml(self):
        L = [f'  <circuit name="{esc(self.name)}">',
             '    <a name="appearance" val="logisim_evolution"/>',
             f'    <a name="circuit" val="{esc(self.name)}"/>',
             '    <a name="circuitnamedboxfixedsize" val="true"/>',
             '    <a name="simulationFrequency" val="1.0"/>']
        for name, (x, y), attrs in self.comps:
            lib = LIB.get(name)
            head = f'    <comp lib="{lib}" loc="({x},{y})" name="{esc(name)}"' if lib is not None \
                else f'    <comp loc="({x},{y})" name="{esc(name)}"'
            if not attrs:
                L.append(head + "/>"); continue
            L.append(head + ">")
            for k, v in attrs.items():
                if "\n" in v:
                    L.append(f'      <a name="{k}">{esc(v)}</a>')
                else:
                    L.append(f'      <a name="{k}" val="{esc(v)}"/>')
            L.append("    </comp>")
        for (a, b) in self.wires:
            L.append(f'    <wire from="({a[0]},{a[1]})" to="({b[0]},{b[1]})"/>')
        L.append("  </circuit>")
        return "\n".join(L)

def project_xml(circuits, main):
    H = ['<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
         '<project source="3.9.0" version="1.0">',
         '  This file is intended to be loaded by Logisim-evolution v3.9.0(https://github.com/logisim-evolution/).',
         '  <lib desc="#Wiring" name="0"/>', '  <lib desc="#Gates" name="1"/>',
         '  <lib desc="#Plexers" name="2"/>', '  <lib desc="#Arithmetic" name="3"/>',
         '  <lib desc="#Memory" name="4"/>', '  <lib desc="#I/O" name="5"/>',
         '  <lib desc="#TTL" name="6"/>', '  <lib desc="#TCL" name="7"/>',
         '  <lib desc="#Base" name="8"/>', '  <lib desc="#BFH-Praktika" name="9"/>',
         '  <lib desc="#Input/Output-Extra" name="10"/>', '  <lib desc="#Soc" name="11"/>',
         f'  <main name="{esc(main)}"/>',
         '  <options>', '    <a name="gateUndefined" val="ignore"/>',
         '    <a name="simlimit" val="1000"/>', '    <a name="simrand" val="0"/>', '  </options>',
         '  <mappings>', '    <tool lib="8" map="Button2" name="Poke Tool"/>',
         '    <tool lib="8" map="Button3" name="Menu Tool"/>',
         '    <tool lib="8" map="Ctrl Button1" name="Menu Tool"/>', '  </mappings>',
         '  <toolbar>', '    <tool lib="8" name="Poke Tool"/>', '    <tool lib="8" name="Edit Tool"/>',
         '    <tool lib="8" name="Wiring Tool"/>', '    <tool lib="8" name="Text Tool"/>', '    <sep/>',
         '    <tool lib="0" name="Pin"/>', '    <tool lib="0" name="Pin">',
         '      <a name="facing" val="west"/>', '      <a name="output" val="true"/>', '    </tool>',
         '    <sep/>', '    <tool lib="1" name="NOT Gate"/>', '    <tool lib="1" name="AND Gate"/>',
         '    <tool lib="1" name="OR Gate"/>', '    <tool lib="1" name="XOR Gate"/>', '    <sep/>',
         '    <tool lib="4" name="D Flip-Flop"/>', '    <tool lib="4" name="Register"/>', '  </toolbar>']
    body = [c.xml() for c in circuits]
    return "\n".join(H + body + ["</project>", ""])

def rom_contents(aw, dw, values):
    vals = list(values) + [0] * ((1 << aw) - len(values))
    # run-length encode trailing zeros as Logisim does ("N*0")
    while vals and vals[-1] == 0: vals.pop()
    toks = [format(v, "x") for v in vals]
    pad = (1 << aw) - len(vals)
    if pad: toks.append(f"{pad}*0")
    lines = [" ".join(toks[i:i + 16]) for i in range(0, len(toks), 16)]
    return f"addr/data: {aw} {dw}\n" + "\n".join(lines) + "\n"
