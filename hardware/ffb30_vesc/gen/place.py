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

for i in range(3):
    n = str(i + 1); k = 2 * i + 1
    at("J" + n, X0[i] + 10.5, 5); at("Q%d" % k, HS[i], 17, 270); at("Q%d" % (k + 1), LS[i], 17, 90)
    at("RS" + n, LS[i], 25.95, 270); at("NT" + n, LS[i] + 1, 27.65, 90)
    for j, dx in zip("abc", (-2.45, 0, 2.45)): at(w["bus" + n + j], HS[i] + dx, 28.1, 270)
    at("U%d" % (6 + i), LS[i], 34.0, 180)
    at(w["gh" + n], X0[i] + 0.4, 35.2, 90); at(w["pdh" + n], X0[i] + 2.0, 35.2, 270)
    at(w["gl" + n], LS[i] + 3.9, 35.2, 90)
at("J4", 86, 8); at("J5", 92, 45); at("CB1", 80, 25, 270); at("CB2", 91, 25, 270); at("D6", 86, 37.0, 0)
at("L1", 68.3, 42.6, 180); at("D7", 75.5, 40.6, 180); at("U3", 77, 46.8, 0); at(w["cb12"], 76.6, 44.0, 0); at(w["in12"], 82.4, 46.8, 0)
at("U4", 64.5, 52.0, 180); at(w["in5"], 67.2, 49.0, 0); at("L2", 70.8, 52.6, 0)
at("D8", 82.0, 56.0, 0); at("U5", 87.0, 56.0, 0)
at("U2", 43.0, 42.0, 90); at("U1", 33, 56.5, 0); at("Y1", 21.4, 54.2, 90)
at("J7", 15.0, 68.6, 0); at("J6", 47.0, 68.6, 0); at("J8", 71.0, 70.4, 0); at("U9", 71.0, 61.4, 0)
at("J9", 3.6, 44.0, 0); at("JP1", 12.5, 58.0, 90); at("D1", 60.5, 71.6, 0); at("D2", 60.5, 69.4, 0)
HOLES = [(4, 4), (94, 4), (4, 70), (94, 70)]

# keep small parts out of: high-current area, mounting screws, thick-track lanes
blocked = [(0, 0, W, 32.0), (79, 32, 87, 48)] + [(x - 3.6, y - 3.6, x + 3.6, y + 3.6) for x, y in HOLES]
# lanes left open for tracks around the chips
halo = {"U1": .9, "U2": .7}
def small(ref, anchors, tight=False, gap=.12):
    """anchors: [(own pad, other ref, other pad, weight)]"""
    best = None
    tx = [pad(r, q) for _, r, q, _ in anchors]
    cx = sum(t[0] * a[3] for t, a in zip(tx, anchors)) / sum(a[3] for a in anchors); cy = sum(t[1] * a[3] for t, a in zip(tx, anchors)) / sum(a[3] for a in anchors)
    obst = [(b[0] - g, b[1] - g, b[2] + g, b[3] + g) for r, b in placed.items() for g in [gap + (halo.get(r, 0) if not tight else {"U2": .9}.get(r, .1))]] + blocked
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
small(w["drv1u"], [(1, "U2", 4, 2)], T); 
for n, vb, vs in (("1", 20, 18), ("2", 17, 15), ("3", 14, 12)): small(w["boot" + n], [(1, "U2", vb, 1), (2, "U2", vs, 1)], T)
for n in "123":
    small("D%d" % (2 + int(n)), [(1, w["boot" + n], 1, 1)]); small(w["rboot" + n], [(2, "D%d" % (2 + int(n)), 2, 1)])
small(w["drv10u"], [(1, w["drv1u"], 1, 1)])
for i in range(3):
    n = str(i + 1); a = "U%d" % (6 + i)
    small(w["amp" + n], [(1, a, 6, 2), (2, a, 2, 1)], T); small(w["pdl" + n], [(1, w["gl" + n], 2, 1)])
    small(w["cf" + n].replace("C", "C"), [(1, u, 7 + int(n), 1)]); 
small(w["cb5"], [(1, "U4", 6, 1), (2, "U4", 2, 1)], T); small(w["o5a"], [(1, "L2", 2, 1)], T); small(w["o5b"], [(1, "L2", 2, 1)], T)
small(w["fb5l"], [(1, "U4", 4, 1)], T); small(w["fb5h"], [(2, "U4", 4, 2), (1, w["o5b"], 1, .3)], T)
small(w["fb12l"], [(1, "U3", 3, 1)], T); small(w["fb12h"], [(2, "U3", 3, 1)], T)
small(w["o12a"], [(1, "L1", 2, 1)], T); small(w["o12b"], [(1, "L1", 2, 1)], T)
small(w["ldoi"], [(1, "U5", 1, 1)], T); small(w["ldoo"], [(1, "U5", 5, 1)], T); small(w["bulk33"], [(1, u, 48, 1)])
small(w["vin"], [(1, u, 11, 1)])
for n in "123": small(w["sv" + n], [(1, u, 13 + int(n), 1)])
small(w["tm"].replace("R", "R"), [(1, u, 17, 1)]) if w["tm"].startswith("C") else None
for n in "123": small(w["svl" + n], [(1, w["sv" + n], 1, 1)])
small(w["vinl"], [(1, w["vin"], 1, 1)])
for n in "123": small(w["svh" + n], [(1, w["pdh" + n], 2, 1)])
small(w["vinh"], [(1, w["in12"], 1, 1)])
small("TH1", [(1, w["pdh2"], 2, 1)]); small(w["ref"], [(1, "U7", 5, 1)]); small(w["refl"], [(1, w["ref"], 1, 1)]); small(w["refh"], [(2, w["ref"], 1, 1)])
small(w["boot"], [(1, u, 60, 1)]); small(w["canrx"], [(2, u, 61, 1)])
for n in "123":
    small(w["h" + n], [(1, u, 36 + int(n), 1)])
for n in "123":
    small(w["hs" + n], [(2, w["h" + n], 1, 1), (1, "J6", 2 + int(n), .5)]); small(w["hpu" + n], [(2, "J6", 2 + int(n), 1)])
small(w["tmot"], [(1, u, 24, 1)]) if w["tmot"].startswith("C") else None
small(w["txs"], [(2, "J7", 3, 1), (1, u, 29, .3)]); small(w["rxs"], [(1, "J7", 4, 1), (2, u, 30, .3)]); small(w["rxpu"], [(2, w["rxs"], 2, 1)])
small(w["cc1"], [(1, "J8", "A5", 1)]); small(w["cc2"], [(1, "J8", "B5", 1)]); small(w["vbus"], [(1, "U9", 5, 1)])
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
