"""Checks the board against design.py and makes everything JLCPCB asks for -> ../jlcpcb/: gerber zip, parts list, placement file, drawings.

JLCPCB draws some parts turned compared with KiCad. TURN is how far each one is turned; it was read off
JLCPCB's own footprint drawings on 25 December 2026 (jlcpcb.com/partdetail/<number>, tab PCB Footprint).
"""
import collections, csv, glob, os, re, shutil, subprocess, sys, zipfile
import pcbnew, design
PCB = "../ffb30l.kicad_pcb"; O = "../jlcpcb/"; TMP = "/tmp/ffb30l_out/"
TURN = {"C15742": 270, "C480660": 270, "C7377": 270, "C2986239": 270, "C6186": 180}
shutil.rmtree(TMP, ignore_errors=True); os.makedirs(TMP); os.makedirs(O, exist_ok=True)
def cli(*a): subprocess.run(["kicad-cli", *a], check=True, stdout=subprocess.DEVNULL)
b = pcbnew.LoadBoard(PCB); fps = {f.GetReference(): f for f in b.GetFootprints()}
# ---- every pad on the board must carry the net that the design says
want = {(p["ref"], n): net for p in design.parts for n, net in p["pins"].items()}
have = {(r, a.GetNumber()): a.GetNetname() for r, f in fps.items() for a in f.Pads() if a.GetNumber()}
bad = [k for k, v in want.items() if have.get(k) != v] + [k for k, v in have.items() if v and want.get(k) != v]
print("pads compared:", len(want), "different:", bad)
if bad: sys.exit(1)
# ---- gerbers and drill files
cli("pcb", "export", "gerbers", "-l", "F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.SilkS,B.SilkS,Edge.Cuts", "--subtract-soldermask", "-o", TMP, PCB)
cli("pcb", "export", "drill", "--excellon-separate-th", "-o", TMP, PCB)
with zipfile.ZipFile(O + "ffb30l-gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(glob.glob(TMP + "*")):
        if not f.endswith(".gbrjob"): z.write(f, os.path.basename(f))
# ---- parts list and placement file
fit = [p for p in design.parts if p["ref"] not in design.DNP | design.NOT_PARTS]
assert all(re.fullmatch(r"C\d+", p["lcsc"]) for p in fit)
g = collections.OrderedDict()
for p in fit: g.setdefault((p["lcsc"], p["fp"].split(":")[1]), []).append(p)
with open(O + "ffb30l-bom.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #"])
    for (n, fp), ps in g.items(): w.writerow([ps[0]["mpn"], ",".join(p["ref"] for p in ps), fp, n])
with open(O + "ffb30l-placement.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for p in fit:
        q = fps[p["ref"]].GetPosition()
        w.writerow([p["ref"], "%.4fmm" % (q.x / 1e6), "%.4fmm" % (-q.y / 1e6), "Top", "%g" % ((fps[p["ref"]].GetOrientationDegrees() + TURN.get(p["lcsc"], 0)) % 360)])
# ---- price of 2 assembled boards (JLCPCB fees and part prices of 25 December 2026; loose reel parts are charged per 20 or so)
N = 2; EXT = {"C15742", "C480660", "C2986239"}
joints = sum(a.IsOnLayer(pcbnew.F_Paste) and a.GetNumber() != "" for p in fit for a in fps[p["ref"]].Pads())
parts = sum(p["price"] * N for p in fit); fees = 8.18 + 1.53 + 3.07 * len(EXT) + .0016 * joints * N
print("lines", len(g), "parts", len(fit), "joints", joints, "| parts $%.2f fees $%.2f boards $2.00 total $%.2f" % (parts, fees, parts + fees + 2))
# ---- drawings
t = re.sub(r'(\(fp_text value "[^"]*" \(at [^)]*\) \(layer "[^"]*"\))(?! hide)', r"\1 hide", open(PCB).read())      # only part names, no values
open(TMP + "drawing.kicad_pcb", "w").write(t)
cli("pcb", "export", "pdf", "-l", "F.Fab,Edge.Cuts", "--black-and-white", "-o", O + "ffb30l-assembly-drawing.pdf", TMP + "drawing.kicad_pcb")
cli("sch", "export", "pdf", "-o", "../ffb30l-schematic.pdf", "../ffb30l.kicad_sch")
