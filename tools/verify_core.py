#!/usr/bin/env python3
"""verify_core.py - check a core written by core_min.py without trusting core_min.py or CaDiCaL.

usage: verify_core.py CORE.json CARRIER_DIR [K]

1. takes the core's points from carrier/xy.npy (carrier_index), recomputes every pairwise distance in float64
   and keeps the pairs at distance 1 or 2 (tolerance 1e-9); the count must equal the core's own "edges";
2. proves the graph is not K-colourable with a plain backtracking search (DSATUR order, no SAT solver);
3. repeats it with Glucose4 from pysat as a second solver (skipped if pysat is missing);
4. with Glucose4, removes each vertex in turn and checks that the rest is K-colourable (a colouring is found and tested
   against the edge list), i.e. the core is critical: no vertex can be dropped.
K defaults to the k stored in the core. Prints one line per step and ends with "all checks passed" or exits 1.
"""
import sys, json, time
import numpy as np

core = json.load(open(sys.argv[1]))
d = sys.argv[2]
K = int(sys.argv[3]) if len(sys.argv) > 3 else core['k']
xy = np.load(f'{d}/xy.npy')[core['carrier_index']]
n = len(xy)
assert n == core['n'], 'n differs'
dx = xy[:, None, 0] - xy[None, :, 0]; dy = xy[:, None, 1] - xy[None, :, 1]
dist = np.hypot(dx, dy)
iu, ju = np.triu_indices(n, 1)
dd = dist[iu, ju]
tol = 1e-9
is1 = np.abs(dd - 1) < tol; is2 = np.abs(dd - 2) < tol
near = np.minimum(np.abs(dd - 1), np.abs(dd - 2))
amb = int(((near >= tol) & (near < 1e-6)).sum())
mask = is1 | is2
edges = list(zip(iu[mask].tolist(), ju[mask].tolist()))
print(f'step 1: {n} points, diameter {dd.max():.6f}, max radius {np.hypot(xy[:,0], xy[:,1]).max():.6f}; '
      f'{int(is1.sum())} pairs at distance 1 and {int(is2.sum())} at distance 2 = {len(edges)} edges '
      f'(core file says {core["edges"]}); pairs within 1e-6 but outside 1e-9 of 1 or 2: {amb}')
ok = len(edges) == core['edges'] and amb == 0
adj = [[] for _ in range(n)]
for a, b in edges:
    adj[a].append(b); adj[b].append(a)

# step 2: DSATUR backtracking, no SAT solver
sys.setrecursionlimit(10000)
nodes = [0]
def colourable():
    col = [-1] * n
    sat = [set() for _ in range(n)]
    def pick():
        best, bk = -1, None
        for v in range(n):
            if col[v] < 0:
                key = (len(sat[v]), len(adj[v]))
                if bk is None or key > bk:
                    best, bk = v, key
        return best
    def go(done, used):
        nodes[0] += 1
        if done == n:
            return True
        v = pick()
        for c in range(min(used + 1, K)):      # symmetry: a new colour only as the next unused index
            if c in sat[v]:
                continue
            col[v] = c
            added = [w for w in adj[v] if col[w] < 0 and c not in sat[w]]
            for w in added: sat[w].add(c)
            if go(done + 1, max(used, c + 1)):
                return True
            for w in added: sat[w].discard(c)
            col[v] = -1
        return False
    return go(0, 0)
t = time.time()
res = colourable()
print(f'step 2: backtracking says {"colourable" if res else "NOT colourable"} with {K} colours ({nodes[0]} nodes, {time.time()-t:.1f} s)')
ok = ok and not res

# step 3: second SAT solver
try:
    from pysat.solvers import Glucose4
    s = Glucose4()
    x = lambda v, c: v * K + c + 1
    for v in range(n):
        s.add_clause([x(v, c) for c in range(K)])
    for a, b in edges:
        for c in range(K):
            s.add_clause([-x(a, c), -x(b, c)])
    t = time.time()
    r = s.solve()
    print(f'step 3: Glucose4 says {"SAT" if r else "UNSAT"} ({time.time()-t:.1f} s)')
    ok = ok and not r
    # step 4: every vertex is needed
    bad = []
    for drop in range(n):
        s = Glucose4()
        for v in range(n):
            if v != drop:
                s.add_clause([x(v, c) for c in range(K)])
        for a, b in edges:
            if drop in (a, b):
                continue
            for c in range(K):
                s.add_clause([-x(a, c), -x(b, c)])
        if not s.solve():
            bad.append(drop); continue
        m = set(l for l in s.get_model() if l > 0)
        col = {v: next(c for c in range(K) if x(v, c) in m) for v in range(n) if v != drop}
        if any(col[a] == col[b] for a, b in edges if drop not in (a, b)):
            bad.append(drop)
    print(f'step 4: {n - len(bad)} of {n} vertices are needed (removing one leaves a properly {K}-coloured rest); not needed: {bad}')
    ok = ok and not bad
except ImportError:
    print('step 3: pysat missing, skipped')
print('all checks passed' if ok else 'CHECK FAILED')
sys.exit(0 if ok else 1)
