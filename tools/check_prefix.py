#!/usr/bin/env python3
"""check_prefix.py - independent check of a ladder.py colouring (a prefix of the carrier sorted by distance from a centre).

usage: check_prefix.py CARRIER_DIR PREFIX.col PREFIX.rank [K=6]
  CARRIER_DIR: carrier/ (edges_1.npy, edges_2.npy). PREFIX.col: one colour per line; PREFIX.rank: the carrier vertex index of each line.
Checks every distance-1 and distance-2 edge whose two endpoints are both in the prefix. Exit 0 = proper, 1 = improper, 2 = input error.
"""
import sys
import numpy as np

if len(sys.argv) < 4:
    print(__doc__); sys.exit(2)
d, k = sys.argv[1], int(sys.argv[4]) if len(sys.argv) > 4 else 6
col = np.loadtxt(sys.argv[2], dtype=np.int64)
vert = np.loadtxt(sys.argv[3], dtype=np.int64)
if col.shape != vert.shape or col.ndim != 1:
    print('colour and rank files differ in length'); sys.exit(2)
if col.min() < 0 or col.max() >= k or len(set(vert.tolist())) != len(vert):
    print('colour out of range or repeated vertex'); sys.exit(2)
n = int(np.load(f'{d}/xy.npy').shape[0])
pos = np.full(n, -1, dtype=np.int64)
pos[vert] = np.arange(len(vert))
bad = total = 0
for name in ('edges_1.npy', 'edges_2.npy'):
    e = np.load(f'{d}/{name}').astype(np.int64)
    pa, pb = pos[e[:, 0]], pos[e[:, 1]]
    inside = (pa >= 0) & (pb >= 0)
    total += int(inside.sum())
    bad += int((col[pa[inside]] == col[pb[inside]]).sum())
print(f'prefix of {len(vert)} vertices, {total} edges inside, monochromatic {bad}, colours used {len(set(col.tolist()))} of {k}')
sys.exit(0 if bad == 0 else 1)
