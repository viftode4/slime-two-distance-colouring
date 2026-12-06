"""forced_pairs.py EDGES.txt K MAP XY.npy OUT.json [M0=6] [MAXCALLS=400] [SECONDS=600] [SEED=1] [MIND=0.0]
Look for a pair (A,B) of distinct vertices that has the same colour in EVERY proper K-colouring of the ball graph.
If (A,B) is forced equal, so is every pair at distance |AB| in the plane (translate and rotate the gadget), and a chain of
copies shows chi >= K+1: P0..Pn with steps of length |AB| and |P0 Pn| = 1.
Method: keep a partition of the vertices into classes that agree in every colouring found so far; ask the solver (incremental, with
phases) for a colouring that separates two members of a class (virtual edge between them). SAT: refine. UNSAT: forced pair."""
import sys, json, time, random, numpy as np
from pysat.solvers import Cadical195
src, K, mapf, xyf, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
M0 = int(sys.argv[6]) if len(sys.argv) > 6 else 6
MAXCALLS = int(sys.argv[7]) if len(sys.argv) > 7 else 400
SECONDS = float(sys.argv[8]) if len(sys.argv) > 8 else 600
SEED = int(sys.argv[9]) if len(sys.argv) > 9 else 1
MIND = float(sys.argv[10]) if len(sys.argv) > 10 else 0.0
rnd = random.Random(SEED)
with open(src) as f:
    n, m = map(int, f.readline().split()); E = np.loadtxt(f, dtype=np.int64, ndmin=2)
mp = np.loadtxt(mapf, dtype=np.int64); xy = np.load(xyf)[mp]
x = lambda v, c: v * K + c + 1
s = Cadical195(); nxt = n * K + 1
for v in range(n):
    s.add_clause([x(v, c) for c in range(K)])
    for c in range(K):
        for c2 in range(c + 1, K): s.add_clause([-x(v, c), -x(v, c2)])
adj = [set() for _ in range(n)]
for a, b in E.tolist():
    adj[a].add(b); adj[b].add(a)
    for c in range(K): s.add_clause([-x(a, c), -x(b, c)])
# pin a triangle (symmetry breaking; pair equality does not depend on colour names)
best = []
for v0 in sorted(range(n), key=lambda v: -len(adj[v]))[:30]:
    cl = [v0]; cand = set(adj[v0])
    while cand:
        w = max(cand, key=lambda u: len(adj[u] & cand)); cl.append(w); cand &= adj[w]
    if len(cl) > len(best): best = cl
for i, v in enumerate(best[:K]): s.add_clause([x(v, i)])
print(f"n={n} m={m} K={K} pinned clique {len(best)}", flush=True)

def colouring(model):
    ms = set(l for l in model if l > 0)
    col = np.full(n, -1, dtype=np.int64)
    for v in range(n):
        for c in range(K):
            if x(v, c) in ms: col[v] = c; break
    assert (col >= 0).all()
    return col
MASK = (1 << 61) - 1
sig = np.zeros(n, dtype=object); sig[:] = 0
ncol = 0
def refine(col):
    global sig, ncol
    ncol += 1
    sig = np.array([((int(sg) * 1000003) + int(c) + 1) & MASK for sg, c in zip(sig, col)], dtype=object)
def classes():
    g = {}
    for v in range(n): g.setdefault(sig[v], []).append(v)
    return [c for c in g.values() if len(c) > 1]
t0 = time.time()
for i in range(M0):
    ph = []
    for v in range(n):
        r = rnd.randrange(K)
        ph += [x(v, c) if c == r else -x(v, c) for c in range(K)]
    s.set_phases(ph)
    ok = s.solve()
    assert ok, "ball is not K-colourable"
    refine(colouring(s.get_model()))
    cl = classes()
    print(f"model {i+1}: {len(cl)} non-singleton classes, {sum(len(c) for c in cl)} vertices in them, {time.time()-t0:.1f}s", flush=True)
forced = []
calls = 0
tried = set()
while calls < MAXCALLS and time.time() - t0 < SECONDS:
    cl = classes()
    if not cl: print("no class left: no pair is forced equal in this ball", flush=True); break
    cl.sort(key=lambda c: -len(c))
    pair = None
    for c in cl:
        for _ in range(50):
            A, B = rnd.sample(c, 2)
            d = float(np.hypot(*(xy[A] - xy[B])))
            if d >= MIND and (min(A, B), max(A, B)) not in tried: pair = (A, B, d); break
        if pair: break
    if not pair: print("no untried pair at distance >= MIND", flush=True); break
    A, B, d = pair; tried.add((min(A, B), max(A, B)))
    t = nxt; nxt += 1
    for c in range(K): s.add_clause([-t, -x(A, c), -x(B, c)])
    if rnd.random() < 0.5:
        ph = []
        for v in range(n):
            r = rnd.randrange(K)
            ph += [x(v, c) if c == r else -x(v, c) for c in range(K)]
        s.set_phases(ph)
    t1 = time.time(); ok = s.solve(assumptions=[t]); calls += 1
    if ok:
        refine(colouring(s.get_model()))
        if calls % 10 == 0:
            cl = classes(); print(f"call {calls}: SAT {time.time()-t1:.1f}s; {len(cl)} classes, {sum(len(c) for c in cl)} vertices, largest {max([len(c) for c in cl] or [0])}", flush=True)
    else:
        print(f"FORCED EQUAL: vertices {A},{B} at distance {d:.6f} (call {calls}, {time.time()-t1:.1f}s)", flush=True)
        forced.append(dict(A=A, B=B, d=d, carrier_A=int(mp[A]), carrier_B=int(mp[B])))
        s.add_clause([-t])
        # merge them: both stay in the same class forever; remember and continue to look for more only if asked
        break
json.dump(dict(k=K, n=n, models=ncol, calls=calls, forced=forced, seconds=time.time() - t0), open(out, 'w'))
print("done", dict(k=K, n=n, models=ncol, calls=calls, forced=forced, seconds=round(time.time() - t0, 1)), flush=True)
