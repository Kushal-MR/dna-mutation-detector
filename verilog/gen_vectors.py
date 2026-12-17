"""Write ROM images, the genetic-code table and test vectors for the Verilog testbenches
from the same golden model (golden.py) that checks the Logisim file."""
import sys, os, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "checker"))
import golden as G, build
h = G.HEALTHY
def codes(seq): return [G.BASES.index(c) for c in seq]
open("ref.hex", "w").write("\n".join(format(v, "x") for v in codes(h) + [0] * (256 - len(h))) + "\n")
pats = [(n, *f(h)) for n, f in build.PATIENTS]
for k in (1, 2):
    vals = []
    for p in pats: s = codes(p[k]); vals += s + [0] * (256 - len(s))
    open(f"copy{k}.hex", "w").write("\n".join(format(v, "x") for v in vals) + "\n")
L = []
for cod, a in sorted(G.CODE.items(), key=lambda t: sum(G.BASES.index(ch) << (4 - 2 * i) for i, ch in enumerate(t[0]))):
    idx = sum(G.BASES.index(ch) << (4 - 2 * i) for i, ch in enumerate(cod))
    L.append(f"            6'b{idx:06b}: aa = 5'd{G.aa_code(a)};   // {cod} -> {'STOP' if a == '*' else a}")
open("genetic_code.vh", "w").write("\n".join(L) + "\n")

def expect(c1, c2):
    rc = G.codons(h); res = []; stops = []
    for cc in (G.codons(c1), G.codons(c2)):
        f = c = w = 0; st = None
        for n in range(1, 51):
            cl = G.classify(rc[n - 1], cc[n - 1])
            if cl: f = f or n; c += 1; w = max(w, cl)
            if cl == 3: st = n; break
        res.append((f, c, w)); stops.append(st)
    last = max(stops) if all(stops) else 50
    h1, h2 = res[0][2] >= 2, res[1][2] >= 2
    geno = 4 if h1 and h2 else 2 if h1 or h2 else 1          # one-hot {affected, carrier, normal}
    return [3 * last + 18, last, *res[0], *res[1], geno, int(bool(stops[0])), int(bool(stops[1]))]

cases = []
for _, c1, c2 in pats: cases.append((c1, c2))
for t in range(1, 51):
    for p in range(3):
        for b in G.BASES:
            if G.codons(h)[t - 1][p] != b: cases.append((G.mutate(h, t, p, b), h))
rnd = random.Random(2026)
def rand_copy():
    seq = h
    for _ in range(rnd.choice([0, 0, 1, 1, 1, 2, 3])):
        t = rnd.randint(1, 50); p = rnd.randint(0, 2)
        seq = G.mutate(seq, t, p, rnd.choice([x for x in G.BASES if x != G.codons(seq)[t - 1][p]]))
    return seq
N_RAND = int(sys.argv[1]) if len(sys.argv) > 1 else 10000
for _ in range(N_RAND): cases.append((rand_copy(), rand_copy()))
with open("cases_dna.hex", "w") as f:
    for c1, c2 in cases: f.write("\n".join(format(v, "x") for v in codes(c1) + codes(c2)) + "\n")
with open("cases_exp.hex", "w") as f:
    for c1, c2 in cases: f.write("\n".join(format(v, "04x") for v in expect(c1, c2)) + "\n")
open("ncases.vh", "w").write(f"`define NCASES {len(cases)}\n")
print("cases", len(cases))
