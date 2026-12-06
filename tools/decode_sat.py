#!/usr/bin/env python3
"""decode_sat.py - turn the 'v' lines of a SAT solver run on a colouring CNF (variable x(v,c) = v*k+c+1) into a colour file.

usage: decode_sat.py SOLVER_OUTPUT N K OUT.txt     (writes one colour per line; checks that every vertex has a true variable)
"""
import sys
n, k = int(sys.argv[2]), int(sys.argv[3])
true = set()
for line in open(sys.argv[1]):
    if line.startswith('v '):
        for t in line.split()[1:]:
            x = int(t)
            if x > 0:
                true.add(x)
col = []
for v in range(n):
    cs = [c for c in range(k) if v * k + c + 1 in true]
    if not cs:
        sys.exit(f"vertex {v} has no true colour variable")
    col.append(cs[0])
open(sys.argv[4], 'w').write('\n'.join(map(str, col)) + '\n')
print(f"decoded {n} vertices, colours used {len(set(col))}")
