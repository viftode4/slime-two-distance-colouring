#!/usr/bin/env python3
"""ball_graph.py - induced subgraph of the carrier on the points within distance R of a centre, as an edges.txt for fls/tabucol.

usage: ball_graph.py CARRIER_DIR OUT.txt R [cx cy] [edge_file.npy ...]
  CARRIER_DIR has xy.npy and edges_1.npy / edges_2.npy (default edge files: edges_1.npy edges_2.npy).
  Writes "n m" and the edges relabelled 0..n-1, and OUT.txt.map (original vertex index per new vertex, one per line).
"""
import sys
import numpy as np

d, out, R = sys.argv[1], sys.argv[2], float(sys.argv[3])
rest = sys.argv[4:]
cx = cy = 0.0
if len(rest) >= 2 and not rest[0].endswith('.npy'):
    cx, cy = float(rest[0]), float(rest[1]); rest = rest[2:]
files = rest or ['edges_1.npy', 'edges_2.npy']
xy = np.load(f'{d}/xy.npy')
keep = np.hypot(xy[:, 0] - cx, xy[:, 1] - cy) <= R
idx = np.flatnonzero(keep)
new = -np.ones(len(xy), dtype=np.int64); new[idx] = np.arange(len(idx))
seen, edges = set(), []
for f in files:
    e = np.load(f'{d}/{f}')
    ok = keep[e[:, 0]] & keep[e[:, 1]]
    a, b = new[e[ok, 0]], new[e[ok, 1]]
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    for x, y in zip(lo.tolist(), hi.tolist()):
        if (x, y) not in seen:
            seen.add((x, y)); edges.append((x, y))
with open(out, 'w') as fh:
    fh.write(f'{len(idx)} {len(edges)}\n')
    fh.writelines(f'{x} {y}\n' for x, y in edges)
np.savetxt(out + '.map', idx, fmt='%d')
print(f'R={R} centre=({cx},{cy}) n={len(idx)} m={len(edges)} avg_deg={2*len(edges)/max(len(idx),1):.2f}')
