"""Finished board: power copper + routed tracks + labels -> ../ffb30l.kicad_pcb, then KiCad's design rule check."""
from copper import *
import re, collections, os
T = pcbnew.ToMM
OUT = os.environ.get("OUT", "../") + "ffb30l.kicad_pcb"
RT = [l.split() for l in open(os.environ.get("ROUTES", "routes.txt"))]
def far(p, o):    # distance from a point to a routed track or via
    if o[0] == "V": return math.hypot(p[0] - float(o[2]), p[1] - float(o[3]))
    x1, y1, x2, y2 = map(float, o[4:8]); l = (x2 - x1) ** 2 + (y2 - y1) ** 2
    t = max(0, min(1, ((p[0] - x1) * (x2 - x1) + (p[1] - y1) * (y2 - y1)) / l)) if l else 0
    return math.hypot(p[0] - x1 - t * (x2 - x1), p[1] - y1 - t * (y2 - y1))
def stub(q):      # a leftover of the router: a very short track whose one end touches nothing
    if q[0] != "T" or math.hypot(float(q[4]) - float(q[6]), float(q[5]) - float(q[7])) > .15: return False
    old = [r for r in rects() if r[0] == q[1]]
    return any(not any(o is not q and o[1] == q[1] and (o[0] == "V" or o[2] == q[2]) and far(p, o) < .1 for o in RT) and not any(dist(r, *p) < .02 for r in old) for p in ((float(q[4]), float(q[5])), (float(q[6]), float(q[7]))))
for q in [q for q in RT if not stub(q)]:
    if q[0] == "T": track(q[1], float(q[3]), (float(q[4]), float(q[5])), (float(q[6]), float(q[7])), layer=F if q[2] == "0" else Bk)
    else: via(q[1], float(q[2]), float(q[3]))
RR = rects()
def ok(x, y): return all(dist(r, x, y) >= (.33 if r[0] == "GND" else .55) for r in RR) and all(math.hypot(x - a, y - b) > 4 for a, b in HOLES)
ns = 0
y = 29.5
while y < H - 1.2:                                 # extra vias tie the two ground planes together
    x = 1.5
    while x < W - 1:
        if ok(x, y) and not (79 < x < 86.8 and 33.8 < y < 46): via("GND", x, y); RR.append(("via", x - .3, y - .3, x + .3, y + .3)); ns += 1
        x += 3.1
    y += 2.9
for i, (x, y) in enumerate(HOLES):
    f = pcbnew.FootprintLoad(FPDIR + "MountingHole.pretty", "MountingHole_3.2mm_M3"); f.SetReference("H%d" % (i + 1)); f.SetPosition(V(x, y)); f.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM); board.Add(f); f.Reference().SetVisible(False)
bus = {w["bus" + n + j] for n in "123" for j in "abcd"}
for r, f in fps.items():
    t = f.Reference(); t.SetTextSize(pcbnew.VECTOR2I(MM(.8), MM(.8))); t.SetTextThickness(MM(.12))
    f.Value().SetVisible(False) if f.Value().GetLayer() == pcbnew.F_SilkS else None
    if re.match(r"(R|C|NT|TH|D|J|JP|Q|RS)\d", r): t.SetVisible(False)
    if r in bus or r[:2] in ("RS", "RD", "J5", "NT"):
        for a in f.Pads(): a.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    if r in ("CB1", "CB2"):
        for a in f.Pads(): a.SetThermalSpokeWidth(MM(1.8)); a.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    if r in ("J1", "J2", "J3", "J4", "J5") or r.startswith("NT"): f.SetAttributes(pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(layer); t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(size * .16)); t.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    board.Add(t)
BKS = pcbnew.B_SilkS
for i in range(3): text("ABC"[i], X0[i] + 5, 5, 2); text("ABC"[i], X0[i] + 5, 5, 2, BKS)
text("BATT +", 87, 13.0, 1.5); text("BATT +", 87, 13.0, 1.5, BKS); text("24-42V", 79.5, 8, 1.2); text("BATT -", 92, 40.4, 1.5); text("BATT -", 87, 50.6, 1.5, BKS)
for l in (F_ := pcbnew.F_SilkS, BKS):
    for i, s in enumerate(("5V", "GND", "TX", "RX")): text(s, 11 + 2.54 * i, 73.0, .8, l)
    for i, s in enumerate(("5V", "TMP", "H1", "H2", "H3", "GND")): text(s, 27 + 2.54 * i, 73.0, .8, l)
    for i, s in enumerate(("5V", "D-", "D+", "GND")): text(s, 52 + 2.54 * i, 73.0, .8, l)
    for i, s in enumerate(("3V3", "DIO", "CLK", "GND")): text(s, 6.9 if l == F_ else 7.4, 44 + 2.54 * i, .8, l)
text("TEENSY", 14.8, 67.9, 1, BKS); text("HALL / ENCODER", 33.4, 67.9, 1, BKS); text("USB CABLE", 55.8, 67.9, 1, BKS); text("USB", 50, 67.6, .8)
pass
text("SWD", 3.6, 41.6, .8); text("BOOT", 10.3, 57.2, .8); text("BOOT", 10.3, 57.2, .8, BKS)
text("FFB30 Lite rev 1", 84.6, 66.6, 1.4); text("runs VESC firmware", 84.2, 68.9, .8)
text("FFB30 Lite rev 1", 80, 62, 1.2, BKS); text("36V 10S max, untested prototype", 78, 64.5, .9, BKS)
# put each visible part name on a spot where it covers no pad and no other print
F_SILK, busy = pcbnew.F_SilkS, []
for f in board.GetFootprints():
    for q in list(f.Pads()) + [g for g in f.GraphicalItems() if g.GetLayer() == F_SILK]:
        bb = q.GetBoundingBox(); busy.append((T(bb.GetLeft()) - OX, T(bb.GetTop()) - OY, T(bb.GetRight()) - OX, T(bb.GetBottom()) - OY))
for d in board.GetDrawings():
    if d.GetLayer() == F_SILK: bb = d.GetBoundingBox(); busy.append((T(bb.GetLeft()) - OX, T(bb.GetTop()) - OY, T(bb.GetRight()) - OX, T(bb.GetBottom()) - OY))
for r, f in fps.items():
    t = f.Reference()
    if not t.IsVisible() or r in ("J6", "J7", "J8", "J9", "JP1"): t.SetVisible(False); continue
    cx, cy = T(f.GetPosition().x) - OX, T(f.GetPosition().y) - OY
    if r[:2] == "CB": cy += 2.5
    hw, hh = .4 * len(r) + .15, .6; best = None
    for i in range(-70, 71):
        for j in range(-70, 71):
            x, y = cx + i * .1, cy + j * .1
            if hw + .5 < x < W - hw - .5 and 1 < y < H - 1 and (best is None or math.hypot(i, j) < best[0]) and not any(x - hw < q[2] and q[0] < x + hw and y - hh < q[3] and q[1] < y + hh for q in busy): best = (math.hypot(i, j), x, y)
    if best: t.SetTextAngleDegrees(0); t.SetPosition(V(*best[1:])); busy.append((best[1] - hw, best[2] - hh, best[1] + hw, best[2] + hh))
    else: print("no spot for the name of", r); t.SetVisible(False)
pcbnew.SaveBoard(OUT, board)
b = pcbnew.LoadBoard(OUT); pcbnew.ZONE_FILLER(b).Fill(b.Zones())

def clusters(b, name):
    """which patches of copper of this net hang together through vias and plated holes"""
    pat = []
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != name: continue
        l = z.GetLayer(); ps = z.GetFilledPolysList(l)
        for i in range(ps.OutlineCount()): one = ps.UnitSet(i) if hasattr(ps, "UnitSet") else pcbnew.SHAPE_POLY_SET(ps.Outline(i)); pat.append((l, one))
    par = list(range(len(pat)))
    def root(i):
        while par[i] != i: i = par[i]
        return i
    for p, r in [(t.GetPosition(), .3) for t in b.GetTracks() if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == name] + [(a.GetPosition(), T(min(a.GetSize().x, a.GetSize().y)) / 2 + .1) for a in b.GetPads() if a.GetNetname() == name and a.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]:
        h = [i for i, (l, o) in enumerate(pat) if o.Collide(p, MM(r))]
        for i in h: par[root(i)] = root(h[0])
    g = collections.defaultdict(list)
    for i in range(len(pat)): g[root(i)].append(pat[i])
    return sorted(g.values(), key=lambda c: -sum(o.Area() for _, o in c))
for attempt in range(4):
    c = clusters(b, "GND"); fixed = 0
    for iso in c[1:]:
        hit = None
        for l, o in iso:
            bb = o.BBox(); x0, y0, x1, y1 = (T(bb.GetLeft()) - OX, T(bb.GetTop()) - OY, T(bb.GetRight()) - OX, T(bb.GetBottom()) - OY); main = [q for m, q in c[0] if m != l]
            gx = x0
            while gx < x1 and not hit:
                gy = y0
                while gy < y1 and not hit:
                    p = V(gx, gy)
                    if o.Contains(p) and any(q.Contains(p) for q in main) and ok(gx, gy): hit = (gx, gy)
                    gy += .1
                gx += .1
            print("loose ground patch", pcbnew.LayerName(l), [round(q, 1) for q in (x0, y0, x1, y1)], "-> via" if hit else "", T(o.Area()) / 1e6)
            if hit: break
        if hit: via("GND", *hit); RR.append(("via", hit[0] - .3, hit[1] - .3, hit[0] + .3, hit[1] + .3)); fixed += 1
    if not fixed: break
    pcbnew.SaveBoard(OUT, board); b = pcbnew.LoadBoard(OUT); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(OUT, b)
b = pcbnew.LoadBoard(OUT); pcbnew.WriteDRCReport(b, OUT.replace("ffb30l.kicad_pcb", "drc-report.txt"), pcbnew.EDA_UNITS_MILLIMETRES, True)
t = open(OUT.replace("ffb30l.kicad_pcb", "drc-report.txt")).read(); print("stitching vias", ns); print(collections.Counter(re.findall(r"^\[(\w+)\]", t, re.M))); print("unconnected:", re.findall(r"Found (\d+) unconnected", t))
