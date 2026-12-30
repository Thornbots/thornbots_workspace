#!/bin/bash
# beatrice: the plan's part 2. Seeds 101-110, every fault size on both sides.
source "$(dirname "$0")/env.sh"; "$R/old/src/scripts/agent_job.sh" wait build -t 2400 -p 1200 | tail -1; grep -q BUILT "$R/jobs/build/log" || exit 1
one() { local n=$1 s=$2 f=$3; shift 3; local l; l=$(cut -d' ' -f1 /proc/loadavg)
  ex $s env $f src/sim/tools/run_suite.sh ekf headless:=true foxglove:=false "log_dir:=/evidence/$n" "$@" > "$R/out/$n.console" 2>&1
  echo "$n rc=$? load=$l rtf=$(awk '/   total/ {v=$NF} END {print v}' "$R/out/$n.console")" >> "$R/out/results.txt"; }
note "faults start"
for i in $(seq 101 110); do
  while read -r tag f slip; do
    a=(odom_noise_seed:=$i); [ -n "$slip" ] && a+=(ekf_slip_ratio:=$slip)
    if ((i % 2)); then o="old new"; else o="new old"; fi
    for s in $o; do one $tag-$s-$i $s $f "${a[@]}" < /dev/null; done
  done <<'L'
off005 FAULT_OFFSET=0.05
off010 FAULT_OFFSET=0.10
off015 FAULT_OFFSET=0.15
off020 FAULT_OFFSET=0.20
off030 FAULT_OFFSET=0.30
yaw03 FAULT_YAW_DEG=3
yaw05 FAULT_YAW_DEG=5
yaw08 FAULT_YAW_DEG=8
yaw12 FAULT_YAW_DEG=12
blind05 FAULT_NO_SCAN=1 0.05
blind10 FAULT_NO_SCAN=1 0.10
blind20 FAULT_NO_SCAN=1 0.20
L
  echo "SEED $i DONE"
done; note "faults end"
