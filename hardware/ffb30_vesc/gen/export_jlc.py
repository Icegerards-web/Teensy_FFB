"""Parts list and placement file in the format JLCPCB asks for -> ../jlcpcb/. The gerber zip is the same one as for PCBWay.

JLCPCB draws some parts turned compared with KiCad. TURN is how far each one is turned; it was read off
JLCPCB's own footprint drawings on 25 December 2026 (jlcpcb.com/partdetail/<number>, tab PCB Footprint).
"""
import collections, csv, os, pcbnew, design
O = "../jlcpcb/"; os.makedirs(O, exist_ok=True)
NUM = {"C1591": "C14663", "C360437": "C2482", "C72043": "C12624"}      # cheaper to load, or in stock
BYMPN = {"SMBJ45A": "C114005", "BAT54C": "C2135", "SWPA6045S470MT": "C36414", "SWPA4030S4R7MT": "C57269", "S6B-PH-SM4-TB": "C265405", "S4B-PH-SM4-TB": "C265102"}
TURN = {"C15742": 270, "C328453": 270, "C2986239": 270, "C87080": 180, "C97253": 180, "C2058943": 0, "C7519": 270, "C51118": 270,
        "C2135": 180, "C265405": 180, "C265102": 180}
b = pcbnew.LoadBoard("../ffb30.kicad_pcb"); fps = {f.GetReference(): f for f in b.GetFootprints()}
fit = [p for p in design.parts if p["ref"] not in design.DNP | design.NOT_PARTS]
for p in fit: p["jlc"] = NUM.get(p["lcsc"], p["lcsc"]) or BYMPN[p["mpn"]]
g = collections.OrderedDict()
for p in fit: g.setdefault((p["value"], p["fp"].split(":")[1], p["jlc"]), []).append(p["ref"])
with open(O + "ffb30-jlcpcb-bom.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #"])
    for (v, fp, n), refs in g.items(): w.writerow([v, ",".join(refs), fp, n])
with open(O + "ffb30-jlcpcb-placement.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for p in fit:
        q = fps[p["ref"]]; x, y = q.GetPosition().x, q.GetPosition().y
        if p["ref"] in design.HAND: a = [i.GetPosition() for i in q.Pads()]; x, y = sum(i.x for i in a) / len(a), sum(i.y for i in a) / len(a)   # KiCad counts from pin 1
        w.writerow([p["ref"], "%.4fmm" % (x / 1e6), "%.4fmm" % (-y / 1e6), "Top", "%g" % ((q.GetOrientationDegrees() + TURN.get(p["jlc"], 0)) % 360)])
print(len(g), "lines,", len(fit), "parts")
if __name__ == "__main__":
    json = {(k[2]): v for k, v in g.items()}
    joints = sum(len([a for a in fps[p["ref"]].Pads() if a.IsOnLayer(pcbnew.F_Paste) and a.GetNumber()]) for p in fit if p["ref"] not in design.HAND)
    print("SMT joints per board:", joints)
