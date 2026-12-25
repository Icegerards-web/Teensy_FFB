"""Builds the board: outline, parts, copper areas, hand-drawn power and sense tracks.
Big and critical parts sit at fixed positions. Small parts are put as close as possible to the pin they serve."""
import pcbnew, sys, math, itertools
from design import parts, where as w
FPDIR = "/usr/share/kicad/footprints/"
W, H, OX, OY = 98.0, 74.0, 50.0, 50.0
MM = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x + OX), MM(y + OY))
X0 = [6.0, 29.0, 52.0]                      # left edge of each half bridge column
HS = [x + 6 for x in X0]; LS = [x + 15 for x in X0]
F, Bk = pcbnew.F_Cu, pcbnew.B_Cu

board = pcbnew.BOARD()
nets = {}
def net(n):
    if n not in nets:
        nets[n] = pcbnew.NETINFO_ITEM(board, n); board.Add(nets[n])
    return nets[n]
fps, info = {}, {p["ref"]: p for p in parts}
for p in parts:
    l, n = p["fp"].split(":")
    f = pcbnew.FootprintLoad(FPDIR + l + ".pretty", n); assert f, p["fp"]
    f.SetReference(p["ref"]); f.SetValue(p["value"]); f.SetFPID(pcbnew.LIB_ID(l, n))
    for a in f.Pads():
        k = p["pins"].get(a.GetNumber())
        if a.GetNumber() == "MP": k = "GND"
        if k: a.SetNet(net(k))
    board.Add(f); fps[p["ref"]] = f
placed = {}          # ref -> list of (x0,y0,x1,y1,sides)
def box(ref):
    """courtyard rectangle in board mm"""
    f = fps[ref]; f.BuildCourtyardCaches() if hasattr(f, "BuildCourtyardCaches") else None
    c = f.GetCourtyard(F)
    b = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False, False)
    t = pcbnew.ToMM
    return (t(b.GetLeft()) - OX, t(b.GetTop()) - OY, t(b.GetRight()) - OX, t(b.GetBottom()) - OY)
def setpos(ref, x, y, r):
    f = fps[ref]; f.SetPosition(V(x, y)); f.SetOrientationDegrees(r)
def at(ref, x, y, r=0):
    assert ref not in placed, ref
    setpos(ref, x, y, r); placed[ref] = box(ref)
def pad(ref, num):
    for a in fps[ref].Pads():
        if a.GetNumber() == str(num): return (pcbnew.ToMM(a.GetPosition().x) - OX, pcbnew.ToMM(a.GetPosition().y) - OY)
    raise KeyError((ref, num))

SH = (-4.3, -2.3, .35, 2.35)                   # the four shunt resistors, with a gap for the sense tracks
for i in range(3):
    n = str(i + 1); k = 2 * i + 1
    at("J" + n, X0[i] + 10.5, 5); at("Q%d" % k, HS[i], 17, 270); at("Q%d" % (k + 1), LS[i], 17, 90)
    for j, dx in enumerate(SH): at("RS%s%d" % (n, j + 1), LS[i] + dx, 25.9, 270)
    at("NT" + n, LS[i] + .35, 28.2, 270)
    for j, dx in zip("abcd", (-3.4, -1.43, .54, 2.51)): at(w["bus" + n + j], HS[i] + dx, 28.1, 270)
    at("U%d" % (2 + i), X0[i] + 10.4, 38.0, 90)
    at(w["gh" + n], X0[i] + 0.4, 35.2, 90); at(w["pdh" + n], X0[i] + 2.0, 35.2, 270)
    at(w["gl" + n], LS[i] + 3.9, 35.2, 90)
at("J4", 87, 8); at("J5", 92, 45); at("CB1", 81.4, 25, 270); at("CB2", 92, 25, 270)
at("RD1", 73.1, 28.1, 270); at("RD2", 75.1, 28.1, 270); at("U7", 80.5, 38.0, 0)
at("U1", 38, 56.5, 0); at("Y1", 26.4, 54.2, 90); at("U5", 18.5, 48.0, 90); at("U6", 57.0, 48.5, 90)
at("U8", 82.5, 58.5, 0); at("D6", 71.5, 58.0, 0); at("D7", 71.5, 62.0, 0)
at("J7", 11.0, 70.5, 90); at("J6", 27.0, 70.5, 90); at("J8", 52.0, 70.5, 90)
at("J9", 3.6, 44.0, 0); at("JP1", 9.0, 59.5, 90); at("D1", 69.0, 70.6, 0); at("D2", 69.0, 68.2, 0)
HOLES = [(4, 4), (94, 4), (4, 70), (94, 70)]

# keep small parts out of: high-current area, mounting screws, thick-track lanes
blocked = [(0, 0, W, 32.0), (86.5, 39, 97, 51)] + [(x - 3.6, y - 3.6, x + 3.6, y + 3.6) for x, y in HOLES] + [(l + 3.3, 31, l + 4.5, 34.7) for l in LS] + [(x - 1.1, 31, x + .1, 34) for x in X0]
# lanes left open for tracks around the chips
halo = {"U1": 1.3, "U2": .5, "U3": .5, "U4": .5, "U5": .3, "U6": .3}
def small(ref, anchors, tight=False, gap=.27):
    """anchors: [(own pad, other ref, other pad, weight)]"""
    best = None
    tx = [pad(r, q) for _, r, q, _ in anchors]
    cx = sum(t[0] * a[3] for t, a in zip(tx, anchors)) / sum(a[3] for a in anchors); cy = sum(t[1] * a[3] for t, a in zip(tx, anchors)) / sum(a[3] for a in anchors)
    obst = [(b[0] - g, b[1] - g, b[2] + g, b[3] + g) for r, b in placed.items() for g in [gap + (halo.get(r, 0) if not tight else .1)]] + blocked
    for rot in (0, 90, 180, 270):
        setpos(ref, 0, 0, rot); b = box(ref)
        off = [(pad(ref, a[0]), t, a[3]) for a, t in zip(anchors, tx)]
        for ix in range(-60, 61):
            for iy in range(-60, 61):
                x, y = round((cx + ix * .25) * 4) / 4, round((cy + iy * .25) * 4) / 4
                q = (b[0] + x, b[1] + y, b[2] + x, b[3] + y)
                if q[0] < 1 or q[1] < 1 or q[2] > W - 1 or q[3] > H - 1: continue
                c = sum(k * math.hypot(o[0] + x - t[0], o[1] + y - t[1]) for o, t, k in off)
                if best and c >= best[0]: continue
                if any(q[0] < o[2] and q[2] > o[0] and q[1] < o[3] and q[3] > o[1] for o in obst): continue
                best = (c, x, y, rot)
    assert best, ref
    at(ref, *best[1:])
T = True
u = "U1"
for tag, pin in (("vcap1", 31), ("vcap2", 47), ("vdda", 13), ("vdd19", 19), ("vdd32", 32), ("vdd48", 48), ("vdd64", 64), ("vbat", 1)): small(w[tag], [(1, u, pin, 1)], T)
small(w["osc1"], [(1, "Y1", 1, 1)], T); small(w["osc2"], [(1, "Y1", 2, 1)], T)
small(w["vdda1u"], [(1, w["vdda"], 1, 1)], T); small(w["nrst"], [(1, u, 7, 1)]); 

for i in range(3):
    n = str(i + 1); a = "U%d" % (2 + i)
    small(w["boot" + n], [(1, a, 8, 1), (2, a, 6, 1)], T); small(w["drv" + n], [(1, a, 1, 2), (2, a, 4, 1)], T)
    small("D%d" % (3 + i), [(1, w["boot" + n], 1, 1)]); small(w["rboot" + n], [(2, "D%d" % (3 + i), 2, 1), (1, a, 1, .5)])
    small(w["pdl" + n], [(1, w["gl" + n], 2, 1)]); small(w["cf" + n].replace("C", "C"), [(1, u, 7 + int(n), 1)])
for u2 in ("U5", "U6"): small(w["amp" + u2], [(1, u2, 8, 2), (2, u2, 4, 1)], T)
for n, u2, m, q, o in (("1", "U5", 2, 3, 1), ("2", "U5", 6, 5, 7), ("3", "U6", 2, 3, 1)):
    small(w["fb" + n], [(1, u2, m, 1), (2, u2, o, 1)], T); small(w["inn" + n], [(2, u2, m, 1)], T)
    small(w["inp" + n], [(2, u2, q, 1)], T); small(w["ofs" + n], [(2, u2, q, 1)], T)
small(w["ref"], [(1, "U6", 5, 1)], T); small(w["refl"], [(1, "U6", 5, 1)], T); small(w["refh"], [(2, "U6", 5, 1)], T)
small(w["in12"], [(1, "U7", 3, 1)], T); small(w["adjh"], [(2, "U7", 1, 1)], T); small(w["adjl1"], [(1, "U7", 1, 1)], T); small(w["adjl2"], [(1, "U7", 1, 1)], T)
at(w["o12"], 82.0, 44.5, 0)
small(w["ldoi"], [(1, "U8", 3, 1)], T); small(w["ldoo"], [(1, "U8", 2, 1)], T); small(w["bulk33"], [(1, u, 48, 1)])
small(w["vin"], [(1, u, 11, 1)])
for n in "123": small(w["sv" + n], [(1, u, 13 + int(n), 1)])
small(w["tm"], [(1, u, 17, 1)])
for n in "123": small(w["svl" + n], [(1, w["sv" + n], 1, 1)])
small(w["vinl"], [(1, w["vin"], 1, 1)])
for n in "123": small(w["svh" + n], [(1, w["pdh" + n], 2, 1)])
small(w["vinh"], [(1, "RD1", 1, 1)])
small("D8", [(2, w["gl2"], 1, 1)]); small(w["r.tm"], [(2, w["tm"], 1, 1)])
small(w["boot"], [(1, u, 60, 1)]); small(w["canrx"], [(2, u, 61, 1)])
for n in "123": small(w["h" + n], [(1, u, 36 + int(n), 1)])
for n in "123":
    small(w["hs" + n], [(2, w["h" + n], 1, 1), (1, "J6", 2 + int(n), .5)]); small(w["hpu" + n], [(2, "J6", 2 + int(n), 1)])
small(w["tmot"], [(1, u, 24, 1)])
small(w["txs"], [(2, "J7", 3, 1), (1, u, 29, .3)]); small(w["rxs"], [(1, "J7", 4, 1), (2, u, 30, .3)]); small(w["rxpu"], [(2, w["rxs"], 2, 1)])
small(w["vbus"], [(1, "J8", 1, 1)])
small(w["ledg"], [(1, "D1", 1, 1)]); small(w["ledr"], [(1, "D2", 1, 1)])
for r in fps:                                 # whatever is left: next to its first placed neighbour
    if r in placed: continue
    a = []
    for k, n in info[r]["pins"].items():
        if n in ("GND", "3V3", "5V", "12V"): continue
        c = [(q, k2) for q in placed for k2, n2 in info[q]["pins"].items() if n2 == n]
        if c: a.append((k, *c[0], 1))
    small(r, a); print("auto", r, info[r]["pins"], placed[r][:2])
bad = 0
L = list(placed.items())
OKPAIR = lambda a, b: a.startswith("NT") or b.startswith("NT")
for (a, x), (b, y) in itertools.combinations(L, 2):
    if x[0] < y[2] - .01 and x[2] > y[0] + .01 and x[1] < y[3] - .01 and x[3] > y[1] + .01 and not OKPAIR(a, b): bad += 1; print("OVERLAP", a, b)
print("overlaps", bad)
pts = [(0, 0), (W, 0), (W, H), (0, H)]
for a, b in zip(pts, pts[1:] + pts[:1]):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*a)); s.SetEnd(V(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(.1)); board.Add(s)
