#!/bin/bash
# In-container: jerkbag.sh FIRST LAST [launch args]: jerk_with_motion runs with a bag, flattened to JSON lines.
source /opt/ros/jazzy/setup.bash; source install/setup.bash
A=$1 Z=$2; shift 2
for i in $(seq "$A" "$Z"); do
  D=/evidence/bagged/$i; rm -rf "$D" "$D".*; mkdir -p /evidence/bagged
  set -m  # else a background job ignores SIGINT
  ros2 bag record -s mcap -o "$D.bag" -e '^/(sim/raw_odom|odom|scan_odom|scan_odom/quality|localization/scan_odom|localization/odom|am.l_pose|particle_cloud|tf|clock|cmd_vel|scan)$' > "$D.rec" 2>&1 & P=$!
  set +m
  src/sim/tools/run_suite.sh localization_drift scenario:=jerk_with_motion headless:=true foxglove:=false "log_dir:=$D" "$@" > "$D.console" 2>&1; rc=$?
  kill -INT $P; timeout 20 tail --pid=$P -f /dev/null || { echo 'recorder killed' >> "$D.rec"; kill -KILL $P; }
  python3 /evidence/extract.py "$D.bag" "$D.jsonl" > "$D.ext" 2>&1
  echo "bagged $i rc=$rc $(grep -m1 -oE '[0-9]/8 trials passed' "$D.console") ext: $(cut -c1-200 "$D.ext" | tail -1)" | tee -a /evidence/bagged/results.txt
done
