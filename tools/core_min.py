"""core_min.py EDGES.txt K MAP XY.npy OUT.json -- a deletion-minimal vertex subset of a ball graph that is not K-colourable
(every single-vertex deletion makes it K-colourable; it is not claimed to be the smallest such subset).
EDGES.txt: 'n m' + edges (tabucol text format, from tools/ball_graph.py); MAP: carrier index per vertex (the .map file next to it);
XY: carrier/xy.npy. Method: one selector literal per vertex ((-sel v) or one of its K colours), assume all selectors, take the
solver's core, repeat until it stops shrinking, then try deleting the remaining vertices one by one in random order.
OUT.json: n, edges, diameter, maxrad (largest distance from the origin), carrier_index (carrier index of each vertex of the subgraph) and
local_edges (its edges, numbered as in EDGES.txt, i.e. the ball's own numbering; use the .map file to translate). Needs python-sat and numpy."""
import sys, json, time, numpy as np
from pysat.solvers import Cadical153
src, K, mapf, xyf, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
with open(src) as f:
    n, m = map(int, f.readline().split()); E = np.loadtxt(f, dtype=np.int64, ndmin=2)
mp = np.loadtxt(mapf, dtype=np.int64); xy = np.load(xyf)
x = lambda v, c: v * K + c + 1
sel = lambda v: n * K + v + 1
s = Cadical153()
for v in range(n): s.add_clause([-sel(v)] + [x(v, c) for c in range(K)])
for a, b in E.tolist():
    for c in range(K): s.add_clause([-x(a, c), -x(b, c)])
t0 = time.time()
alive = list(range(n))
assert not s.solve(assumptions=[sel(v) for v in alive]), "ball is K-colourable"
core = sorted(abs(l) - n * K - 1 for l in s.get_core())
print("first core", len(core), "of", n, round(time.time() - t0, 1), "s", flush=True)
# iterate cores until stable, then deletion-based minimisation
for it in range(10):
    ok = s.solve(assumptions=[sel(v) for v in core]); assert not ok
    nc = sorted(abs(l) - n * K - 1 for l in s.get_core())
    if len(nc) >= len(core): break
    core = nc
print("core after iteration", len(core), round(time.time() - t0, 1), "s", flush=True)
cur = list(core); rng = np.random.default_rng(1)
order = list(rng.permutation(cur))
for v in order:
    trial = [u for u in cur if u != v]
    if not s.solve(assumptions=[sel(u) for u in trial]):
        cur = trial
print("minimal", len(cur), round(time.time() - t0, 1), "s", flush=True)
S = set(cur)
ed = [(a, b) for a, b in E.tolist() if a in S and b in S]
P = xy[mp[cur]]
D = np.hypot(P[:, None, 0] - P[None, :, 0], P[:, None, 1] - P[None, :, 1])
res = dict(k=K, n=len(cur), edges=len(ed), diameter=float(D.max()), maxrad=float(np.hypot(P[:, 0], P[:, 1]).max()),
           carrier_index=[int(mp[v]) for v in cur], local_edges=[[int(a), int(b)] for a, b in ed])
json.dump(res, open(out, 'w'))
print({k_: v for k_, v in res.items() if k_ not in ('carrier_index', 'local_edges')})
