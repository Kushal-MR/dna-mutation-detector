"""Generate the DNA mutation detector as a Logisim-evolution 3.9.0 project."""
import sys
from circ import Circuit, project_xml, rom_contents
import golden as G

REG = {}            # name -> Circuit (also used for instance geometry)
EVO = {"appearance": "logisim_evolution"}

class Grid:
    def __init__(self, c, x, y=60, colw=360, maxh=1000):
        self.c, self.x, self.y0, self.y, self.colw, self.maxh = c, x, y, y, colw, maxh
    def next(self, h):
        if self.y + h > self.y0 + self.maxh and self.y != self.y0:
            self.x += self.colw; self.y = self.y0
        y = self.y; self.y += h
        return self.x, y
    def newcol(self):
        if self.y != self.y0: self.x += self.colw; self.y = self.y0

# ---------- component helpers (every port goes to a labelled tunnel) ----------
def gate(g, kind, ins, out, label=None):
    x, y = g.next(80 if len(ins) <= 3 else 120)
    assert len(ins) <= 3
    conn = {f"in{i}": s for i, s in enumerate(ins)}; conn["out"] = out
    a = {"inputs": len(ins)} if len(ins) != 2 else {}
    if label: a["label"] = label
    g.c.place(kind + " Gate", (x, y + 40), conn, **a)

def AND(g, ins, out): gate(g, "AND", ins, out)
def OR(g, ins, out): gate(g, "OR", ins, out)
def NOT(g, a, out):
    x, y = g.next(50); g.c.place("NOT Gate", (x, y + 20), {"in": a, "out": out})

def dff(g, label, d, q, nq):
    x, y = g.next(130)
    g.c.place("D Flip-Flop", (x - 50, y + 20), {"D": d, "CLK": "CLK", "Q": q, "nQ": nq},
              label=label, **EVO)

def reg(g, label, width, d, q, en=None, clr="CLR"):
    x, y = g.next(170)
    conn = {"D": d, "Q": q, "CLK": "CLK"}
    if en: conn["EN"] = en
    if clr: conn["CLR"] = clr
    g.c.place("Register", (x - 60, y), conn, width=width, label=label, **EVO)

def cmp(g, width, a, b, out, port="EQ"):
    x, y = g.next(70)
    g.c.place("Comparator", (x, y + 30), {"A": a, "B": b, port: out}, width=width, mode="unsigned")

def add(g, width, a, b, out):
    x, y = g.next(70)
    g.c.place("Adder", (x, y + 30), {"A": a, "B": b, "S": out}, width=width)

def const(g, label, width, value):
    x, y = g.next(40); g.c.const((x - 20, y + 20), label, width, value)

def rom(g, label, aw, dw, values, a, d, caption=False):
    x, y = g.next(60 + 20 * dw + 40 + (20 if caption else 0))
    if caption:   # Logisim does not draw ROM labels, so write the name above the ROM
        y += 20; g.c.comp("Text", (x - 120, y - 8), text=label, font="SansSerif bold 13")
    g.c.place("ROM", (x - 240, y), {"A": a, "D": d}, addrWidth=aw, dataWidth=dw,
              contents=rom_contents(aw, dw, values), label=label, **EVO)

def split(g, comb, width, ends):
    """ends: list of (label, nbits) from bit 0 upward (LSB end on top)."""
    f = len(ends); x, y = g.next(20 * f + 40)
    attrs = {"fanout": f, "incoming": width, "spacing": 2, "appear": "left"}
    b = 0
    for k, (_, n) in enumerate(ends):
        for _ in range(n): attrs[f"bit{b}"] = k; b += 1
    assert b == width
    conn = {"comb": comb}
    conn.update({f"e{k}": lab for k, (lab, _) in enumerate(ends) if lab})
    g.c.place("Splitter", (x - 20, y + 30 + 20 * (f - 1)), conn, **attrs)

def sub(g, name, conn, label):
    c = REG[name]; n = max(sum(1 for p in c.pins if not p[4]), sum(1 for p in c.pins if p[4]))
    x, y = g.next(20 * n + 70)
    g.c.place(name, (x, y + 10), conn, label=label)

def pins(c, ins, outs, x_in=60, x_out=None, y0=60):
    for i, (lab, w) in enumerate(ins): c.pin_in((x_in, y0 + 40 * i), lab, w)
    for j, (lab, w) in enumerate(outs): c.pin_out((x_out, y0 + 40 * j), lab, w)

def texts(c, x, y, lines, left=False):
    for i, s in enumerate(lines):
        if left: c.comp("Text", (x, y + 20 * i), text=s, halign="left")
        else: c.text((x, y + 20 * i), s)

# ============================ blocks ============================
def mod3():
    c = Circuit("Mod3_Counter", REG)
    pins(c, [("READ", 1), ("LOAD", 1), ("CLK", 1)], [("Q1", 1), ("Q0", 1)], x_out=1180)
    g = Grid(c, 360)
    dff(g, "FF1", "D1", "Q1", "Q1_n"); dff(g, "FF0", "D0", "Q0", "Q0_n")
    g.newcol()
    AND(g, ["READ", "Q1_n", "Q0"], "D1")
    AND(g, ["READ", "Q1_n", "Q0_n"], "T0")
    OR(g, ["T0", "LOAD"], "D0")
    texts(c, 600, 360, ["Mod-3 counter (counts the 3 bases of a codon): 00 -> 01 -> 10 -> 00",
                        "Free-running form: D1 = Q1'Q0 , D0 = Q1'Q0'  (state 11 unused -> 00)",
                        "Here: D1 = READ.Q1'.Q0 , D0 = READ.Q1'.Q0' + LOAD",
                        "LOAD (ATG found) puts 01 in: the first base of codon 1 is already in."])

def fsm():
    c = Circuit("Control_FSM", REG)
    pins(c, [("S", 1), ("A", 1), ("E", 1), ("R", 1), ("CLK", 1)],
         [("Q2", 1), ("Q1", 1), ("Q0", 1), ("CLR", 1), ("SEARCH", 1), ("SHIFT", 1),
          ("CLASSIFY", 1), ("LATCH", 1), ("SHOW", 1)], x_out=1720)
    g = Grid(c, 360, maxh=420, colw=400)
    dff(g, "FF2", "D2", "Q2", "Q2_n"); dff(g, "FF1", "D1", "Q1", "Q1_n"); dff(g, "FF0", "D0", "Q0", "Q0_n")
    g.newcol()
    AND(g, ["Q2_n", "Q1_n", "Q0_n"], "CLR")        # IDLE 000
    AND(g, ["Q2_n", "Q1_n", "Q0"], "SEARCH")      # 001
    AND(g, ["Q2_n", "Q1", "Q0_n"], "CLASSIFY")    # READ 010
    AND(g, ["Q2_n", "Q1", "Q0"], "LATCH")        # STOP_FOUND 011
    AND(g, ["Q2", "Q1_n", "Q0_n"], "SHOW")        # REPORT 100
    g.newcol()
    NOT(g, "R", "R_n"); NOT(g, "A", "A_n")
    AND(g, ["SHOW", "R_n"], "T2")
    OR(g, ["LATCH", "T2"], "D2")
    AND(g, ["SEARCH", "A"], "T1")
    OR(g, ["T1", "CLASSIFY"], "D1")
    g.newcol()
    AND(g, ["CLR", "S"], "U0"); AND(g, ["SEARCH", "A_n"], "U1"); AND(g, ["CLASSIFY", "E"], "U2")
    OR(g, ["U0", "U1", "U2"], "D0")
    OR(g, ["SEARCH", "CLASSIFY"], "SHIFT")
    texts(c, 700, 520, [
        "States: IDLE 000, SEARCH 001, READ 010, STOP_FOUND 011, REPORT 100 (101,110,111 -> IDLE)",
        "Inputs: S = Start, A = ATG found, E = end (50 codons or stop), R = Reset",
        "D2 = Q2'Q1Q0 + Q2Q1'Q0'R'          = STOP_FOUND + REPORT.R'",
        "D1 = Q2'Q1'Q0A + Q2'Q1Q0'          = SEARCH.A + READ",
        "D0 = Q2'Q1'Q0'S + Q2'Q1'Q0A' + Q2'Q1Q0'E = IDLE.S + SEARCH.A' + READ.E",
        "Moore outputs: CLR = IDLE, SHIFT = SEARCH + READ, CLASSIFY = READ, LATCH = STOP_FOUND, SHOW = REPORT",
        "Decoders use Q and Q' straight from the flip-flops, so CLR has no glitches."])

def address_counter():
    c = Circuit("Address_Counter", REG)
    pins(c, [("EN", 1), ("CLR", 1), ("CLK", 1)], [("ADDR", 8)], x_out=1000)
    g = Grid(c, 400)
    reg(g, "ADDR", 8, "NEXT", "ADDR", en="EN")
    g.newcol(); const(g, "ONE", 8, 1); add(g, 8, "ADDR", "ONE", "NEXT")
    texts(c, 420, 300, ["8-bit address counter: ADDR <- ADDR + 1 on every clock with EN = SHIFT",
                        "CLR (IDLE state) holds it at 0, so reading starts at base 0."])

def triplet_register():
    c = Circuit("Triplet_Register", REG)
    pins(c, [("BASE", 2), ("EN", 1), ("CLR", 1), ("CLK", 1)], [("TRIPLET", 6)], x_out=1100)
    g = Grid(c, 400, maxh=520)
    reg(g, "NEWEST", 2, "BASE", "B3", en="EN")
    reg(g, "MIDDLE", 2, "B3", "B2", en="EN")
    reg(g, "OLDEST", 2, "B2", "B1", en="EN")
    g.newcol(); split(g, "TRIPLET", 6, [("B3", 2), ("B2", 2), ("B1", 2)])
    texts(c, 640, 440, ["3-stage, 2-bit shift register (A=00 C=01 G=10 T=11).",
                        "Each SHIFT: OLDEST <- MIDDLE <- NEWEST <- BASE.",
                        "TRIPLET = B1 B2 B3, first base in the top 2 bits (ROM address order)."])

def atg_detector():
    c = Circuit("ATG_Detector", REG)
    pins(c, [("TRIPLET", 6)], [("ATG", 1)], x_out=760)
    g = Grid(c, 360)
    const(g, "ATG_CODE", 6, 0x0E); cmp(g, 6, "TRIPLET", "ATG_CODE", "ATG")
    texts(c, 380, 220, ["ATG = 00 11 10 = 001110 (0x0E): 6-bit equality comparator"])

def triplet_counter():
    c = Circuit("Triplet_Counter", REG)
    pins(c, [("INC", 1), ("CLR", 1), ("CLK", 1)], [("N", 6)], x_out=1000)
    g = Grid(c, 400)
    reg(g, "N", 6, "NEXT", "N", en="INC")
    g.newcol(); const(g, "ONE", 6, 1); add(g, 6, "N", "ONE", "NEXT")
    texts(c, 420, 300, ["Codon number N (1..50): +1 when the third base of a codon is shifted in",
                        "(INC = READ while the mod-3 counter is at 10)."])

def classifier():
    c = Circuit("Classifier", REG)
    pins(c, [("REF", 6), ("PAT", 6)], [("CLASS", 2), ("NS", 1)], x_out=2100)
    g = Grid(c, 420, maxh=600)
    aa = [0] * 64
    for cod, a in G.CODE.items():
        idx = sum(G.BASES.index(ch) << (4 - 2 * i) for i, ch in enumerate(cod))
        aa[idx] = G.aa_code(a)
    rom(g, "CODE_REF", 6, 5, aa, "REF", "REF_AA")
    rom(g, "CODE_PAT", 6, 5, aa, "PAT", "PAT_AA")
    g.newcol()
    const(g, "STOP", 5, 31)
    cmp(g, 6, "REF", "PAT", "CE"); cmp(g, 5, "REF_AA", "PAT_AA", "AE")
    cmp(g, 5, "PAT_AA", "STOP", "PS"); cmp(g, 5, "REF_AA", "STOP", "RS")
    g.newcol()
    NOT(g, "CE", "CE_n"); NOT(g, "AE", "AE_n"); NOT(g, "RS", "RS_n")
    AND(g, ["CE_n", "AE_n"], "C1")
    AND(g, ["PS", "RS_n"], "T")
    OR(g, ["AE", "T"], "U")
    AND(g, ["CE_n", "U"], "C0")
    g.newcol()
    split(g, "CLASS", 2, [("C0", 1), ("C1", 1)])
    AND(g, ["C1", "C0"], "NS")
    texts(c, 460, 720, [
        "Genetic-code ROM: 64 x 5, address = codon (6 bits), data = amino acid 0..19 (alphabetical), STOP = 11111",
        "CE = codons equal, AE = amino acids equal, PS = patient codon is STOP, RS = reference codon is STOP",
        "C1 = CE'.AE'      C0 = CE'.(AE + PS.RS')",
        "CLASS: 00 NORMAL, 01 SILENT, 10 MISSENSE, 11 NONSENSE.   NS = C1.C0"])
    return aa

def strobe_logic():
    c = Circuit("Strobe_Logic", REG)
    pins(c, [("SEARCH", 1), ("READ", 1), ("ATG", 1), ("Q1", 1), ("Q0", 1), ("N", 6), ("TERM1", 1), ("TERM2", 1)],
         [("LOAD", 1), ("INC", 1), ("REC", 1), ("E", 1)], x_out=1500)
    g = Grid(c, 400, maxh=420)
    NOT(g, "Q1", "Q1_n"); NOT(g, "Q0", "Q0_n")
    AND(g, ["SEARCH", "ATG"], "LOAD")
    AND(g, ["READ", "Q1", "Q0_n"], "INC")
    AND(g, ["READ", "Q1_n", "Q0_n"], "REC")
    g.newcol()
    const(g, "FIFTY", 6, 50); cmp(g, 6, "N", "FIFTY", "LAST")
    AND(g, ["TERM1", "TERM2"], "BOTH_STOPPED")
    OR(g, ["LAST", "BOTH_STOPPED"], "END")
    AND(g, ["REC", "END"], "E")
    texts(c, 420, 520, ["LOAD = SEARCH.ATG (load mod-3 with 01)     INC = READ.Q1.Q0' (3rd base coming in)",
                        "REC = READ.Q1'.Q0' (a whole codon is in the registers: classify and record it)",
                        "E = REC.(N = 50 + TERM1.TERM2): end after codon 50, or once BOTH copies have hit a premature STOP",
                        "(TERMk = copy k has stopped, now or earlier; a copy that stops early no longer blocks the other)"])

def recorder():
    c = Circuit("Mutation_Recorder", REG)
    pins(c, [("CLASS", 2), ("NS", 1), ("N", 6), ("REC", 1), ("CLR", 1), ("CLK", 1)],
         [("FIRST", 6), ("COUNT", 6), ("WORST", 2), ("HARM", 1), ("DONE", 1), ("TERM", 1)], x_out=1900)
    g = Grid(c, 400, maxh=600)
    split(g, "CLASS", 2, [("C0", 1), ("C1", 1)])
    NOT(g, "DONE", "ACTIVE")
    AND(g, ["REC", "ACTIVE"], "RECA")
    OR(g, ["C1", "C0"], "CHANGED")
    AND(g, ["RECA", "CHANGED"], "COUNT_EN")
    const(g, "ZERO", 6, 0); cmp(g, 6, "COUNT", "ZERO", "NONE_YET")
    AND(g, ["COUNT_EN", "NONE_YET"], "FIRST_EN")
    g.newcol()
    const(g, "ONE", 6, 1); add(g, 6, "COUNT", "ONE", "COUNT_NEXT")
    cmp(g, 2, "CLASS", "WORST", "WORSE", port="GT")
    AND(g, ["RECA", "WORSE"], "WORST_EN")
    split(g, "WORST", 2, [(None, 1), ("HARM", 1)])
    AND(g, ["RECA", "NS"], "DONE_EN")
    const(g, "ONE1", 1, 1)
    OR(g, ["DONE", "NS"], "TERM")
    g.newcol()
    reg(g, "COUNT", 6, "COUNT_NEXT", "COUNT", en="COUNT_EN")
    reg(g, "FIRST", 6, "N", "FIRST", en="FIRST_EN")
    reg(g, "WORST", 2, "CLASS", "WORST", en="WORST_EN")
    reg(g, "DONE", 1, "ONE1", "DONE", en="DONE_EN")
    texts(c, 420, 700, ["RECA = REC.DONE': this copy records only until its own first premature STOP",
                        "COUNT +1 for every changed codon (class not 00)",
                        "FIRST <- N at the first changed codon (while COUNT = 0)",
                        "WORST <- CLASS when CLASS > WORST (00 < 01 < 10 < 11)",
                        "DONE <- 1 at this copy's first NONSENSE codon (the ribosome would stop here)",
                        "HARM = WORST bit 1 (missense or nonsense).  TERM = DONE + NS goes to the strobe logic"])

def class_leds():
    c = Circuit("Class_Decoder", REG)
    pins(c, [("WORST", 2)], [("SILENT", 1), ("MISSENSE", 1), ("NONSENSE", 1)], x_out=980)
    g = Grid(c, 400, maxh=400)
    split(g, "WORST", 2, [("W0", 1), ("W1", 1)])
    NOT(g, "W1", "W1_n"); NOT(g, "W0", "W0_n")
    g.newcol()
    AND(g, ["W1_n", "W0"], "SILENT"); AND(g, ["W1", "W0_n"], "MISSENSE"); AND(g, ["W1", "W0"], "NONSENSE")
    texts(c, 420, 320, ["2-to-4 decode of the worst class for the result LEDs (00 NORMAL lights nothing)"])

def genotype():
    c = Circuit("Genotype_Decoder", REG)
    pins(c, [("HARM1", 1), ("HARM2", 1), ("SHOW", 1)], [("NORMAL", 1), ("CARRIER", 1), ("AFFECTED", 1)],
         x_out=1200)
    g = Grid(c, 400, maxh=300)
    NOT(g, "HARM1", "H1_n"); NOT(g, "HARM2", "H2_n")
    AND(g, ["H1_n", "H2_n", "SHOW"], "NORMAL")
    AND(g, ["HARM1", "HARM2", "SHOW"], "AFFECTED")
    g.newcol()
    AND(g, ["HARM1", "H2_n", "SHOW"], "X1"); AND(g, ["H1_n", "HARM2", "SHOW"], "X2")
    OR(g, ["X1", "X2"], "CARRIER")
    texts(c, 420, 400, ["NORMAL = H1'.H2'   CARRIER = H1 XOR H2   AFFECTED = H1.H2   (all shown only in REPORT)"])

def to_decimal():
    c = Circuit("To_Decimal", REG)
    pins(c, [("BIN", 6)], [("TENS", 4), ("ONES", 4)], x_out=1000)
    g = Grid(c, 460)
    rom(g, "BCD", 6, 8, [((v // 10) << 4) | (v % 10) for v in range(64)], "BIN", "BCD")
    g.newcol(); split(g, "BCD", 8, [("ONES", 4), ("TENS", 4)])
    texts(c, 420, 340, ["64 x 8 ROM: binary 0..63 -> two BCD digits for the displays"])

# ============================ top level ============================
def dna_rom_values(seq):
    return [G.BASES.index(ch) for ch in seq]

def heading(c, x, y, s, size=18, left=False, bold=True):
    a = {"text": s, "font": f"SansSerif {'bold' if bold else 'plain'} {size}"}
    if left: a["halign"] = "left"
    c.comp("Text", (x, y), **a)

# Short patient names (fit the front panel).  Same order as PATIENTS below.
SHORT = ["Healthy", "Silent change, 1 copy", "Sickle cell trait (AS)", "Sickle cell disease (SS)",
         "Beta-thal trait, 1 copy", "Beta-thal major, 2 copies", "Sickle / beta-thal", "HbE / beta-thal"]

# Inputs and outputs of the detector chip, top to bottom: (label on the chip, net inside the core, width)
CORE_IN = [("CLK", "CLK", 1), ("START", "S", 1), ("RESET", "R", 1), ("PATIENT", "PATIENT", 3)]
CORE_OUT = [("PAT_NO", "PAT4", 4), ("CODON_T", "N_T", 4), ("CODON_O", "N_O", 4),
            ("IDLE", "CLR", 1), ("SEARCH", "SEARCH", 1), ("READ", "READ", 1), ("STOP_FOUND", "STOP_FOUND", 1),
            ("REPORT", "SHOW", 1)]
for _k in "12":
    CORE_OUT += [(f"FIRST{_k}_T", f"FIRST{_k}_T", 4), (f"FIRST{_k}_O", f"FIRST{_k}_O", 4),
                 (f"COUNT{_k}_T", f"COUNT{_k}_T", 4), (f"COUNT{_k}_O", f"COUNT{_k}_O", 4),
                 (f"SILENT{_k}", "SIL" + _k, 1), (f"MISSENSE{_k}", "MIS" + _k, 1), (f"NONSENSE{_k}", "NON" + _k, 1),
                 (f"STOPPED{_k}", "DONE" + _k, 1), (f"HARMFUL{_k}", "HARM" + _k, 1)]
CORE_OUT += [("NORMAL", "NORMAL", 1), ("CARRIER", "CARRIER", 1), ("AFFECTED", "AFFECTED", 1)]

def core(ref, patients):
    """All the logic, laid out as five stages from left to right."""
    c = Circuit("Detector_Core", REG)
    c.tunnel_font = "SansSerif plain 10"
    heading(c, 40, 24, "INSIDE THE DETECTOR:  data flows left to right, stage 1 -> 2 -> 3 -> 4 -> 5."
            "   Wires with the same name (tunnels) are connected.", 16, left=True)
    # ---------- inputs from the front panel
    heading(c, 40, 170, "INPUTS", 14, left=True)
    for i, (lab, net, w) in enumerate(CORE_IN):
        c.pin_in((140, 210 + 40 * i), lab, w, net=net)
    def stage(x, title, lines):
        heading(c, x - 330, 70, title, 16, left=True)
        texts(c, x - 330, 95, lines, left=True)
    COLW = 480
    g = Grid(c, 600, y=190, colw=COLW, maxh=1150)
    # ---------- 1. DNA memories
    stage(g.x, "1  READ THE DNA", ["ROMs hold the DNA, one base per address", "(A=00, C=01, G=10, T=11).",
                                   "Address counter: next base every clock."])
    rom(g, "Reference DNA (healthy)", 8, 2, dna_rom_values(ref), "ADDR", "BASE_REF", caption=True)
    for k in (1, 2):
        vals = []
        for (_, c1, c2) in patients:
            seq = dna_rom_values(c1 if k == 1 else c2); vals += seq + [0] * (256 - len(seq))
        rom(g, f"Patient DNA, copy {k}  (8 patients)", 11, 2, vals, "ADDR_P", f"BASE_{k}", caption=True)
    sub(g, "Address_Counter", {"EN": "SHIFT", "CLR": "CLR", "CLK": "CLK", "ADDR": "ADDR"}, "Address counter")
    split(g, "ADDR_P", 11, [("ADDR", 8), ("PATIENT", 3)])
    # ---------- 2. codon framing
    g.newcol()
    stage(g.x, "2  MAKE CODONS", ["Shift registers keep the last 3 bases.", "ATG detector finds the start codon.",
                                 "Mod-3 counter + codon number N."])
    for tag, base in (("REF", "BASE_REF"), ("1", "BASE_1"), ("2", "BASE_2")):
        sub(g, "Triplet_Register", {"BASE": base, "EN": "SHIFT", "CLR": "CLR", "CLK": "CLK",
                                    "TRIPLET": "TRIP_" + tag}, "Triplet " + tag)
    sub(g, "ATG_Detector", {"TRIPLET": "TRIP_REF", "ATG": "ATG"}, "ATG detector")
    sub(g, "Mod3_Counter", {"READ": "READ", "LOAD": "LOAD", "CLK": "CLK", "Q1": "M1", "Q0": "M0"}, "Mod-3 counter")
    sub(g, "Triplet_Counter", {"INC": "INC", "CLR": "CLR", "CLK": "CLK", "N": "N"}, "Codon counter N")
    # ---------- 3. control
    g.newcol()
    stage(g.x, "3  CONTROL (FSM)", ["IDLE > SEARCH > READ > STOP FOUND > REPORT", "Strobe logic: when to record a codon",
                                    "and when to stop reading."])
    sub(g, "Control_FSM", {"S": "S", "A": "ATG", "E": "E", "R": "R", "CLK": "CLK", "Q2": "ST2", "Q1": "ST1",
                           "Q0": "ST0", "CLR": "CLR", "SEARCH": "SEARCH", "SHIFT": "SHIFT",
                           "CLASSIFY": "READ", "LATCH": "STOP_FOUND", "SHOW": "SHOW"}, "Control FSM")
    sub(g, "Strobe_Logic", {"SEARCH": "SEARCH", "READ": "READ", "ATG": "ATG", "Q1": "M1", "Q0": "M0", "N": "N",
                            "TERM1": "TERM1", "TERM2": "TERM2", "LOAD": "LOAD", "INC": "INC", "REC": "REC", "E": "E"},
        "Strobe logic")
    # ---------- 4. classify and record
    g.newcol()
    stage(g.x, "4  COMPARE AND RECORD", ["Classifier: same codon? same amino acid?", "-> normal/silent/missense/nonsense.",
                                         "Recorder: first change, count, worst."])
    for k in "12":
        sub(g, "Classifier", {"REF": "TRIP_REF", "PAT": "TRIP_" + k, "CLASS": "CLASS" + k, "NS": "NS" + k},
            "Classifier copy " + k)
    for k in "12":
        sub(g, "Mutation_Recorder", {"CLASS": "CLASS" + k, "NS": "NS" + k, "N": "N", "REC": "REC", "CLR": "CLR",
                                     "CLK": "CLK", "FIRST": "FIRST" + k, "COUNT": "COUNT" + k, "WORST": "WORST" + k,
                                     "HARM": "HARM" + k, "DONE": "DONE" + k, "TERM": "TERM" + k}, "Recorder copy " + k)
    # ---------- 5. decide and display
    g.newcol()
    stage(g.x, "5  DECIDE AND DISPLAY", ["Harmful copies: 0 NORMAL, 1 CARRIER,", "2 AFFECTED.",
                                         "ROMs turn binary into 2 decimal digits."])
    sub(g, "Genotype_Decoder", {"HARM1": "HARM1", "HARM2": "HARM2", "SHOW": "SHOW", "NORMAL": "NORMAL",
                                "CARRIER": "CARRIER", "AFFECTED": "AFFECTED"}, "Genotype decoder")
    for k in "12":
        sub(g, "Class_Decoder", {"WORST": "WORST" + k, "SILENT": "SIL" + k, "MISSENSE": "MIS" + k,
                                 "NONSENSE": "NON" + k}, "Class LEDs copy " + k)
    for src in ("N", "FIRST1", "COUNT1", "FIRST2", "COUNT2"):
        sub(g, "To_Decimal", {"BIN": src, "TENS": src + "_T", "ONES": src + "_O"}, src + " to decimal")
    split(g, "PAT4", 4, [("PATIENT", 3), ("ZERO1", 1)])
    const(g, "ZERO1", 1, 0)
    # ---------- outputs to the front panel
    xo = g.x + 380
    heading(c, xo - 60, 70, "OUTPUTS", 14, left=True)
    texts(c, xo - 60, 95, ["to the result panel"], left=True)
    for j, (lab, net, w) in enumerate(CORE_OUT):
        c.pin_out((xo, 130 + 30 * j), lab, w, net=net)
    return c

def top(ref, patients):
    """Front panel: controls -> one detector chip -> result panel.  Fits on one screen."""
    core(ref, patients)
    c = Circuit("DNA_Detector", REG)
    c.freq = "64.0"       # Auto-Tick speed: about 5 s per patient
    c.tunnel_font = "SansSerif plain 10"
    heading(c, 700, 30, "DNA MUTATION DETECTOR", 26)
    heading(c, 700, 60, "Sickle cell disease and beta-thalassaemia  (HBB gene, first 50 codons)", 14, bold=False)
    # ---------- controls, wired straight into the chip
    heading(c, 40, 110, "CONTROLS", 16, left=True)
    CX, CY = 660, 160                     # chip: right edge, first port row
    ctl = [150, 200, 250, 310]
    c.comp("Clock", (140, ctl[0]), label="CLK")
    c.comp("Button", (140, ctl[1]), label="Start")
    c.comp("Button", (140, ctl[2]), label="Reset")
    c.comp("Pin", (140, ctl[3]), label="PATIENT", facing="east", width=3)
    for k, y in enumerate(ctl):
        yp = CY + 20 * k; xj = 300 + 20 * k
        if y == yp: c.wire((140, y), (CX - 220, yp))
        else: c.wire((140, y), (xj, y), (xj, yp), (CX - 220, yp))
    pd = c.place("Detector_Core", (CX, CY), {lab: lab for lab, _, _ in CORE_OUT}, label="DNA detector chip")
    texts(c, CX - 110, CY + 20 * len(CORE_OUT) + 30, ["To see inside: right-click", "the chip > View Detector_Core"])
    # ---------- patient list + how to demo
    y = 360
    heading(c, 40, y, "PATIENT  (click its bits: binary 011 = 3)", 14, left=True)
    texts(c, 50, y + 25, [f"{i}   {n}" for i, n in enumerate(SHORT)], left=True)
    y += 210
    heading(c, 40, y, "HOW TO DEMO", 16, left=True)
    texts(c, 40, y + 25, ["1.  Once: Simulate > Auto-Tick Frequency > 64 Hz,",
                          "     then Ctrl+K to start the clock.",
                          "2.  Hand tool: set PATIENT (click its bits).",
                          "3.  Click Start. Watch the codon count rise.",
                          "4.  REPORT lights (5 s): read the VERDICT.",
                          "5.  Next patient: click Reset, go to step 2."], left=True)
    # ---------- result panel
    PX = 790
    heading(c, PX + 220, 110, "RESULT PANEL", 20)
    def digits(x, y, caption, ts):
        c.text((x + 20 * (len(ts) - 1), y - 75), caption)
        for j, t in enumerate(ts):
            dx = x + 40 * j
            c.comp("Hex Digit Display", (dx, y))
            L = 20 + 30 * (j % 2)
            c.wire((dx, y), (dx, y + L)); c.tunnel((dx, y + L), t, 4, "north")
    def led(x, y, name, t, color=None, below=False):
        a = {"color": color} if color else {}
        c.comp("LED", (x, y), **a)
        # caption as plain text: Logisim renames LED labels with spaces and refuses duplicates
        c.comp("Text", (x + 26, y + 5), text=name, font="SansSerif bold 13", halign="left")
        if below: c.wire((x, y), (x, y + 20)); c.tunnel((x, y + 20), t, 1, "north")
        else: c.wire((x - 20, y), (x, y)); c.tunnel((x - 20, y), t, 1, "east")
    LX = PX + 310
    digits(PX + 20, 230, "Patient", ["PAT_NO"])
    digits(PX + 150, 230, "Codon reached", ["CODON_T", "CODON_O"])
    for i, (nm, t) in enumerate([("IDLE", "IDLE"), ("SEARCH for ATG", "SEARCH"), ("READ codons", "READ"),
                                 ("STOP FOUND", "STOP_FOUND"), ("REPORT (done)", "REPORT")]):
        led(LX, 140 + 28 * i, nm, t, "#ffcc00")
    for k, row in (("1", 0), ("2", 1)):
        y = 450 + 215 * row
        heading(c, PX - 10, y - 125, f"GENE COPY {k}", 15, left=True)
        digits(PX + 20, y, "First change", [f"FIRST{k}_T", f"FIRST{k}_O"])
        digits(PX + 150, y, "Changes", [f"COUNT{k}_T", f"COUNT{k}_O"])
        for i, (nm, t) in enumerate([("Silent", "SILENT"), ("Missense", "MISSENSE"), ("Nonsense", "NONSENSE"),
                                     ("Stopped early", "STOPPED"), ("HARMFUL", "HARMFUL")]):
            led(LX, y - 100 + 28 * i, nm, t + k, "#ff8800" if i < 3 else "#ff0000" if i == 4 else None)
    heading(c, PX + 220, 775, "VERDICT", 18)
    for i, (nm, col) in enumerate([("NORMAL", "#00cc00"), ("CARRIER", "#ffaa00"), ("AFFECTED", "#ff0000")]):
        led(PX + 40 + 150 * i, 805, nm, nm, col, below=True)
    texts(c, PX + 220, 870, ["Harmful change = missense or nonsense.",
                             "NORMAL: 0 harmful copies   CARRIER: 1   AFFECTED: 2",
                             "Codon numbers (1-50) count from the ATG start codon."])
    return c

PATIENTS = [
    ("Healthy (AA)", lambda h: (h, h)),
    ("Silent change GAG>GAA, codon 6, one copy", lambda h: (G.mutate(h, 6, 2, "A"), h)),
    ("Sickle trait (AS): GAG>GTG, codon 6, one copy", lambda h: (G.mutate(h, 6, 1, "T"), h)),
    ("Sickle cell disease (SS): GTG in both copies", lambda h: (G.mutate(h, 6, 1, "T"), G.mutate(h, 6, 1, "T"))),
    ("Beta-thal trait: TGG>TAG, codon 15, one copy", lambda h: (G.mutate(h, 15, 1, "A"), h)),
    ("Beta-thal major: TAG at codon 15, both copies", lambda h: (G.mutate(h, 15, 1, "A"), G.mutate(h, 15, 1, "A"))),
    ("Sickle/beta-thal: HbS copy 1, codon 15 TAG copy 2", lambda h: (G.mutate(h, 6, 1, "T"), G.mutate(h, 15, 1, "A"))),
    ("HbE/beta-thal: TAG codon 15 copy 1, HbE codon 26 copy 2",
     lambda h: (G.mutate(h, 15, 1, "A"), G.mutate(h, 26, 0, "A"))),
]
PATIENT_KEYS = ["healthy", "silent_one_copy", "sickle_carrier", "sickle_affected", "beta_thal_carrier",
                "beta_thal_affected", "sickle_beta_thal", "hbe_beta_thal"]

def build(ref=None, patients=None):
    REG.clear()
    h = G.HEALTHY
    ref = ref or h
    patients = patients or [(n, *f(h)) for n, f in PATIENTS]
    mod3(); fsm(); address_counter(); triplet_register(); atg_detector(); triplet_counter()
    classifier(); strobe_logic(); recorder(); class_leds(); genotype(); to_decimal()
    top(ref, patients)
    order = ["DNA_Detector", "Detector_Core", "Control_FSM", "Mod3_Counter", "Address_Counter", "Triplet_Register",
             "ATG_Detector", "Triplet_Counter", "Strobe_Logic", "Classifier", "Mutation_Recorder",
             "Class_Decoder", "Genotype_Decoder", "To_Decimal"]
    return project_xml([REG[n] for n in order], "DNA_Detector")

if __name__ == "__main__":
    out = sys.argv[1]
    open(out, "w").write(build())
    print("written", out)
