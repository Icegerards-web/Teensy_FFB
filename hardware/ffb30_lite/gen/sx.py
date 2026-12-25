"""Tiny s-expression reader/writer + KiCad symbol library helper."""
import re, copy
LIB = "/usr/share/kicad/symbols/"
class Q(str):
    """a quoted string"""
def parse(t):
    st = [[]]
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)', t):
        if m.group(2) == '(': st.append([])
        elif m.group(2) == ')':
            x = st.pop(); st[-1].append(x)
        elif m.group(3) is not None: st[-1].append(m.group(3))
        else: st[-1].append(Q(m.group(1)))
    return st[0][0]
def dump(x):
    if isinstance(x, list): return "(" + " ".join(dump(i) for i in x) + ")"
    return '"%s"' % x if isinstance(x, Q) else str(x)
_cache = {}
def lib(name):
    if name not in _cache:
        _cache[name] = {s[1]: s for s in parse(open(LIB + name + ".kicad_sym").read()) if isinstance(s, list) and s[0] == "symbol"}
    return _cache[name]
def symbol(libname, name):
    """flattened (no 'extends') symbol definition"""
    s = copy.deepcopy(lib(libname)[name])
    e = [i for i in s if isinstance(i, list) and i[0] == "extends"]
    if e:
        base = copy.deepcopy(lib(libname)[e[0][1]])
        props = {i[1]: i for i in s if isinstance(i, list) and i[0] == "property"}
        out = []
        for i in base:
            if isinstance(i, list) and i[0] == "property" and i[1] in props: i = props[i[1]]
            if isinstance(i, list) and i[0] == "symbol": i[1] = Q(i[1].replace(e[0][1], name, 1))
            out.append(i)
        s = out
    s[1] = Q(name)
    return s
def pins(s):
    """[(number, name, x, y, angle, type)]"""
    r = []
    for u in s:
        if isinstance(u, list) and u[0] == "symbol":
            for p in u:
                if isinstance(p, list) and p[0] == "pin":
                    d = {i[0]: i for i in p if isinstance(i, list)}
                    a = d["at"]
                    r.append((str(d["number"][1]), str(d["name"][1]), float(a[1]), float(a[2]), float(a[3]) if len(a) > 3 else 0, p[1]))
    return r
