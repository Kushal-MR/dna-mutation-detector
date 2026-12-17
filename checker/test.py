import sys, os, itertools
import sim, golden as G
path = sys.argv[1]
defs, main = sim.load(path)

def spec_next(s, S, A, E, R):
    if s == 0: return 1 if S else 0
    if s == 1: return 2 if A else 1
    if s == 2: return 3 if E else 2
    if s == 3: return 4
    if s == 4: return 0 if R else 4
    return 0
# ---------- FSM: 8 states x 16 input combinations = 128
nl = sim.Netlist(defs, "Control_FSM"); assert not nl.errors, nl.errors
sm = sim.Sim(nl); ffs = {l: sm.ff(l)[0] for l in ("FF2", "FF1", "FF0")}
fails = 0
for s in range(8):
    for S, A, E, R in itertools.product((0, 1), repeat=4):
        for k, l in enumerate(("FF2", "FF1", "FF0")): sm.state[ffs[l]] = (s >> (2 - k)) & 1
        for l, v in zip("SAER", (S, A, E, R)): sm.inputs[l] = v
        sm.settle()
        outs = {o: sm.out(o) for o in ("CLR", "SEARCH", "SHIFT", "CLASSIFY", "LATCH", "SHOW")}
        exp = {"CLR": s == 0, "SEARCH": s == 1, "SHIFT": s in (1, 2), "CLASSIFY": s == 2, "LATCH": s == 3, "SHOW": s == 4}
        sm.tick()
        ns = sm.out("Q2") * 4 + sm.out("Q1") * 2 + sm.out("Q0")
        if ns != spec_next(s, S, A, E, R) or any(outs[k] != int(v) for k, v in exp.items()): fails += 1
print("FSM cases: 128, failures:", fails)

# ---------- Classifier: 64 x 64 = 4096
nl = sim.Netlist(defs, "Classifier"); assert not nl.errors
sm = sim.Sim(nl); fails = 0
cod = ["".join(t) for t in itertools.product(G.BASES, repeat=3)]
for r in range(64):
    for p in range(64):
        sm.inputs["REF"] = r; sm.inputs["PAT"] = p; sm.settle()
        e = G.classify(cod[r], cod[p])
        if sm.out("CLASS") != e or sm.out("NS") != int(e == 3): fails += 1
print("Classifier cases: 4096, failures:", fails)

# ---------- Mod-3 counter sequence
nl = sim.Netlist(defs, "Mod3_Counter"); sm = sim.Sim(nl)
sm.set("LOAD", 1); sm.tick(); sm.set("LOAD", 0); sm.set("READ", 1)
seq = []
for _ in range(6): seq.append(sm.out("Q1") * 2 + sm.out("Q0")); sm.tick()
print("Mod-3 after LOAD then READ:", seq)

# ---------- full detector
nl = sim.Netlist(defs, main); assert not nl.errors, nl.errors
# The logic lives in the Detector_Core sub-circuit; read a signal on the front panel if it is there, else inside the chip.
_core = [i for i, comp in enumerate(defs[main].comps) if comp[0] == "Detector_Core"]
CORE_PATH = (_core[0],) if _core else ()
_read = sim.Sim.read
def _read_any(self, label, path=None):
    if path is not None or ((), label) in self.nl.named: return _read(self, label, path or ())
    return _read(self, label, CORE_PATH)
sim.Sim.read = _read_any
print("Top level: primitives", len(nl.prims), "errors", len(nl.errors), "lint", len(nl.lintmsgs))
ROM_REF = [i for i, p in enumerate(nl.prims) if p[0] == "ROM" and len(p[1]) == 256]
ROM_PAT = [i for i, p in enumerate(nl.prims) if p[0] == "ROM" and len(p[1]) == 2048]
assert len(ROM_REF) == 1 and len(ROM_PAT) == 2

def load_slot(slot, c1, c2, ref=G.HEALTHY):
    t, x, ins, outs, path = nl.prims[ROM_REF[0]]
    nl.prims[ROM_REF[0]] = (t, [G.BASES.index(ch) for ch in ref] + [0] * (256 - len(ref)), ins, outs, path)
    for i, seq in zip(ROM_PAT, (c1, c2)):
        t, x, ins, outs, path = nl.prims[i]
        x = list(x); x[256 * slot:256 * slot + 256] = [G.BASES.index(ch) for ch in seq] + [0] * (256 - len(seq))
        nl.prims[i] = (t, x, ins, outs, path)

def run(slot, trace=False):
    s = sim.Sim(nl)
    s.set("PATIENT", slot)
    s.set("Start", 1); s.tick(); s.set("Start", 0)
    clocks = 1; tr = []
    while not s.read("SHOW"):
        if trace: tr.append({k: s.read(k) for k in ("ST2", "ST1", "ST0", "ADDR", "M1", "M0", "N", "REC", "E")})
        s.tick(); clocks += 1
        assert clocks < 400
    r = dict(clocks=clocks, trace=tr)
    for k in "12":
        r["first" + k] = s.read("FIRST" + k); r["count" + k] = s.read("COUNT" + k); r["worst" + k] = s.read("WORST" + k)
        r["done" + k] = s.read("DONE" + k)
        r["leds" + k] = (s.read("SIL" + k), s.read("MIS" + k), s.read("NON" + k))
    r["geno"] = [n for n in ("NORMAL", "CARRIER", "AFFECTED") if s.read(n)]
    r["N"] = s.read("N"); r["pat"] = s.read("PAT4")
    r["disp"] = {k: s.read(k + "_T") * 10 + s.read(k + "_O") for k in ("N", "FIRST1", "COUNT1", "FIRST2", "COUNT2")}
    s.set("Reset", 1); s.tick(); s.set("Reset", 0)
    r["after_reset"] = (s.read("ST2"), s.read("ST1"), s.read("ST0"), s.read("ADDR"), s.read("N"), s.read("COUNT1"),
                        s.read("DONE1"), s.read("DONE2"))
    return r

def expect(c1, c2):
    """Golden for the whole machine: each copy is read up to and including its own first premature STOP;
    the machine stops after codon 50 or when both copies have stopped."""
    rc = G.codons(G.HEALTHY); res = {}; stops = []
    for k, cc in (("1", G.codons(c1)), ("2", G.codons(c2))):
        f = c = w = 0; st = None
        for n in range(1, 51):
            cl = G.classify(rc[n - 1], cc[n - 1])
            if cl:
                f = f or n; c += 1; w = max(w, cl)
            if cl == 3: st = n; break
        res[k] = [f, c, w]; stops.append(st)
    last = max(stops) if all(stops) else 50
    h1, h2 = res["1"][2] >= 2, res["2"][2] >= 2
    geno = "AFFECTED" if h1 and h2 else "CARRIER" if h1 or h2 else "NORMAL"
    return dict(clocks=3 * last + 18, res=res, geno=geno, last=last, done=[int(bool(x)) for x in stops])

def check(slot, c1, c2):
    r = run(slot); e = expect(c1, c2)
    leds_ok = all(r["leds" + k] == tuple(int(e["res"][k][2] == v) for v in (1, 2, 3)) for k in "12")
    ok = (r["clocks"] == e["clocks"] and r["geno"] == [e["geno"]] and r["N"] == e["last"] and
          [r["first1"], r["count1"], r["worst1"]] == e["res"]["1"] and
          [r["first2"], r["count2"], r["worst2"]] == e["res"]["2"] and
          [r["done1"], r["done2"]] == e["done"] and leds_ok and r["pat"] == slot and
          r["disp"] == {"N": r["N"], "FIRST1": r["first1"], "COUNT1": r["count1"], "FIRST2": r["first2"], "COUNT2": r["count2"]}
          and r["after_reset"] == (0,) * 8)
    return ok, r, e

if __name__ == "__main__":
    import build, random, json
    h = G.HEALTHY
    results = []
    for slot, (name, f) in enumerate(build.PATIENTS):
        ok, r, e = check(slot, *f(h))
        results.append(dict(slot=slot, name=name, ok=ok, clocks=r["clocks"], N=r["N"],
                            copy1=[r["first1"], r["count1"], G.NAMES[r["worst1"]]],
                            copy2=[r["first2"], r["count2"], G.NAMES[r["worst2"]]], geno=r["geno"]))
        print(f"{slot} {name[:46]:46s} ok={ok} clocks={r['clocks']} N={r['N']} copy1={r['first1'],r['count1'],G.NAMES[r['worst1']]} "
              f"copy2={r['first2'],r['count2'],G.NAMES[r['worst2']]} -> {r['geno']}")
    json.dump(results, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "patients.json"), "w"), indent=1)
    if "--all" in sys.argv:
        from collections import Counter
        cnt = Counter(); bad = 0; clk = Counter()
        for t in range(1, 51):
            for p in range(3):
                for base in G.BASES:
                    if G.codons(h)[t - 1][p] == base: continue
                    m = G.mutate(h, t, p, base)
                    load_slot(0, m, h)
                    ok, r, e = check(0, m, h)
                    bad += not ok; cnt[G.NAMES[r["worst1"]]] += 1
        print("450 single-base changes (copy 1, copy 2 healthy):", dict(cnt), "mismatches vs reference model:", bad)
        rnd = random.Random(2026); bad = 0; gc = Counter(); n = int(dict(a.split("=") for a in sys.argv if "=" in a).get("pairs", 1000))
        def rand_copy():
            seq = h
            for _ in range(rnd.choice([0, 0, 1, 1, 1, 2, 3])):
                t = rnd.randint(1, 50); p = rnd.randint(0, 2)
                seq = G.mutate(seq, t, p, rnd.choice([b for b in G.BASES if b != G.codons(seq)[t - 1][p]]))
            return seq
        for _ in range(n):
            c1, c2 = rand_copy(), rand_copy()
            load_slot(0, c1, c2)
            ok, r, e = check(0, c1, c2)
            bad += not ok; gc[e["geno"]] += 1
        print(f"{n} random two-copy genotypes (0-3 changes per copy):", dict(gc), "mismatches:", bad)
