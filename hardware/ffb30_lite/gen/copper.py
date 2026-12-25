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
top = [(.5, 27.8)]
for i in range(3):
    n = str(i + 1); x, hs, ls = X0[i], HS[i], LS[i]; ph = "PH" + n
    q, r = "Q%d" % (2 * i + 1), "Q%d" % (2 * i + 2)
    zone(ph, F, [(x - 1, 1), (x + 20.5, 1), (x + 20.5, 18.5), (x + 11, 18.5), (x + 11, 15), (x - 1, 15)], 3)
    zone(ph, Bk, rect(x - 1, 1, x + 20.5, 18.9), 3)
    field(ph, fr(x + 2, x + 19, 1.7), (10.2, 11.7))
    field(ph, (x + 11.9, x + 18.6), (14, 15.6, 17.2))
    zone("VBAT", F, [(x + 1.6, 15.6), (x + 10.3, 15.6), (x + 10.3, 21), (x + 9.4, 21), (x + 9.4, 27.4), (x + 1.6, 27.4)], 3)
    field("VBAT", fr(x + 2.4, x + 8.6, 1.44), (21.6, 23.0, 24.4))
    zone("SRC" + n, F, [(ls - 3.2, 19), (ls + 1.2, 19), (ls + 1.2, 21), (ls + 3.2, 21), (ls + 3.2, 25.2), (ls - 5.2, 25.2), (ls - 5.2, 22.9), (ls - 3.2, 22.9)], 3)
    top += [(ls - 5.2, 27.8), (ls - 5.2, 26.6), (ls + 3.2, 26.6), (ls + 3.2, 27.8)]
    field("GND", (hs - 3.4, hs - 1.7, hs, hs + 1.7), (30.6, 31.7)); field("GND", (ls - 4.6, ls - 3.7, ls - 2.8, ls - 1.9), (28.9, 29.9))
    field("GND", (ls + 1.4, ls + 2.3), (28.9, 29.9))
    g = pad(q, 4); track("GH" + n, .5, g, (x + .9, g[1]), (x + .4, g[1] + .5), pad(w["gh" + n], 2)); track("GH" + n, .4, pad(w["gh" + n], 2), pad(w["pdh" + n], 1))
    track(ph, .4, (x - .6, 12), (x - .6, 33.4))
    g = pad(r, 4); track("GL" + n, .5, g, (g[0], g[1] + .1), (ls + 3.4, 20), (ls + 3.9, 20.5), pad(w["gl" + n], 2))
    s1 = pad("NT" + n, 2)
    track("SRC" + n, .25, (ls - .95, 24.7), (ls - .95, 31.5)); track("SNSP" + n, .25, s1, (ls - .4, s1[1] + .7), (ls - .4, 31.5))
zone("VBAT", Bk, [(X0[0] + 1.6, 19.9), (74.2, 19.9), (74.2, 1), (97, 1), (97, 27.4), (X0[0] + 1.6, 27.4)], 2, name="VBAT bus")
zone("VBAT", F, [(74.2, 1), (97, 1), (97, 27.4), (72, 27.4), (72, 19.6), (74.2, 19.6)], 2, name="VBAT in")
field("VBAT", fr(77, 97, 2)[:-1], (15, 17, 19)); track("VBAT", .3, (72.3, 27.1), (71.9, 27.5), (71.9, 31.2))
field("GND", (76.8, 78.4, 85, 87.5, 95.8), (32.6,)); field("GND", (87.3, 88.3), (42, 43.5, 45, 46.5, 48))
zone("12V", F, rect(79.4, 34.2, 86.4, 45.6), 3)       # copper that cools the 12 V regulator
zone("GND", F, top + [(W - .5, 27.8), (W - .5, H - .5), (.5, H - .5)], 0, .25, False, "GND top"); zone("GND", Bk, rect(.5, 27.8, W - .5, H - .5), 0, .25, False, "GND bottom")
def nopour(pts, layer=F):
    z = pcbnew.ZONE(board); z.SetIsRuleArea(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    z.SetLayer(layer); o = z.Outline(); o.NewOutline(); [o.Append(V(*p)) for p in pts]; board.Add(z)
for l in LS: nopour(rect(l - .25, 27.4, l + .95, 29.3))     # the sense tie may touch ground only at the shunt pad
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
            if True:
                m0 = len(GROUPS); groundvia(x, y, min(.25 if f.GetReference() == "U1" else .3, pcbnew.ToMM(min(a.GetSize().x, a.GetSize().y))))
                CLUSTER.append((a, GROUPS[m0:]))
