"""Writes the KiCad schematic from design.py. Every pin gets a named label."""
import uuid, sx, sys, subprocess
from sx import Q
from design import parts
NS = uuid.UUID("6f1b1c52-0000-4000-8000-00000ffb3000")
uid = lambda s: Q(str(uuid.uuid5(NS, s)))
FD = {1:"LIN1",2:"LIN2",3:"LIN3",4:"VCC",5:"NC",6:"COM",7:"NC",8:"NC",9:"LO3",10:"LO2",11:"LO1",12:"VS3",13:"HO3",14:"VB3",
      15:"VS2",16:"HO2",17:"VB2",18:"VS1",19:"HO1",20:"VB1",21:"NC",22:"HIN1",23:"HIN2",24:"HIN3",25:"EP"}
def fd6288():
    left = [22,23,24,1,2,3,4,6,25,5,7,8,21]; right = [20,19,18,17,16,15,14,13,12,11,10,9]
    s = ['(symbol "FD6288Q" (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 20 0) (effects (font (size 1.27 1.27))))'
         ' (property "Value" "FD6288Q" (at 0 -20 0) (effects (font (size 1.27 1.27)))) (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
         ' (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
         ' (symbol "FD6288Q_1_1" (rectangle (start -7.62 17.78) (end 7.62 -17.78) (stroke (width 0.254) (type default)) (fill (type background)))']
    for col, x, a in ((left, -10.16, 0), (right, 10.16, 180)):
        for i, n in enumerate(col):
            s.append('(pin passive line (at %g %g %d) (length 2.54) (name "%s" (effects (font (size 1.27 1.27)))) (number "%d" (effects (font (size 1.27 1.27)))))' % (x, 15.24 - 2.54 * i, a, FD[n], n))
    return sx.parse(" ".join(s) + "))")
def getsym(full):
    l, n = full.split(":")
    s = fd6288() if l == "ffb30" else sx.symbol(l, n)
    s[1] = Q(full); return s
def main(out):
    libs, body, blocks = {}, [], []
    for p in parts:
        if p["block"] not in blocks: blocks.append(p["block"])
        libs.setdefault(p["sym"], getsym(p["sym"]))
    order = [("Microcontroller", 20, 25, 270), ("Gate driver", 310, 25, 250), ("Power input and supplies", 580, 25, 240),
             ("Half bridge 1", 20, 300, 262), ("Half bridge 2", 300, 300, 262), ("Half bridge 3", 580, 300, 240), ("Connectors and sensing", 20, 190, 800)]
    assert {o[0] for o in order} == set(blocks)
    g = lambda v: round(round(v / 1.27) * 1.27, 2)
    for title, X, Y, W in order:
        body.append(sx.parse('(text "%s" (at %g %g 0) (effects (font (size 4 4) bold) (justify left bottom)) (uuid "%s"))' % (title, g(X), g(Y - 4), uid("t" + title))))
        cx, cy, rowh = X, Y, 0
        for p in [q for q in parts if q["block"] == title]:
            pn = sx.pins(libs[p["sym"]]); assert set(p["pins"]) <= {a[0] for a in pn}, (p["ref"], set(p["pins"]) - {a[0] for a in pn})
            xs = [a[2] for a in pn]; ys = [a[3] for a in pn]
            horiz = any(a[4] in (0, 180) for a in pn)
            w = max(xs) - min(xs) + (36 if horiz else 24); h = max(ys) - min(ys) + (12 if all(a[4] in (0,180) for a in pn) else 34)
            if cx + w > X + W: cx = X; cy += rowh; rowh = 0
            ox, oy = g(cx + (18 if horiz else 12) - min(xs)), g(cy + (6 if h - (max(ys)-min(ys)) == 12 else 17) + max(ys))
            cx += w; rowh = max(rowh, h)
            top = oy - max(ys)
            inst = ['(symbol (lib_id "%s") (at %g %g 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid "%s")' % (p["sym"], ox, oy, uid(p["ref"]))]
            tx = ox + (2.6 if len(pn) == 2 and not horiz else 0)
            small = len(pn) == 2
            ry, vy = (oy - 1, oy + 1.4) if small and not horiz else (top - 4, top - 2)
            for k, (nm, v, yy, hide) in enumerate((("Reference", p["ref"], ry, ""), ("Value", p["value"], vy, ""), ("Footprint", p["fp"], oy, " hide"), ("Datasheet", "", oy, " hide"), ("MPN", p["mpn"], oy, " hide"), ("LCSC", p["lcsc"], oy, " hide"))):
                inst.append('(property "%s" "%s" (at %g %g 0) (effects (font (size 1.1 1.1))%s%s))' % (nm, v, tx, yy, " (justify left)" if small and not horiz else "", hide))
            inst += ['(pin "%s" (uuid "%s"))' % (a[0], uid(p["ref"] + "." + a[0])) for a in pn]
            inst.append('(instances (project "ffb30" (path "/%s" (reference "%s") (unit 1))))' % (uid("root"), p["ref"]))
            body.append(sx.parse(" ".join(inst) + ")"))
            done = set()
            for num, name, x, y, a, t in pn:
                px, py = round(ox + x, 3), round(oy - y, 3)
                if num not in p["pins"]:
                    body.append(sx.parse('(no_connect (at %g %g) (uuid "%s"))' % (px, py, uid("nc" + p["ref"] + num)))); continue
                if (px, py) in done: continue
                done.add((px, py))
                la = {0: 180, 180: 0, 90: 270, 270: 90}[int(a)]
                body.append(sx.parse('(global_label "%s" (shape passive) (at %g %g %d) (effects (font (size 1 1)) (justify %s)) (uuid "%s"))' % (p["pins"][num], px, py, la, "right" if la in (180, 270) else "left", uid("l" + p["ref"] + num))))
    doc = [["kicad_sch"], ["version", "20230121"], ["generator", "ffb30"], ["uuid", uid("root")], ["paper", Q("User"), "850", "560"]]
    doc = ["kicad_sch"] + doc[1:]
    doc += [sx.parse('(title_block (title "FFB30: low-cost VESC-firmware motor controller") (rev "1") (comment 1 "Generated by gen/sch.py from gen/design.py"))'),
            ["lib_symbols"] + list(libs.values())] + body + [sx.parse('(sheet_instances (path "/" (page "1")))')]
    open(out, "w").write("(kicad_sch\n" + "\n".join(sx.dump(i) for i in doc[1:]) + "\n)\n")
if __name__ == "__main__": main(sys.argv[1])
