#!/bin/bash
# Pacing proof: swap in the branch's launch file and tests, rebuild sim, run the drift scenarios with no speed argument.
source "$(dirname "$0")/env.sh"; note "pacing start"
rsync -a --delete "$R/out/src-pace/" "$R/now/src/sim/"
ex env MAKEFLAGS=-j8 colcon build --packages-select sim --base-paths src/sim --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release > "$R/out/build-pace.log" 2>&1; rc=$?
note "pacing build rc=$rc"; [ $rc = 0 ] || exit 1
ex colcon test --packages-select sim --base-paths src/sim --ctest-args -R sim_localization_launch_args > /dev/null 2>&1; ex colcon test-result --test-result-base build/sim | tail -1
one() { local n=$1; shift; ex src/sim/tools/run_suite.sh localization_drift headless:=true foxglove:=false "log_dir:=/evidence/pace/$n" "$@" > "$R/out/pace-$n.console" 2>&1; local rc=$?
  echo "pace $n rc=$rc $(grep -m1 -oE '[0-9]/8 trials passed' "$R/out/pace-$n.console") rtf=$(awk '/   total/ {v=$NF} END {print v}' "$R/out/pace-$n.console")" | tee -a "$R/out/pace.txt"; }
for i in 1 2 3; do one jerk-$i scenario:=jerk_with_motion; done
one full-1
one uncapped-1 scenario:=jerk_with_motion real_time_factor:=0
note "pacing end"
