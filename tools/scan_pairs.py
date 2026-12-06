"""Count exact pairs at squared distance 1, 3 and 4 (d = 1, sqrt3, 2) in an L16 carrier.

usage: scan_pairs.py <carrier-dir-with-points.json> <out-dir>
Points are 2x16 integer vectors over the basis sqrt(f_k), f_k = product of the generators in the bits of k,
scaled by `scale`. A pair is at squared distance T exactly iff the 16-vector norm equals [T*s*s, 0, ..., 0].
Float coordinates (cKDTree) only propose pairs; every pair is confirmed with exact integer arithmetic.
"""
import json, sys, time
from math import prod, sqrt
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
d = json.loads((src / "points.json").read_text())
gens = tuple(d["field_generators"]); s = d["scale"]; pts = d["points"]; n = len(pts)
factors = [prod(g for bit, g in enumerate(gens) if k >> bit & 1) for k in range(16)]
P = np.asarray(pts, dtype=np.int64)                       # n x 2 x 16
root = np.array([sqrt(f) for f in factors]) / s
xy = np.stack([(P[:, 0, :] * root).sum(axis=1), (P[:, 1, :] * root).sum(axis=1)], axis=1)
print("points", n, "bbox", xy.min(0).round(2), xy.max(0).round(2), flush=True)

def norm(i, j):
    result = [0] * 16
    for axis_i, axis_j in zip(pts[i], pts[j]):
        ds = [(k, v - w) for k, (v, w) in enumerate(zip(axis_i, axis_j)) if v != w]
        for x, (l, v) in enumerate(ds):
            result[0] += v * v * factors[l]
            for k, w in ds[x + 1:]:
                result[l ^ k] += 2 * v * w * factors[l & k]
    return result

targets = {"1": 1, "sqrt3": 3, "2": 4}
t0 = time.time()
tree = cKDTree(xy)
R = 2.0 + 1e-6
tmax = {name: sqrt(t) for name, t in targets.items()}
near = {name: [] for name in targets}          # float-near candidate pairs (i < j), proposed only
CH = 400
for a in range(0, n, CH):
    idx = tree.query_ball_point(xy[a:a + CH], R, return_sorted=False)
    for off, lst in enumerate(idx):
        i = a + off
        j = np.fromiter((x for x in lst if x > i), dtype=np.int64)
        if j.size == 0:
            continue
        dd = np.hypot(xy[j, 0] - xy[i, 0], xy[j, 1] - xy[i, 1])
        for name, r in tmax.items():
            m = np.abs(dd - r) < 1e-7
            if m.any():
                near[name].extend((i, int(x)) for x in j[m])
    if (a // CH) % 10 == 0:
        print(f"  scanned {a + CH}/{n} {time.time()-t0:.0f}s", flush=True)
res = {}
for name, t in targets.items():
    exact = []
    for i, j in near[name]:
        r = norm(i, j)
        if r[0] == t * s * s and not any(r[1:]):
            exact.append((i, j))
    res[name] = exact
    np.save(out / f"edges_{name}.npy", np.asarray(exact, dtype=np.int32).reshape(-1, 2))
    print(f"d={name}: float-near {len(near[name])}, exact {len(exact)}, avg degree {2*len(exact)/n:.2f}", flush=True)
for combo in (("1", "2"), ("1", "sqrt3")):
    e = sum(len(res[c]) for c in combo)
    print(f"{{{','.join(combo)}}}: edges {e}, avg degree {2*e/n:.2f}", flush=True)
np.save(out / "xy.npy", xy)
json.dump({"n": n, "counts": {k: len(v) for k, v in res.items()}}, open(out / "counts.json", "w"))
