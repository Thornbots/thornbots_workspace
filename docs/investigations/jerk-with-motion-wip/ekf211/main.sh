#!/bin/bash
# bigarch: package tests, then the plan's parts 1, 3 and 4, one run at a time.
source "$(dirname "$0")/env.sh"; "$R/old/src/scripts/agent_job.sh" wait build -t 2400 -p 1200 | tail -1; grep -q BUILT "$R/jobs/build/log" || exit 1
t() { local s=$1; shift; ex $s colcon test --base-paths src/sim --packages-select sim --return-code-on-test-failure "$@" > "$R/out/test-$s.log" 2>&1; note "tests $s rc=$?"; ex $s colcon test-result --all --test-result-base build/sim > "$R/out/test-$s.txt" 2>&1; tail -1 "$R/out/test-$s.txt"; }
t old --ctest-args -R 'seed|still|launch_args|jerk'; t new
echo TESTS DONE
one() { local n=$1 s=$2 suite=$3; shift 3; local b=$SECONDS l; l=$(cut -d' ' -f1 /proc/loadavg)
  ex $s src/sim/tools/run_suite.sh $suite headless:=true foxglove:=false "log_dir:=/evidence/$n" "$@" > "$R/out/$n.console" 2>&1
  echo "$n rc=$? $((SECONDS-b))s load=$l rtf=$(awk '/   total/ {v=$NF} END {print v}' "$R/out/$n.console")" | tee -a "$R/out/results.txt"; }
pair() { local tag=$1 i=$2; shift 2; if ((i % 2)); then one $tag-old-$i old "$@"; one $tag-new-$i new "$@"; else one $tag-new-$i new "$@"; one $tag-old-$i old "$@"; fi; }
note "ekf start"; for i in $(seq 30); do pair ekf $i ekf odom_noise_seed:=$i; done; note "ekf end"; echo EKF DONE
for i in $(seq 6); do pair noise $i localization_drift scenario:=noise_correction odom_noise_seed:=$i; done; echo NOISE DONE
pair full 1 localization_drift odom_noise_seed:=1
for i in 1 2 3; do pair reboot $i localization_drift scenario:=reboot_while_driving use_rf2o:=true odom_noise_seed:=$i; done
note "main end"
