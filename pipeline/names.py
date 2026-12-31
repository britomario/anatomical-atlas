import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene
SK = re.compile(r"\.(j|t|ol|or|el|er|i|s|[oe]\d[lr])(\.\d+)?$")
def walk(o, d, out):
    base = o.name
    if o.geo is not None and not SK.search(base): out.append((d, base, "M"))
    elif o.type == "Null" or (o.geo is None and o.kids): out.append((d, base, "G"))
    for k in sorted(o.kids, key=lambda k: k.name): walk(k, d + 1, out)
for path in sys.argv[1:]:
    ms = scene.load(path); out = []
    for r in [m for m in ms if m.parent is None]: walk(r, 0, out)
    print("=====", os.path.basename(path)); seen = set(); line = []; 
    for d, n, k in out:
        b = re.sub(r"\.(l|r|g)(\.\d+)?$", "", n)
        if (b, k) in seen: continue
        seen.add((b, k))
        if SK.search(n): continue
        if k == "G":
            if line: print("; ".join(line)); line = []
            print(f"{'  '*min(d,8)}[{b}]", end=" ")
        else: line.append(b + ("*" if re.search(r"\.[lr]$", n) else ""))
    print("; ".join(line))
