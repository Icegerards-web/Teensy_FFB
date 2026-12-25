"""Makes the PCBWay package from ../ffb30.kicad_pcb: gerber zip, parts list, placement file, drawings. Also checks board against schematic."""
import collections, csv, glob, os, re, shutil, subprocess, sys, zipfile
import pcbnew
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
import design
O = "../pcbway/"; PCB = "../ffb30.kicad_pcb"; TMP = "/tmp/ffb30_gerber/"
shutil.rmtree(TMP, ignore_errors=True); os.makedirs(TMP); os.makedirs(O, exist_ok=True)
def cli(*a): subprocess.run(["kicad-cli", *a], check=True, stdout=subprocess.DEVNULL)
b = pcbnew.LoadBoard(PCB)
# ---- every pad on the board must carry the net that the design says
want = {(p["ref"], n): net for p in design.parts for n, net in p["pins"].items()}
have = {(f.GetReference(), a.GetNumber()): a.GetNetname() for f in b.GetFootprints() for a in f.Pads() if a.GetNumber()}
bad = [k for k, v in want.items() if have.get(k) != v] + [k for k, v in have.items() if v and k[1] != "MP" and want.get(k) != v]     # MP: the metal tabs of the plugs, tied to ground
print("pads compared:", len(want), "different:", bad)
if bad: sys.exit(1)
# ---- gerbers and drill files
cli("pcb", "export", "gerbers", "-l", "F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.SilkS,B.SilkS,Edge.Cuts", "--subtract-soldermask", "-o", TMP, PCB)
cli("pcb", "export", "drill", "--excellon-separate-th", "-o", TMP, PCB)
with zipfile.ZipFile(O + "ffb30-gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(glob.glob(TMP + "*")):
        if not f.endswith(".gbrjob"): z.write(f, os.path.basename(f))
# ---- placement file
cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front", "-o", TMP + "pos.csv", PCB)
skip = design.DNP | design.NOT_PARTS
rows = [r for r in csv.DictReader(open(TMP + "pos.csv")) if r["Ref"] not in skip]
with open(O + "ffb30-placement.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Designator", "Value", "Footprint", "Mid X (mm)", "Mid Y (mm)", "Rotation", "Layer"])
    for r in rows: w.writerow([r["Ref"], r["Val"], r["Package"], r["PosX"], r["PosY"], r["Rot"], "Top"])
fit = [p for p in design.parts if p["ref"] not in skip]
print("placed:", len(rows), "parts list:", len(fit), "missing:", {p["ref"] for p in fit} ^ {r["Ref"] for r in rows})
# ---- parts list
g = collections.OrderedDict()
for p in fit: g.setdefault((p["mpn"], p["value"], p["fp"].split(":")[1], p["lcsc"]), []).append(p)
wb = Workbook(); s = wb.active; s.title = "BOM"
s.append(["Item", "Designator", "Qty per board", "Value", "Manufacturer part number", "Package", "Type", "LCSC number", "Est. price each (USD)", "Est. per board (USD)", "Notes"])
for i, ((mpn, val, pack, lcsc), ps) in enumerate(g.items(), 1):
    hand = ps[0]["ref"] in design.HAND; r = i + 1
    note = "Through-hole, fit after SMD. Any 63 V or higher, 105C, 10 mm diameter, 5 mm pitch part is fine" if hand else "Equivalent with the same value, voltage and package is fine" if re.match(r"[RCLD]", ps[0]["ref"]) else "Please do not substitute without asking" if ps[0]["ref"][0] in "UQ" else ""
    s.append([i, ", ".join(p["ref"] for p in ps), len(ps), val, mpn, pack, "THT" if hand else "SMD", lcsc, ps[0]["price"], f"=C{r}*I{r}", note])
n = s.max_row; s.append(["", "Total", f"=SUM(C2:C{n})", "", "", "", "", "", "", f"=SUM(J2:J{n})", "J9 and JP1 are bare holes: do not fit anything"])
for c in s[1]: c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="18704A"); c.alignment = Alignment(wrap_text=True, vertical="center")
for c in s[n + 1]: c.font = Font(bold=True)
for c, wd in zip("ABCDEFGHIJK", (6, 38, 10, 18, 34, 40, 7, 13, 12, 12, 60)): s.column_dimensions[c].width = wd
for row in s.iter_rows(min_row=2):
    row[1].alignment = row[10].alignment = Alignment(wrap_text=True, vertical="top"); row[8].number_format = "0.000"; row[9].number_format = "0.00"
s.freeze_panes = "C2"; wb.save(O + "ffb30-bom.xlsx")
print("lines:", len(g), "parts per board: $%.2f" % sum(p["price"] for p in fit))
# ---- drawings
t = open(PCB).read()                  # on a throwaway copy: only part names, no values
t = re.sub(r'(\(fp_text value "[^"]*" \(at [^)]*\) \(layer "[^"]*"\))(?! hide)', r"\1 hide", t)
open(TMP + "drawing.kicad_pcb", "w").write(t)
cli("pcb", "export", "pdf", "-l", "F.Fab,Edge.Cuts", "--black-and-white", "-o", O + "ffb30-assembly-drawing.pdf", TMP + "drawing.kicad_pcb")
cli("sch", "export", "pdf", "-o", "../ffb30-schematic.pdf", "../ffb30.kicad_sch")
