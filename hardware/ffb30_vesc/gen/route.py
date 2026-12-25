"""Hands pads, power copper and keep-outs to router.cpp and stores the tracks it finds in routes.txt."""
import subprocess, collections, os
from copper import *
T = pcbnew.ToMM
obst, pins = [], collections.defaultdict(list)    # obstacle rectangles; per net: [group of rectangles that already touch]
names = {}
def nid(n): return names.setdefault(n, len(names) + 1)
def add(n, layers, a, b, c, d, hole=0): obst.append((nid(n) if n else -1, layers, a, b, c, d, hole))
NOZONE = {"GND"}                                   # ground is complete already (planes + vias)
def inzone(n, x, y):                               # joined by a copper area?
    p = V(x, y)
    return next((i for i, z in enumerate(zones[:-2]) if z.GetNetname() == n and z.Outline().Contains(p)), None)
conn = []                                          # (net, tag of merged group, rect)
for f in board.GetFootprints():
    for a in f.Pads():
        b = a.GetBoundingBox(); r = (T(b.GetLeft()) - OX, T(b.GetTop()) - OY, T(b.GetRight()) - OX, T(b.GetBottom()) - OY)
        n = a.GetNetname(); th = a.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
        if not a.IsOnLayer(F) and not a.IsOnLayer(Bk): continue
        lay = 3 if th else 1; add(n or "nc%d" % id(a), lay, *r, 1 if th else 2)
        if a.GetShape() in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL): q = .32 * min(r[2] - r[0], r[3] - r[1]); m = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2); r = (m[0] - q, m[1] - q, m[0] + q, m[1] + q)
        if n and n != "GND": conn.append([n, lay, r])
for g in GROUPS:
    s, e, hw = g.GetStart(), g.GetEnd(), T(g.GetWidth()) / 2; v = isinstance(g, pcbnew.PCB_VIA); lay = 3 if v else (1 if g.GetLayer() == F else 2)
    sx, sy, ex, ey = T(s.x) - OX, T(s.y) - OY, T(e.x) - OX, T(e.y) - OY; m = max(1, int(math.hypot(ex - sx, ey - sy) / .15))
    prev = None
    for i in range(m + 1):
        x, y = sx + (ex - sx) * i / m, sy + (ey - sy) * i / m; add(g.GetNetname(), lay, x - hw, y - hw, x + hw, y + hw, 1 if v else 0)
        if g.GetNetname() != "GND": conn.append([g.GetNetname(), lay, (x - hw, y - hw, x + hw, y + hw)])
KEEP = [(3, 0, 0, W, 27.6), (1, 82.3, 27, 85.9, 39.9), (1, 79.3, 38.9, 82.3, 47.9), (1, 69.5, 41.7, 79, 43.4), (1, 76.1, 39.5, 79, 46.2), (1, 65, 51.6, 70.3, 52.4), (1, 67.5, 50.7, 70.3, 54.9)]
KEEP += [(3, h[0] - 3.4, h[1] - 3.4, h[0] + 3.4, h[1] + 3.4) for h in HOLES]
KEEP += [(3, 67.6, 65.8, 74.4, 74)]                # nothing under the metal USB shell
OWN = {1: "VBAT", 2: "VBAT", 3: "SW12", 4: "SW12", 5: "SW5", 6: "SW5"}   # these areas belong to a net
for i, k in enumerate(KEEP[:-1]): add(OWN.get(i), *k)
add(None, 2, *KEEP[-1][1:]); add(None, 1, 67.6, 68, 74.4, 74)
for n, *q in (("12V", 62.2, 39.6, 67, 46), ("12V", 65.4, 46, 67, 49.7), ("5V", 71.5, 50.4, 75.4, 56)): add(n, 1, *q)   # don't let tracks cut these areas
# solid ground areas on the bottom: under the microcontroller, and from there past the gate driver to the power stage
COR = {"0": [], "1": [(29.2, 52.4, 37.2, 60.8), (37, 27.8, 40.5, 55.5)], "2": [(30.5, 53.5, 36, 59.5)]}[os.environ.get("COR", "0")]
for q in COR: add("GND", 2, *q)
nl = []
POWER = {"3V3", "5V", "12V", "LDO_IN", "VBUS"}; bynet = collections.defaultdict(list)
for c in conn: bynet[c[0]].append(c)
for n, cs in bynet.items():
    par = list(range(len(cs)))
    def root(i):
        while par[i] != i: i = par[i]
        return i
    for i in range(len(cs)):
        for j in range(i):
            a, b = cs[i], cs[j]
            if a[1] & b[1] and a[2][0] <= b[2][2] and a[2][2] >= b[2][0] and a[2][1] <= b[2][3] and a[2][3] >= b[2][1]: par[root(i)] = root(j)
    zs = {}
    for i, c in enumerate(cs):
        k = inzone(n, (c[2][0] + c[2][2]) / 2, (c[2][1] + c[2][3]) / 2) if c[1] & 1 else None
        if k is not None:
            k = n if n in ("VBAT",) or n.startswith("PH") else k
            if k in zs: par[root(i)] = root(zs[k])
            else: zs[k] = i
    gr = collections.defaultdict(list)
    for i, c in enumerate(cs): gr[root(i)].append(c)
    if len(gr) > 1:
        cls = 2 if n in POWER or n[:2] in ("HO", "LO", "VB", "PH", "CB") or n in ("SW12", "SW5") else 0
        if n in ("USBC_DP", "USBC_DM", "CC1", "CC2", "LO1", "LO2", "LO3") : cls = 0 if n[:2] != "LO" else 1
        if n == "3V3": cls = 1
        if n[:2] in ("HO", "LO", "VB", "PH") and n != "VBUS" and n != "VBAT": cls = 1
        nl.append((nid(n), cls, list(gr.values()), n))
order = lambda x: min(1e9, sum(1 for _ in x[2]))
nl.sort(key=order)
# ground is routed like any other net as well, so no patch of ground copper can end up fenced in; the planes come on top of that
g = {}
for t in GROUPS:
    if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == "GND":
        x, y = T(t.GetPosition().x) - OX, T(t.GetPosition().y) - OY
        g.setdefault("stage" if y < 32.3 else (43 if 41 < x < 45 and 40 < y < 44 else (x, y)), []).append(("GND", 3, (x - .25, y - .25, x + .25, y + .25)))
for q in COR: g.setdefault("corridor", []).append(("GND", 2, (q[0] + .3, q[1] + .3, q[2] - .3, q[3] - .3)))
nl.append((nid("GND"), 1, list(g.values()), "GND"))
TAG = os.environ.get("TAG", "")
with open("/tmp/route_in%s.txt" % TAG, "w") as o:
    o.write("%g %g %d %d\n" % (W, H, len(obst), len(nl)))
    for q in obst: o.write("%d %d %.4f %.4f %.4f %.4f %d\n" % q)
    for i, c, g, n in nl:
        o.write("%d %d %d\n" % (i, c, len(g)))
        for p in g:
            o.write("%d\n" % len(p)); [o.write("%d %.4f %.4f %.4f %.4f\n" % (r[1], *r[2])) for r in p]
subprocess.check_call(["g++", "-O2", "-std=c++17", "router.cpp", "-o", "/tmp/router" + TAG])
p = subprocess.run(["timeout", "280", "/tmp/router" + TAG, "/tmp/route_in%s.txt" % TAG, "/tmp/route_out%s.txt" % TAG], capture_output=True, text=True)
inv = {v: k for k, v in names.items()}
L = p.stdout.splitlines(); print(len(nl), "nets"); print("\n".join(L[:3] + L[-3:])); print([inv[int(l.split()[-1])] for l in L if "net id" in l])
import os
if os.path.exists("/tmp/route_out%s.txt" % TAG):
    with open(os.environ.get("ROUTES", "routes.txt"), "w") as o:
        for l in open("/tmp/route_out%s.txt" % TAG): q = l.split(); q[1] = inv[int(q[1])]; o.write(" ".join(q) + "\n")
