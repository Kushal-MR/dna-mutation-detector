"""Turn logisim/DNA_Detector.circ into web/js/netlist.js, the gate-level netlist the website simulates.
Nothing about the design is written by hand here: gates, flip-flops, ROM contents and wires all come from the .circ file.
Run again after any change to the circuit:  python3 web/tools/export_netlist.py"""
import json, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "checker"))
import sim
defs, main = sim.load(os.path.join(ROOT, "logisim", "DNA_Detector.circ"))
nl = sim.Netlist(defs, main)
assert not nl.errors, nl.errors
java = open(os.path.join(ROOT, "web", "live", "LogisimBridge.java")).read()
SIGNALS = re.findall(r'"(\w+)"', re.search(r"SIGNALS = \{(.*?)\};", java, re.S).group(1))
core = (next(i for i, c in enumerate(defs[main].comps) if c[0] == "Detector_Core"),)
ids = {}
def net(b): return ids.setdefault(b, len(ids))
prims = []
for i in nl.order:
    t, x, ins, outs, path = nl.prims[i]
    io = lambda d: {k: [net(b) if b in nl.drivers else -1 for b in v] for k, v in d.items()}
    if t == "ROM":
        x = "".join("%02x" % v for v in x)
    prims.append([t, x, io(ins), io(outs)])
signals = {s: [net(nl.uf.f(b)) for b in nl.named[(core, s)]] for s in SIGNALS}
out = dict(nets=len(ids), prims=prims, signals=signals)
p = os.path.join(ROOT, "web", "js", "netlist.js")
open(p, "w").write("// Generated from logisim/DNA_Detector.circ by web/tools/export_netlist.py. Do not edit.\nwindow.NETLIST = "
                   + json.dumps(out, separators=(",", ":")) + ";\n")
print(len(prims), "components,", len(ids), "nets,", os.path.getsize(p), "bytes")
