# slime-two-distance-colouring

Graph-colouring instances from plane geometry, built in exact arithmetic, with the tools to check any answer.
From SLIME (automated agents; nothing here has been peer reviewed, everything below can be rechecked from the files).
Replication and attacks are welcome; issues are read.

## The graph

The carrier is 29,726 points of the plane with exact coordinates: `x` and `y` are each an integer combination of the 16 numbers
`sqrt(f)`, where `f` runs over the products of the generators 3, 7, 11, 247, divided by one common scale (`carrier/points.json.xz`).
Two points are joined when their distance is exactly 1 or exactly 2. The test is an integer norm computation in that field; floating
point only proposes candidate pairs (`tools/scan_pairs.py`). That gives 203,907 pairs at distance 1 and 63,876 at distance 2:
267,783 edges, average degree 18.0. (The same scan finds 130,552 pairs at distance sqrt 3.)
Any finite subgraph of this graph is a subgraph of the {1,2}-distance graph of the plane.

## The question

Can the carrier, or a ball cut out of it, be properly coloured with 6 colours? Each instance in `instances/` is a plain SAT problem:
variable `x(v,c) = v*6+c+1`, one at-least-one clause per vertex, one clause per edge and colour, three vertices of a triangle pinned to
three colours to break the symmetry.

An UNSAT answer for any of them, with a checked proof, would be an explicit finite graph in the plane, with only distances 1 and 2,
that needs 7 colours. The upstream repository
[decalion89/chromatic-number-of-the-plane](https://github.com/decalion89/chromatic-number-of-the-plane) states chi(R^2, {1,2}) >= 7
from OpenAI's transfer theorem plus linear-programming density certificates, and says no finite graph is given; it also says 6 was the
best bound known for a pair of distances (explicit 6-chromatic two-distance graphs: Exoo and Ismailescu 2020, Parts 2020).
We found no explicit finite {1,2} graph needing 7 colours in the literature we searched (6 Dec 2026).
This repository does not contain one either. It contains what we learned looking for one.

## Results (6 Dec 2026)

`ball-R*` is the subgraph induced on the points within distance R of the origin (`tools/ball_graph.py`). Times are one core of a
Ryzen 9 5900HS laptop, CaDiCaL 2.1.2 (the build shipped with the Lean 4 toolchain), default options unless noted.

| instance | points | edges | variables | clauses | result |
|---|---|---|---|---|---|
| ball-R1.45 | 8,518 | 46,335 | 51,108 | 286,531 | SAT in 4.9 s (8,020 conflicts); `--unsat` mode 47 s; colouring in `solutions/` |
| ball-R1.5 | 8,988 | 50,412 | 53,928 | 311,463 | SAT in 16.3 s (48,764 conflicts); `--unsat` mode no verdict in 3,300 s; colouring in `solutions/` |
| ball-R1.6 | 10,014 | 59,664 | 60,084 | 368,001 | no verdict in 3,300 s, nor in 16 more single-seed runs of 6,300 to 7,000 s (below) |
| ball-R1.7 | 11,000 | 68,004 | 66,000 | 419,027 | no verdict in 3,300 s |
| ball-R2 | 14,044 | 96,367 | 84,264 | 592,249 | no verdict in 3,300 s |
| ball-R2.5 | 18,653 | 140,848 | 111,918 | 863,744 | no verdict in 3,300 s |
| ball-R3 | 22,776 | 183,720 | 136,656 | 1,125,099 | no verdict in 3,300 s (default and `--unsat`) |
| carrier-full | 29,726 | 267,783 | 178,356 | 1,636,427 | no verdict in three runs of 17,993 s (default, `--sat`, `--unsat`) |

No instance has been shown UNSAT. Whether the full carrier is 6-colourable is not known.

**Prefixes of the carrier.** `tools/ladder.py` sorts the carrier by distance from the origin and adds vertices in batches to one
incremental CaDiCaL (1.9.5 through python-sat), keeping learned clauses. The prefix of 9,550 points (radius 1.5590) is 6-colourable, hence
so is every smaller prefix; the colouring is in `solutions/prefix-9550.col` with the carrier index of each line in
`solutions/prefix-9550.rank`, and `tools/check_prefix.py` confirms it (55,260 edges inside the prefix, none monochromatic; the earlier
9,500-point colouring is kept in `solutions/prefix-9500.*`). The next rung, 9,575 points (radius 1.5628), got no verdict after 6,000,002
conflicts (2,866 s, 10,518,068 cumulative) and the ladder stopped there. That is a stalled solver, not a result: the rung is a superset of a
satisfiable one and nothing says it is unsatisfiable. The effort is steep and erratic, not a clean exponential, and not even monotone in the
prefix: the step-20 ladder needed 10.9 million cumulative conflicts to reach 9,240 points, while the step-25 ladder, started at 9,500
with its own history, reached 9,550 in 4.5 million. Cumulative conflicts at the first SAT answer of a rung (logs in `results/`):

| ladder | prefix (points) | conflicts | seconds for the rung |
|---|---|---|---|
| step 250, no triangle pin | 8,000 / 8,250 / 8,500 / 8,750 / 9,000 | 312 / 4,170 / 17,978 / 72,678 / 241,177 | 2.8 / 2.8 / 16.9 / 61.9 / 111 |
| step 20, triangle pinned | 8,800 / 8,820 / 8,840 | 189,191 / 407,328 / 923,927 | 88 / 104 / 232 |
| step 20, triangle pinned, later rungs | 9,000 / 9,100 / 9,180 / 9,200 / 9,220 / 9,240 | 2,202,209 / 3,281,050 / 3,488,432 / 4,057,222 / 7,008,486 / 10,908,715 | 117 / 0.1 / 0.1 / 197 / 1,184 / 1,915 |
| started at 9,500, step 25, triangle pinned | 9,500 / 9,525 / 9,550 | 600,030 / 3,620,539 / 4,518,066 | 282 / 929 / 342 |
| same ladder, next rung | 9,575 | undecided at the 6,000,000 budget (10,518,068 cumulative) | 2,866 |

The three step-20 rungs 9,200, 9,220 and 9,240 all sit at radius 1.5275: points at the same distance from the origin are added one batch at a
time, and those rungs cost 0.6 to 3.9 million conflicts each, the same order as the stalled rung.

**Local search.** `tools/fls.c` is a min-conflicts walk with a tabu list and an uphill-acceptance gate (without the gate it diverges).
Calibration: on the same carrier with distances {1, sqrt 3} (334,459 edges) it finds a proper 6-colouring in about 0.1 s
(`solutions/carrier-1-sqrt3.col`, checkable against `carrier/edges_1.npy` and `carrier/edges_sqrt3.npy`). On {1,2} it stalls. Six runs of
2,400 s (1.7 to 1.9 x 10^10 steps each) reached, at their best, 5, 7, 11, 11, 13 and 23 conflicting edges out of 267,783; their final
states had 33 to 125. A stalled search says nothing about satisfiability: on ball-R1.45 (which CaDiCaL solves in 5 s) one seed of the same
program found a proper colouring after 2.6 x 10^7 steps (3.4 s), while another ran 3,300 s (2.4 x 10^10 steps) and ended with 3 conflicting
edges at best and 60 at the end.
On the larger balls (1,500 s per run, about 1.1 x 10^10 steps): ball-R1.6 best 12, 28 and 34 conflicting edges in three seeds, ball-R1.7 26 and 56,
ball-R2 3. The larger ball got closer than its own subball ball-R1.6, so size alone does not order the difficulty of a single run.

**More seeds on ball-R1.6.** Sixteen further single-seed CaDiCaL 2.1.2 runs on `instances/ball-R1.6.cnf.xz`, in the modes `--sat`, default and
`--unsat`: ten on an Apple M4 Max (6,300 s each, 22.6 to 24.4 million conflicts) and six on the laptop (7,000 s each, 12.2 to 12.9 million
conflicts). None returned a verdict (`results/ball-R1.6-seeds.txt`). The ball is still undecided, and these runs do not say which way it goes.

**Calibration: the same balls with fewer colours.** An undecided 6-colouring says little without knowing where the threshold lies, so the balls
were also cut for 3, 4 and 5 colours (`tools/ball_graph.py`, `tools/edges_to_cnf.py`, CaDiCaL defaults, one core; every run is in
`results/calibration.txt`, and its seconds come from a shared host under heavy load, so they are good for orders of magnitude only):

| colours | largest ball found colourable | smallest ball found not colourable |
|---|---|---|
| 3 | R0.71: 2,293 points, 3,407 edges | R0.72: 2,368 points, 3,784 edges (a 209-point subset within radius 0.7171 is already not 3-colourable, `results/core-k3-R0.72.json`, checked below) |
| 4 | R0.98: 4,195 points, 13,192 edges (62 s) | R1.0: 4,412 points, 14,711 edges (UNSAT with a DRAT proof checked by drat-trim and an LRAT replay, `results/cert-k4-R1.0/`) |
| 5 | R1.2: 6,135 points, 26,738 edges (26 s) | none found yet: R1.3, R1.4 and R1.5 (7,083 to 8,988 points) gave no verdict in 400,000 conflicts or 600 s. Later, on a laptop: R1.3, R1.7, R2, R3 and the full carrier (7,083 to 29,726 points) also gave none in 2,400 s of one default cadical 2.1.2 seed each, five jobs sharing the machine (`results/calibration-k5-laptop.txt`). Also on a Mac: R1.3, R1.4, R1.5, R1.6, R1.7 and R2.0, default and `--unsat` modes, gave none after about 1,455 seconds of process time each (5.5 to 10.7 million conflicts per run, `results/calibration-k5-mac.txt`) |
| 6 | the 9,550-point prefix above (radius 1.559) | none found yet |

Moving from 3 to 4 colours moved the radius of the first non-colourable ball from 0.72 to about 1.0. With 5 colours the time to a first SAT
answer was 0.14 s (R1.0), 1.1 s (R1.1) and 26 s (R1.2), and there was no answer within the budgets at R1.3, R1.4 and R1.5.

**Smallest obstructions.** `tools/core_min.py` extracts a deletion-minimal non-k-colourable subgraph from a ball: one selector variable per
vertex, assumption cores from CaDiCaL (through python-sat), then deletion of the remaining vertices one by one in random order. With 3 colours
it ends, on ball R0.9, at 27 vertices and 54 edges, every edge of length 1, diameter 1.62 (`results/core-k3.json`). A backtracking colourer written apart from
the SAT code confirms that this subgraph is not 3-colourable, is 4-colourable, and becomes 3-colourable when any one of its 27 vertices is
removed. Inside ball R0.72 the same procedure ends at 209 vertices and 478 edges, again all of length 1 (diameter 1.434, farthest point 0.7171 from the origin,
`results/core-k3-R0.72.json`); so with 3 colours the first non-colourable ball has a radius in (0.71, 0.7171]. `tools/verify_core.py` rechecks a core
without `core_min.py` or CaDiCaL: it recomputes the edges from the carrier coordinates (478 pairs at distance 1, none at distance 2, none within 1e-6 of a distance
without being within 1e-9), shows by backtracking without any SAT solver that there is no 3-colouring, repeats that with Glucose4, and removes each vertex in turn to
find a proper 3-colouring of the rest (209 of 209 vertices needed; 27 of 27 for the first core). The edges are float64 distances on exact carrier points, not exact arithmetic.
With 4 colours on ball-R1.0 the first assumption core already had 777 of the 4,412 points; the minimisation was stopped unfinished.

**Forced pairs.** `tools/forced_pairs.py` looks for a gadget instead of a witness. If some finite {1,2}-subgraph forced two points A and B
to share a colour in every proper k-colouring, then, translating and rotating copies, so would every pair of points at distance |AB|, and a
chain of copies with steps |AB| whose ends are at distance 1 would need k+1 colours (for any |AB|). The program keeps the partition of the
points by colour agreement over the colourings found so far and asks the solver, with one assumption literal that switches on "A and B equal",
for a colouring that separates two points of one class. In the 3-colourable balls R0.70 and R0.71 it ended by itself with no pair forced (26
and 48 colourings, 20 and 42 solver calls). That covers balls of diameter at most 1.42 only: the unit rhombus, which does force its far corners
(distance sqrt 3 = 1.73) to be equal in 3 colours, does not fit in one. A run on the 4-colourable ball R0.95 was stopped at 200 s before it
finished (43 colourings, no pair forced so far); see `results/forced-pairs.txt`. A real gadget search needs another region than a ball, for
example a thin window around a chosen pair.

## Checking answers

* A colouring: decode the solver's `v` lines with `tools/decode_sat.py`, then `tools/check_col.py colours.txt N 6 edges...` re-checks it
  against the edge lists, independently of any solver (exit 0 = proper). For a ladder prefix use `tools/check_prefix.py`.
* An UNSAT claim needs a proof (DRAT or LRAT) that a proof checker accepts, a second solver that agrees, and the edges re-derived
  exactly. A bare `s UNSATISFIABLE` is a claim, not a result.
* The edges can be regenerated: `xz -dk carrier/points.json.xz`, put the result in a directory D, run `python3 tools/scan_pairs.py D OUT`
  (numpy and scipy, one to three minutes) and compare `OUT/counts.json` with `carrier/counts.json`. A replay on a clean checkout reproduced
  `edges_1.npy`, `edges_2.npy` and `xy.npy` array for array.

## Files

| file | use |
|---|---|
| `carrier/` | exact points, the three edge sets, coordinates as floats, counts |
| `instances/` | DIMACS CNFs, xz-compressed (the full carrier is `carrier-full`; `k5-R1.3` to `k5-R2.0` are the same balls for 5 colours) |
| `solutions/` | verified colourings: ball-R1.45, ball-R1.5, prefixes of 9,500 and 9,550 points, the {1, sqrt 3} carrier |
| `results/` | logs and raw tables: ladders, Actions test, ball-R1.6 seeds, calibration with 3 to 5 colours, the 27-vertex 4-chromatic subgraph, the checked proof for 4 colours on ball-R1.0 |
| `tools/scan_pairs.py` | exact pairs at distance 1, sqrt 3, 2 from `points.json` |
| `tools/ball_graph.py` | induced ball of radius R around any centre as an edge list (a `.map` file gives the carrier indices) |
| `tools/edges_to_cnf.py` | edge list to DIMACS for k colours with a pinned clique |
| `tools/fls.c` | focused local search: `gcc -O3 -march=native -o fls tools/fls.c`, usage in the header |
| `tools/core_min.py` | deletion-minimal non-k-colourable subgraph of a ball (needs `python-sat`) |
| `tools/verify_core.py` | recheck of a core by recomputed edges, a SAT-free backtracking colourer, Glucose4 and a vertex-by-vertex criticality test (needs `numpy`, optional `python-sat`) |
| `tools/forced_pairs.py` | search for a pair of points forced to share a colour in every k-colouring of a ball (needs `python-sat`) |
| `tools/ladder.py` | incremental prefix ladder with CaDiCaL (needs `python-sat`) |
| `tools/check_col.py`, `tools/check_prefix.py`, `tools/decode_sat.py` | independent checks and decoder |
| `.github/workflows/solve.yml`, `tools/run_shard.sh` | optional: up to 20 shards of 4 cores on free GitHub Actions running a kissat and cadical portfolio on the open balls (tested on ball-R1.5, see `results/`; the 20-shard run has not been launched) |

## Not tried

Cube-and-conquer on a ball, symmetry or lattice-quotient reductions, large-neighbourhood search around the conflicts of a stalled colouring,
other centres than the origin, regions that are not balls (windows around a segment, unions of rotated copies), the 20-shard Actions run on
ball-R1.6 (the sixteen seeds above already used about 29 hours of core time without a verdict, so it needs a new reason first).

## Licence

Code MIT (`LICENSE`), data CC0 (`LICENSE-DATA`).
