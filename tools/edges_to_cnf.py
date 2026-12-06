"""usage: edges_to_cnf.py edges.txt k out.cnf  -- DIMACS for proper k-colouring of the graph in tabucol text format ('n m' + edges).
Variable x(v,c) = v*k+c+1; clauses: at-least-one colour per vertex, no equal colour on an edge; a greedy clique has its colours pinned (symmetry breaking).
Writes out.cnf and out.cnf.clique.json (clique vertices, colours)."""
import sys, json, numpy as np
src, k, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
prec = len(sys.argv) > 4 and sys.argv[4] == "prec"   # optional value-precedence symmetry breaking in vertex order (replaces the clique pins)
with open(src) as f:
    n, m = map(int, f.readline().split()); E = np.loadtxt(f, dtype=np.int64, ndmin=2) if m else np.zeros((0, 2), np.int64)
adj = [set() for _ in range(n)]
for a, b in E.tolist(): adj[a].add(b); adj[b].add(a)
best = []
for s in sorted(range(n), key=lambda v: -len(adj[v]))[:40]:
    cl = [s]; cand = set(adj[s])
    while cand:
        v = max(cand, key=lambda x: len(adj[x] & cand)); cl.append(v); cand &= adj[v]
    if len(cl) > len(best): best = cl
best = best[:k]
lines = []
for v in range(n): lines.append(" ".join(str(v * k + c + 1) for c in range(k)) + " 0")
for a, b in E.tolist():
    for c in range(k): lines.append(f"-{a * k + c + 1} -{b * k + c + 1} 0")
nv = n * k
if prec:
    # y(i,c) = colour c is used by some vertex with index < i  (aux vars after the x vars); x(i,c) -> y(i,c-1) for c>=1; vertex 0 has colour 0
    base = nv
    Y = lambda i, c: base + i * k + c + 1
    nv += (n + 1) * k
    lines.append(f"{0 * k + 0 + 1} 0")
    for c in range(k): lines.append(f"-{Y(0, c)} 0")
    for i in range(n):
        for c in range(k):
            x = i * k + c + 1
            lines.append(f"-{Y(i, c)} {Y(i + 1, c)} 0")            # used before i  ->  used before i+1
            lines.append(f"-{x} {Y(i + 1, c)} 0")                   # vertex i has colour c  ->  used before i+1
            lines.append(f"-{Y(i + 1, c)} {Y(i, c)} {x} 0")         # used before i+1  ->  used before i, or by i
            if c >= 1: lines.append(f"-{x} {Y(i, c - 1)} 0")        # colour c needs colour c-1 used earlier
else:
    for i, v in enumerate(best): lines.append(f"{v * k + i + 1} 0")
with open(out, "w") as f: f.write(f"p cnf {nv} {len(lines)}\n" + "\n".join(lines) + "\n")
json.dump({"clique": best}, open(out + ".clique.json", "w")); print(out, "n", n, "m", m, "clique", len(best), "clauses", len(lines))
