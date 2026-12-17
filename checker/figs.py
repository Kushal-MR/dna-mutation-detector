import sys, json
import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = ["test.py", os.path.join(HERE, "..", "logisim", "DNA_Detector.circ")]
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.linewidth": 0.6, "pdf.fonttype": 42})
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import test as T
import golden as G
OUT = os.path.join(HERE, "..", "report", "figs") + "/"
BLUE, ORANGE, RED, GREEN, GREY = "#1f5fa8", "#e08a00", "#c0392b", "#2e8b57", "#888888"

# ---------------- timing diagram (patient 2: sickle trait), cycles 0..40 -------------
s = T.sim.Sim(T.nl); s.set("PATIENT", 2)
rows = []
s.set("Start", 1)
for cyc in range(42):
    rows.append(dict(S=s.read("S"), st=s.read("ST2") * 4 + s.read("ST1") * 2 + s.read("ST0"), addr=s.read("ADDR"),
                     atg=s.read("ATG"), m=s.read("M1") * 2 + s.read("M0"), rec=s.read("REC"), n=s.read("N"),
                     cls=s.read("CLASS1"), cnt=s.read("COUNT1"), trip=s.read("TRIP_REF")))
    s.tick()
    if cyc == 0: s.set("Start", 0)
names = ["IDLE", "SEARCH", "READ", "STOP", "REPORT"]
fig, ax = plt.subplots(figsize=(7.0, 2.6))
sig = [("CLK", None), ("Start", "S"), ("State", "st"), ("ADDR", "addr"), ("ATG", "atg"), ("Mod-3", "m"), ("REC", "rec"),
       ("Codon N", "n"), ("CLASS1", "cls"), ("COUNT1", "cnt")]
H = 1.0; Y = {}
for i, (lab, k) in enumerate(sig):
    y = (len(sig) - 1 - i) * 1.25; Y[lab] = y
    ax.text(-0.8, y + 0.35, lab, ha="right", va="center", fontsize=7)
    xs = range(len(rows))
    if k is None:
        for c in xs:
            ax.plot([c, c, c + .5, c + .5, c + 1], [y, y + .7, y + .7, y, y], color="k", lw=.5)
        continue
    vals = [r[k] for r in rows]
    if lab in ("Start", "ATG", "REC"):
        px, py = [], []
        for c, v in enumerate(vals): px += [c, c + 1]; py += [y + .7 * v] * 2
        ax.plot(px, py, color=RED if lab == "REC" else BLUE, lw=.9)
    else:
        start = 0
        for c in range(1, len(vals) + 1):
            if c == len(vals) or vals[c] != vals[start]:
                a, b = start, c
                ax.fill([a + .08, b - .08, b, b - .08, a + .08, a], [y, y, y + .35, y + .7, y + .7, y + .35],
                        facecolor="#eef3fb" if lab != "CLASS1" or vals[start] == 0 else "#fde3c8", edgecolor="#555", lw=.5)
                v = vals[start]
                txt = names[v] if lab == "State" else (["NORM", "SIL", "MIS", "NON"][v] if lab == "CLASS1" else str(v))
                fs = 5.6 if lab != "State" else 6.5
                if lab == "State" and b - a < 2: fs = 4.2
                if b - a >= (2 if len(txt) > 2 else 1) or lab in ("ADDR", "State"):
                    ax.text((a + b) / 2, y + .35, txt, ha="center", va="center", fontsize=fs)
                start = c
ax.set_xlim(-0.3, len(rows)); ax.set_ylim(-0.3, len(sig) * 1.25)
ax.set_yticks([]); ax.set_xlabel("clock cycle")
for sp in ("left", "right", "top"): ax.spines[sp].set_visible(False)
ax.set_xticks(range(0, len(rows) + 1, 5))
# annotate
ia = next(i for i, r in enumerate(rows) if r["atg"])
ax.text(ia + 1.6, Y["ATG"] + .3, "ATG start codon found: LOAD sets mod-3 to 1, FSM goes to READ", fontsize=6.3, va="center", color=BLUE)
ir = next(i for i, r in enumerate(rows) if r["rec"] and r["cls"] == 2)
ax.text(1.6, Y["Start"] + .3, "REC pulses once per codon (mod-3 = 0); at codon 6 (GAG>GTG) CLASS1 = MISSENSE and COUNT1 becomes 1",
        fontsize=6.3, va="center", color=RED)
plt.tight_layout(pad=0.2); fig.savefig(OUT + "timing.pdf"); fig.savefig(OUT + "timing.png", dpi=300); plt.close(fig)
json.dump({"atg_cycle": ia, "codon6_rec_cycle": ir}, open(OUT + "timing.json", "w"))

# ---------------- mutation classes by base position ----------------
from collections import Counter
pos = [Counter() for _ in range(3)]
h = G.HEALTHY
for t in range(1, 51):
    ref = G.codons(h)[t - 1]
    for p in range(3):
        for b in G.BASES:
            if ref[p] != b: pos[p][G.classify(ref, ref[:p] + b + ref[p + 1:])] += 1
fig, ax = plt.subplots(figsize=(3.4, 2.0))
bottom = [0, 0, 0]
for cl, col, nm in ((1, GREEN, "Silent"), (2, ORANGE, "Missense"), (3, RED, "Nonsense")):
    v = [pos[p][cl] for p in range(3)]
    ax.bar(["1st base", "2nd base", "3rd base"], v, bottom=bottom, color=col, label=f"{nm} ({sum(v)})", width=.6)
    for i in range(3):
        if v[i] >= 6: ax.text(i, bottom[i] + v[i] / 2, str(v[i]), ha="center", va="center", fontsize=7, color="white")
    bottom = [a + b for a, b in zip(bottom, v)]
ax.set_ylabel("single-base changes"); ax.set_ylim(0, 165)
ax.legend(fontsize=6.5, frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(.5, 1.13))
for sp in ("right", "top"): ax.spines[sp].set_visible(False)
plt.tight_layout(pad=0.2); fig.savefig(OUT + "classes.pdf"); fig.savefig(OUT + "classes.png", dpi=300); plt.close(fig)

# ---------------- latency ----------------
fig, ax = plt.subplots(figsize=(3.4, 2.0))
k = list(range(1, 51)); ax.plot(k, [3 * x + 18 for x in k], color=BLUE, lw=1, label="clocks = 3k + 18")
pts = [(50, 168, "patients 0-4, 6, 7"), (15, 63, "patient 5 (both copies stop at codon 15)")]
for x, y, l in pts: ax.plot(x, y, "o", color=RED, ms=4)
ax.annotate("patients 0-4, 6, 7: 168", (50, 168), (22, 150), fontsize=6.5, arrowprops=dict(arrowstyle="->", lw=.5))
ax.annotate("patient 5 (beta-thal major): 63", (15, 63), (18, 30), fontsize=6.5, arrowprops=dict(arrowstyle="->", lw=.5))
ax.set_xlabel("codon k at which reading ends"); ax.set_ylabel("clocks Start to REPORT")
ax.set_xlim(0, 52); ax.set_ylim(0, 180); ax.legend(fontsize=6.5, frameon=False, loc="upper left")
for sp in ("right", "top"): ax.spines[sp].set_visible(False)
plt.tight_layout(pad=0.2); fig.savefig(OUT + "latency.pdf"); fig.savefig(OUT + "latency.png", dpi=300); plt.close(fig)
print("figs ok", ia, ir)
