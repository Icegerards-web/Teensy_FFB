"""Independent check: the netlist KiCad reads from the schematic must equal design.py; lists lonely nets."""
import sys, sx, collections
from design import parts
n = sx.parse(open(sys.argv[1]).read()); got = collections.defaultdict(set)
for s in n:
    if s[0] == "nets":
        for net in s[1:]:
            d = [i for i in net if isinstance(i, list)]; name = [i[1] for i in d if i[0] == "name"][0]
            for i in d:
                if i[0] == "node": got[str(name).lstrip("/")].add((str(i[1][1]), str(i[2][1])))
got = {k: v for k, v in got.items() if not k.startswith("unconnected-")}
want = collections.defaultdict(set)
for p in parts:
    for k, v in p["pins"].items(): want[v].add((p["ref"], k))
bad = 0
for k in sorted(set(got) | set(want)):
    if got.get(k, set()) != want.get(k, set()): bad += 1; print("MISMATCH", k, got.get(k, set()) ^ want.get(k, set()))
for k, v in want.items():
    if len(v) < 2: print("LONELY", k, v); bad += 1
print("nets", len(want), "parts", len(parts), "problems", bad)
print("parts cost $%.2f" % sum(p["price"] for p in parts))
sys.exit(bad > 0)
