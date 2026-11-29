#!/bin/bash
# usage: bench/queue3.sh m:ds ...   per-method budget; <=5 of our python jobs; waits if disk < 6G
W=$(cd "$(dirname "$0")/.." && pwd); cd $W
n_running(){ pgrep -u $(id -u) -f "bench.run --method|main.py --dataset" | wc -l; }
free_g(){ df -BG --output=avail ~ | tail -1 | tr -dc 0-9; }
for job in "$@"; do
  m=${job%%:*}; ds=${job##*:}
  case $m in cost) extra="--trials 5";; *) extra="";; esac   # cost: 5 trials, repo-default iterations; others full budget
  while [ $(n_running) -ge 5 ] || [ $(free_g) -lt 6 ]; do sleep 60; done
  bench/launch.sh $m $ds $extra
  sleep 10
done
while [ $(pgrep -u $(id -u) -f "bench.run --method (deepar|autoformer|cost)" | wc -l) -gt 0 ]; do sleep 120; done
echo "QUEUE3 DONE $(date -Is)"
