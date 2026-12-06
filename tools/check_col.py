#!/usr/bin/env python3
"""check_col.py - independent check that a colouring is proper on the given edge sets.

usage: check_col.py COLOURS.txt N_VERTICES K edges_a [edges_b ...]
  COLOURS.txt: one colour per line (as written by fls.c), N_VERTICES lines, colours 0..K-1.
  edges_*: either (m, 2) integer .npy arrays of vertex indices, or text edge lists ("n m" first line, then "u v" lines,
           as written by npy2txt.py / ball_graph.py).
Exit 0 = proper k-colouring on the union of all edge sets, 1 = improper (prints the number of monochromatic edges
and the first few), 2 = input error.
"""
import sys
import numpy as np


def load_edges(path):
    if path.endswith('.npy'):
        return np.load(path).astype(np.int64)
    with open(path) as f:
        n, m = map(int, f.readline().split())
        e = np.loadtxt(f, dtype=np.int64, ndmin=2) if m else np.zeros((0, 2), np.int64)
    return e


def main():
    if len(sys.argv) < 5:
        print(__doc__)
        return 2
    col = np.loadtxt(sys.argv[1], dtype=np.int64)
    n, k = int(sys.argv[2]), int(sys.argv[3])
    if col.shape != (n,):
        print(f"expected {n} colours, file has shape {col.shape}")
        return 2
    if col.min() < 0 or col.max() >= k:
        print(f"colours outside 0..{k - 1}: min {col.min()} max {col.max()}")
        return 2
    bad_total, edge_total = 0, 0
    seen = set()
    for path in sys.argv[4:]:
        e = load_edges(path)
        if e.ndim != 2 or e.shape[1] != 2:
            print(f"{path}: bad shape {e.shape}")
            return 2
        if e.min() < 0 or e.max() >= n:
            print(f"{path}: vertex index outside 0..{n - 1}")
            return 2
        lo, hi = np.minimum(e[:, 0], e[:, 1]), np.maximum(e[:, 0], e[:, 1])
        keys = lo * n + hi
        fresh = np.array([x not in seen for x in keys.tolist()])
        seen.update(keys[fresh].tolist())
        lo, hi = lo[fresh], hi[fresh]
        mono = col[lo] == col[hi]
        edge_total += len(lo)
        bad_total += int(mono.sum())
        if mono.any():
            first = np.flatnonzero(mono)[:5]
            print(f"{path}: {int(mono.sum())} monochromatic of {len(lo)} new edges; first: "
                  + ", ".join(f"({lo[i]},{hi[i]})" for i in first))
    print(f"edges checked {edge_total}, monochromatic {bad_total}, colours used {len(np.unique(col))} of {k}")
    return 0 if bad_total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
