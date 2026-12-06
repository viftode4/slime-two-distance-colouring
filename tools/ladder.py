#!/usr/bin/env python3
"""ladder.py - incremental prefix ladder: add the carrier's vertices in order of distance from a centre and ask an incremental
SAT solver (CaDiCaL 1.9.5 through python-sat) for a proper k-colouring after every batch. Learned clauses are kept between
batches, so the whole ladder costs about as much as the hardest rung. Finds the first prefix size t* whose ball is not
k-colourable (or the first rung the solver cannot decide within the conflict budget).

usage: ladder.py CARRIER_DIR T0 STEP BUDGET [TMAX] [K=6] [CX CY]
  CARRIER_DIR: xy.npy, edges_1.npy, edges_2.npy (the {1,2} graph). Vertices are ranked by distance from (CX,CY) (default origin).
  T0: first prefix size, STEP: vertices added per rung, BUDGET: conflict limit per rung (0 = unlimited), TMAX: last prefix size.
Prints one line per rung:  t radius status conflicts seconds   (status SAT / UNSAT / UNDECIDED).  Writes the last SAT rung's
colouring to ladder_last_sat.col (one colour per rank, plus ladder_last_sat.rank = original vertex index per rank).
A colouring is always re-checked against the edge lists before it is written.
"""
import sys
import time
import numpy as np
from pysat.solvers import Solver

d = sys.argv[1]
t0, step, budget = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
tmax = int(sys.argv[5]) if len(sys.argv) > 5 else 10 ** 9
k = int(sys.argv[6]) if len(sys.argv) > 6 else 6
cx, cy = (float(sys.argv[7]), float(sys.argv[8])) if len(sys.argv) > 8 else (0.0, 0.0)

xy = np.load(f'{d}/xy.npy')
n = len(xy)
r = np.hypot(xy[:, 0] - cx, xy[:, 1] - cy)
order = np.argsort(r, kind='stable')            # order[rank] = original vertex
rank = np.empty(n, dtype=np.int64); rank[order] = np.arange(n)
tmax = min(tmax, n)
edges = np.concatenate([np.load(f'{d}/edges_1.npy'), np.load(f'{d}/edges_2.npy')])
a, b = rank[edges[:, 0]], rank[edges[:, 1]]
lo, hi = np.minimum(a, b), np.maximum(a, b)
srt = np.argsort(hi, kind='stable')
lo, hi = lo[srt], hi[srt]
start = np.searchsorted(hi, np.arange(n + 1))   # edges whose later endpoint has rank v are lo[start[v]:start[v+1]]

X = lambda v, c: v * k + c + 1
solver = Solver(name='cadical195')
added = 0


def add_upto(t):
    """activate ranks added..t-1"""
    global added
    for v in range(added, t):
        solver.add_clause([X(v, c) for c in range(k)])
        for u in lo[start[v]:start[v + 1]].tolist():
            for c in range(k):
                solver.add_clause([-X(u, c), -X(v, c)])
    added = t


# symmetry breaking: pin an early triangle to colours 0,1,2
adj = {}
for u, v in zip(lo.tolist(), hi.tolist()):
    if v < 3000:
        adj.setdefault(u, set()).add(v); adj.setdefault(v, set()).add(u)
tri = None
for u in sorted(adj):
    for v in sorted(adj[u]):
        for w in sorted(adj[u] & adj[v]):
            tri = (u, v, w); break
        if tri: break
    if tri: break
if tri:
    for c, v in enumerate(tri):
        solver.add_clause([X(v, c)])
print(f'n={n} edges={len(lo)} k={k} centre=({cx},{cy}) pinned triangle ranks {tri}', flush=True)

t = t0
last_sat = None
while True:
    t = min(t, tmax)
    ts = time.time()
    add_upto(t)
    if budget:
        solver.conf_budget(budget)
        res = solver.solve_limited()
    else:
        res = solver.solve()
    conf = solver.accum_stats().get('conflicts', -1)
    dt = time.time() - ts
    status = 'SAT' if res is True else 'UNSAT' if res is False else 'UNDECIDED'
    print(f'{t} {r[order[t - 1]]:.4f} {status} {conf} {dt:.1f}s', flush=True)
    if res is True:
        model = set(x for x in solver.get_model() if x > 0)
        col = np.array([next(c for c in range(k) if X(v, c) in model) for v in range(t)])
        bad = int((col[lo[:start[t]]] == col[hi[:start[t]]]).sum())
        assert bad == 0, f'internal error: {bad} monochromatic edges'
        np.savetxt('ladder_last_sat.col', col, fmt='%d'); np.savetxt('ladder_last_sat.rank', order[:t], fmt='%d')
        last_sat = t
    else:
        break
    if t >= tmax:
        break
    t += step
print(f'last SAT prefix: {last_sat}')
