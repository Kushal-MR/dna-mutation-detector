import sys, os
from PIL import Image, ImageDraw
import sim
from geom import ports

def boxes(defs, C):
    out = []   # (x0,y0,x1,y1, kind, text)
    for n, (x, y), a, lib in C.comps:
        w = int(a.get("width", 1))
        if n in ("AND Gate", "OR Gate"): b = (x - 50, y - 25, x, y + 25)
        elif n == "NOT Gate": b = (x - 30, y - 10, x, y + 10)
        elif n == "D Flip-Flop": b = (x, y, x + 40, y + 60)
        elif n == "Register": b = (x, y + 10, x + 60, y + 90)
        elif n in ("Comparator", "Adder"): b = (x - 40, y - 20, x, y + 20)
        elif n == "ROM": b = (x, y, x + 240, y + 60 + 20 * int(a["dataWidth"]))
        elif n == "Splitter":
            f = int(a["fanout"]); top = -(10 + 20 * (f - 1)); b = (x, y + top, x + 20, y)
        elif n in defs:
            pd = ports(n, a, defs); m = max(dy for dx, dy, *_ in pd.values())
            b = (x - 220, y - 20, x, y + m + 20)
        elif n == "Tunnel":
            L = 7 * len(a["label"]) + 12; f = a.get("facing", "west")
            b = {"east": (x - L, y - 8, x, y + 8), "west": (x, y - 8, x + L, y + 8),
                 "north": (x - L // 2, y, x + L // 2, y + 16), "south": (x - L // 2, y - 16, x + L // 2, y)}[f]
        elif n == "Pin":
            L = 7 * len(a.get("label", "")) + 20
            b = (x, y - 10, x + 20 + L, y + 10) if a.get("output") == "true" else (x - 20 - L, y - 10, x, y + 10)
        elif n == "Constant": b = (x - 10 * max(1, w // 2) - 10, y - 8, x, y + 8)
        elif n == "Text":
            L = 7 * len(a["text"]); b = (x - L // 2, y - 8, x + L // 2, y + 8)
        elif n == "LED": b = (x, y - 10, x + 20 + 8 * len(a.get("label", "")), y + 10)
        elif n == "Hex Digit Display": b = (x - 15, y - 60, x + 25, y)
        elif n in ("Button", "Clock"): b = (x - 20 - 7 * len(a.get("label", "")), y - 10, x, y + 10)
        else: b = (x, y, x + 10, y + 10)
        out.append((*b, n, a.get("label", a.get("text", ""))))
    return out

def overlaps(bx):
    res = []
    for i in range(len(bx)):
        for j in range(i + 1, len(bx)):
            a, b = bx[i], bx[j]
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                ix = min(a[2], b[2]) - max(a[0], b[0]); iy = min(a[3], b[3]) - max(a[1], b[1])
                if ix > 2 and iy > 2: res.append((a[4], a[5], b[4], b[5], ix, iy))
    return res

def draw(defs, C, path, scale=0.5):
    bx = boxes(defs, C)
    X1 = max(b[2] for b in bx) + 40; Y1 = max(b[3] for b in bx) + 40
    for a, b2 in C.wires: X1 = max(X1, a[0] + 40, b2[0] + 40); Y1 = max(Y1, a[1] + 40, b2[1] + 40)
    im = Image.new("RGB", (int(X1 * scale), int(Y1 * scale)), "white"); d = ImageDraw.Draw(im)
    S = lambda *p: [v * scale for v in p]
    for a, b2 in C.wires: d.line(S(*a, *b2), fill=(0, 120, 0), width=2)
    for x0, y0, x1, y1, n, t in bx:
        col = (200, 0, 0) if n == "Tunnel" else (0, 0, 160) if n == "Text" else (0, 0, 0)
        if n != "Text": d.rectangle(S(x0, y0, x1, y1), outline=col)
        if t: d.text(S(x0 + 2, y0 + 1), t[:60], fill=col)
        if n not in ("Tunnel", "Text") and n not in ("Pin",): d.text(S(x0 + 2, y1 - 12), n[:14], fill=(120, 120, 120))
    im.save(path)

if __name__ == "__main__":
    defs, main = sim.load(sys.argv[1]); outdir = sys.argv[2]; os.makedirs(outdir, exist_ok=True)
    for name, C in defs.items():
        ov = overlaps(boxes(defs, C))
        print(name, "overlaps:", len(ov))
        for o in ov[:8]: print("   ", o)
        draw(defs, C, os.path.join(outdir, name + ".png"), scale=0.5 if name != "DNA_Detector" else 0.35)
