"""Copper areas, hand-drawn tracks and via fields for the power stage."""
from place import *
GROUPS = []
def track(n, w_, *p, layer=F):
    for a, b in zip(p, p[1:]):
        t = pcbnew.PCB_TRACK(board); t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(MM(w_)); t.SetLayer(layer); t.SetNet(net(n)); board.Add(t); GROUPS.append(t)
def via(n, x, y, d=.6, h=.3):
    v = pcbnew.PCB_VIA(board); v.SetPosition(V(x, y)); v.SetWidth(MM(d)); v.SetDrill(MM(h)); v.SetNet(net(n)); board.Add(v); GROUPS.append(v)
zones = []
def zone(n, layer, pts, prio=1, clr=.3, solid=True, name=""):
    z = pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(net(n)); o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(V(x, y))
    z.SetAssignedPriority(prio); z.SetLocalClearance(MM(clr)); z.SetMinThickness(MM(.25)); z.SetZoneName(name or n)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(MM(.25)); z.SetThermalReliefSpokeWidth(MM(.35)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z); zones.append(z); return z
def rect(a, b, c, d): return [(a, b), (c, b), (c, d), (a, d)]
def field(n, xs, ys, d=.7, h=.35):
    for x in xs:
        for y in ys: via(n, x, y, d, h)
def fr(a, b, s): return [a + s * i for i in range(int((b - a) / s + 1.001))]
for i in range(3):
    n = str(i + 1); x, hs, ls = X0[i], HS[i], LS[i]; ph = "PH" + n
    q, r = "Q%d" % (2 * i + 1), "Q%d" % (2 * i + 2)
    zone(ph, F, [(x - 1, 1), (x + 20.5, 1), (x + 20.5, 18.5), (x + 11, 18.5), (x + 11, 15), (x - 1, 15)], 3)
    zone(ph, Bk, rect(x - 1, 1, x + 20.5, 18.9), 3)
    field(ph, fr(x + 2, x + 19, 1.7), (10.2, 11.7))
    field(ph, (x + 11.9, x + 18.6), (14, 15.6, 17.2))
    zone("VBAT", F, rect(x + 1.6, 15.6, x + 10.3, 27.4), 3)
    field("VBAT", fr(x + 2.4, x + 9.6, 1.44), (21.6, 23.0, 24.4))
    zone("SRC" + n, F, [(ls - 3.2, 19), (ls + 1.2, 19), (ls + 1.2, 21), (ls + 3, 21), (ls + 3, 24.8), (ls - 3.2, 24.8)], 3)
    field("GND", (hs - 3.7, hs - 1.2, hs + 1.2, hs + 3.7), (30.9, 32.1)); field("GND", (hs - 2.45, hs, hs + 2.45), (31.5,))
    field("GND", (ls - 1.5, ls - .5, ls + .5, ls + 1.5), (30.2, 31.2))
    g = pad(q, 4); track("GH" + n, .5, g, (x + .9, g[1]), (x + .4, g[1] + .5), pad(w["gh" + n], 2)); track("GH" + n, .4, pad(w["gh" + n], 2), pad(w["pdh" + n], 1))
    track(ph, .4, (x - .6, 12), (x - .6, 33.4))
    g = pad(r, 4); track("GL" + n, .5, g, (g[0], g[1] + .1), (ls + 3.4, 20), (ls + 3.9, 20.5), pad(w["gl" + n], 2))
    a = "U%d" % (6 + i); p3, p4 = pad(a, 3), pad(a, 4); s1 = pad("NT" + n, 2)
    track("SNSP" + n, .25, s1, (ls + 2.3, s1[1]), (ls + 2.5, s1[1] + .2), (ls + 2.5, 31.7), (p3[0], p3[1]))
    track("SRC" + n, .25, (ls - 1, 23.2), (ls - 1, 26.85), (ls - 1.2, 27.05), (ls - 2.3, 27.05), (ls - 2.5, 27.25), (ls - 2.5, 31.7), p4)
zone("VBAT", Bk, [(X0[0] + 1.6, 19.9), (74.2, 19.9), (74.2, 1), (97, 1), (97, 27.4), (X0[0] + 1.6, 27.4)], 2, name="VBAT bus")
zone("VBAT", F, [(74.2, 1), (97, 1), (97, 27.4), (85.6, 27.4), (85.6, 39.6), (82, 39.6), (82, 47.6), (79.6, 47.6), (79.6, 39.2), (82.6, 39.2), (82.6, 27.4), (74.2, 27.4)], 2, name="VBAT in")
field("VBAT", fr(76, 96, 2), (15, 17, 19, 21)); track("VBAT", .5, pad("U3", 5), (80.2, pad("U3", 5)[1]))
field("GND", (87.4, 88.4, 89.2), (34.6, 39.6)); field("GND", (79, 81, 90, 92), (32.2,)); field("GND", (87.5, 88.7), (43, 45, 47))
zone("SW12", F, [(69.8, 42), (76.4, 42), (76.4, 39.8), (78.7, 39.8), (78.7, 46.2), (77, 46.2), (77, 43.1), (69.8, 43.1)], 4)
zone("SW5", F, [(65.3, 51.75), (67, 51.75), (68, 51), (70, 51), (70, 54.6), (68.3, 54.6), (67, 52.25), (65.3, 52.25)], 4)
zone("12V", F, [(62.2, 39.6), (67, 39.6), (67, 49.7), (65.4, 49.7), (65.4, 46), (62.2, 46)], 3)
zone("5V", F, [(71.5, 50.4), (75.4, 50.4), (75.4, 56), (71.5, 56)], 3)
field("GND", (72.7, 73.6, 74.4), (38.9,))
zone("GND", F, rect(.5, 27.8, W - .5, H - .5), 0, .25, False, "GND top"); zone("GND", Bk, rect(.5, 27.8, W - .5, H - .5), 0, .25, False, "GND bottom")
def nopour(pts, layer=F):
    z = pcbnew.ZONE(board); z.SetIsRuleArea(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    z.SetLayer(layer); o = z.Outline(); o.NewOutline(); [o.Append(V(*p)) for p in pts]; board.Add(z)
for l in LS: nopour(rect(l + .4, 26.6, l + 1.6, 28.75))     # the sense tie may touch ground only at the shunt pad
for hx, hy in HOLES:     # no live copper under the heads of the mounting screws
    for l in (F, Bk): nopour([(hx + 3.6 * math.cos(math.radians(a)), hy + 3.6 * math.sin(math.radians(a))) for a in range(0, 360, 15)], l)
# ---- one ground via next to every small ground pad, so the router doesn't have to think about ground
def rects():
    r = []
    for f in board.GetFootprints():
        for a in f.Pads():
            b = a.GetBoundingBox(); t = pcbnew.ToMM
            r.append((a.GetNetname(), t(b.GetLeft()) - OX, t(b.GetTop()) - OY, t(b.GetRight()) - OX, t(b.GetBottom()) - OY))
    for g in GROUPS:
        t = pcbnew.ToMM; s, e = g.GetStart(), g.GetEnd(); hw = t(g.GetWidth()) / 2; sx, sy, ex, ey = t(s.x) - OX, t(s.y) - OY, t(e.x) - OX, t(e.y) - OY
        m = max(1, int(math.hypot(ex - sx, ey - sy) / .3))
        for i in range(m + 1):
            x, y = sx + (ex - sx) * i / m, sy + (ey - sy) * i / m; r.append((g.GetNetname() if not isinstance(g, pcbnew.PCB_VIA) else "via", x - hw, y - hw, x + hw, y + hw))
    return r
def dist(r, x, y): return math.hypot(max(r[1] - x, 0, x - r[3]), max(r[2] - y, 0, y - r[4]))
RR = rects(); CLUSTER = []      # CLUSTER: (pad, its track and vias)
def groundvia(x0, y0, wid, need=True):
    best = None
    for rad in [.6 + .1 * i for i in range(28)]:
        for d in range(0, 360, 15):
            x, y = x0 + rad * math.cos(math.radians(d)), y0 + rad * math.sin(math.radians(d))
            if not (1 < x < W - 1 and 28.2 < y < H - 1): continue
            if any(dist(r, x, y) < (.33 if r[0] == "GND" else .52) for r in RR): continue
            m = int(rad / .1) + 1
            if any(r[0] not in ("GND",) and dist(r, x0 + (x - x0) * i / m, y0 + (y - y0) * i / m) < wid / 2 + .2 for r in RR for i in range(m + 1)): continue
            best = (x, y); break
        if best: break
    if not best: print("no ground via at", x0, y0); return
    track("GND", wid, (x0, y0), best); via("GND", *best); RR.append(("via", best[0] - .3, best[1] - .3, best[0] + .3, best[1] + .3))
    for i in range(m + 1): RR.append(("GND", x0 + (best[0] - x0) * i / m - wid / 2, y0 + (best[1] - y0) * i / m - wid / 2, x0 + (best[0] - x0) * i / m + wid / 2, y0 + (best[1] - y0) * i / m + wid / 2))
for f in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
    for a in f.Pads():
        x, y = pcbnew.ToMM(a.GetPosition().x) - OX, pcbnew.ToMM(a.GetPosition().y) - OY
        if a.GetNetname() == "GND" and y > 31 and a.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
            if f.GetReference() == "U2" and a.GetNumber() == "25":
                m0 = len(GROUPS)
                for dx, dy in itertools.product((-.8, 0, .8), repeat=2): via("GND", x + dx, y + dy, .5, .3)
                CLUSTER.append((a, GROUPS[m0:]))
            else:
                m0 = len(GROUPS); groundvia(x, y, min(.25 if f.GetReference() in ("U1", "U2") else .3, pcbnew.ToMM(min(a.GetSize().x, a.GetSize().y))))
                CLUSTER.append((a, GROUPS[m0:]))
