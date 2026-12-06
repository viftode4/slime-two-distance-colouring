#!/usr/bin/env bash
# run_shard.sh SHARD LIMIT_SECONDS [INSTANCES]   -- four solver processes (one per core) for one GitHub runner.
# Needs ./solvers/kissat and ./solvers/cadical (built by the workflow) and instances/<name>.cnf.xz.
# Lane g = SHARD*4 + lane (0..79).
#   INSTANCES empty: the 6-colour table of 6 Dec (40 lanes ball-R1.6, 24 lanes ball-R1.7, 16 lanes ball-R2).
#   INSTANCES = one name or a comma-separated list: lane g takes list[(g / 6) mod N]. With six names and 36 lanes
#   (9 shards) every instance gets each of the six configurations once. Example (5 colours, 7 Dec):
#   -f instance=k5-R1.3,k5-R1.4,k5-R1.5,k5-R1.6,k5-R1.7,k5-R2.0 -f max_shards=9
# solver/config by g % 6 (kissat default/--unsat/--sat, cadical default/--unsat/--sat); seed = g.
# Results in out/: <lane>.out (solver output, q mode: only the s- and v-lines), <lane>.exit (10 SAT, 20 UNSAT, 124 time limit).
set -u
SHARD=$1; LIMIT=$2; OVERRIDE=${3:-}
LIST=(); N=0
if [ -n "$OVERRIDE" ]; then IFS=, read -r -a LIST <<< "$OVERRIDE"; N=${#LIST[@]}; fi
MAXSHARD=${MAX_SHARDS:-20}   # optional guard when run by hand
[ "$SHARD" -ge "$MAXSHARD" ] && { echo "shard $SHARD not requested (MAX_SHARDS=$MAXSHARD)"; exit 0; }
mkdir -p out inst
cfgs=("kissat:" "kissat:--unsat" "kissat:--sat" "cadical:" "cadical:--unsat" "cadical:--sat")
for lane in 0 1 2 3; do
  g=$((SHARD * 4 + lane))
  if [ "$N" -gt 0 ]; then inst=${LIST[$(( (g / 6) % N ))]}; elif [ $g -lt 40 ]; then inst=ball-R1.6; elif [ $g -lt 64 ]; then inst=ball-R1.7; else inst=ball-R2; fi
  [ -e inst/$inst.cnf ] || xz -dkc instances/$inst.cnf.xz > inst/$inst.cnf
  c=${cfgs[$((g % 6))]}; solver=${c%%:*}; flag=${c#*:}
  name=g${g}_${inst}_${solver}${flag//-/_}_seed$g
  (
    start=$(date +%s)
    timeout "$LIMIT" ./solvers/$solver -q $flag --seed=$g inst/$inst.cnf > out/$name.out 2> out/$name.err
    echo "$? $(( $(date +%s) - start ))s" > out/$name.exit
  ) &
done
wait
for f in out/*.exit; do echo "$(basename $f .exit) $(cat $f)"; done > out/summary.txt
cat out/summary.txt
