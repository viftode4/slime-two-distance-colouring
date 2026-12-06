"""usage: npy2txt.py OUT.txt n edges_a.npy [edges_b.npy ...]  -- write 'n m' + deduplicated edge list for tabucol."""
import sys, numpy as np
out, n = sys.argv[1], int(sys.argv[2])
E = np.concatenate([np.load(p).astype(np.int64) for p in sys.argv[3:]])
E = np.sort(E, axis=1); E = np.unique(E[E[:, 0] != E[:, 1]], axis=0)
with open(out, "w") as f:
    f.write(f"{n} {len(E)}\n"); np.savetxt(f, E, fmt="%d")
print(out, n, len(E))
