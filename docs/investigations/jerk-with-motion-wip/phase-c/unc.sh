#!/bin/bash
# Uncapped against the 2x default, no recorder, alternating: 12 a side.
source "$(dirname "$0")/env.sh"; note "uncapped start"
one() { local n=$1; shift; ex src/sim/tools/run_suite.sh localization_drift headless:=true foxglove:=false "log_dir:=/evidence/unc/$n" scenario:=jerk_with_motion "$@" > "$R/out/unc-$n.console" 2>&1; local rc=$?
  echo "$n rc=$rc $(grep -m1 -oE '[0-9]/8 trials passed' "$R/out/unc-$n.console") rtf=$(awk '/   total/ {v=$NF} END {print v}' "$R/out/unc-$n.console")" | tee -a "$R/out/unc.txt"; }
for i in $(seq 12); do if ((i % 2)); then one free-$i real_time_factor:=0; one cap-$i; else one cap-$i; one free-$i real_time_factor:=0; fi; done
note "uncapped end"
