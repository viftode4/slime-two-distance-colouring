Checked proof that the 4-colouring instance of ball R1.0 (4,412 points, 14,711 edges; 17,648 variables, 63,259 clauses) is unsatisfiable.
Instance: tools/ball_graph.py carrier OUT.txt 1.0, then tools/edges_to_cnf.py OUT.txt 4 ball-k4-R1.0.cnf (sha256 in input.sha256).
CaDiCaL 2.1.2 (`cadical --seed=541 ball-k4-R1.0.cnf proof.drat`, 4 s) wrote a binary DRAT proof (proof.drat, 15,579,236 bytes);
drat-trim (backward check) verified it and wrote LRAT (35,248,942 bytes): drat-replay.log; a second program, lrat-check.c, replayed the LRAT: lrat-replay.log.
Run on an Apple M4 Max on 6 Dec 2026. The proof files are not archived here (hashes in proof.sha256); the run is deterministic and takes seconds.
drat-trim.c and lrat-check.c are the versions with the sha256 listed in input.sha256.
