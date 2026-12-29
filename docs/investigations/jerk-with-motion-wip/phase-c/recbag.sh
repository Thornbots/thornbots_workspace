#!/bin/bash
# In-container: recbag.sh OUT FIRST LAST launch-args: drift runs with a bag, truth and TF included.
source /opt/ros/jazzy/setup.bash; source install/setup.bash
O=/evidence/$1 A=$2 Z=$3; shift 3; mkdir -p "$O"
for i in $(seq "$A" "$Z"); do D=$O/$i; rm -rf "$D" "$D".*
  set -m
  ros2 bag record -s mcap -o "$D.bag" -e '^/(sim/raw_odom|odom|scan_odom|scan_odom/quality|tf|tf_static|clock|scan)$' > "$D.rec" 2>&1 & P=$!
  set +m
  src/sim/tools/run_suite.sh localization_drift headless:=true foxglove:=false "log_dir:=$D" "$@" > "$D.console" 2>&1; rc=$?
  kill -INT $P; timeout 20 tail --pid=$P -f /dev/null || kill -KILL $P
  echo "$(basename "$O") $i rc=$rc" | tee -a "$O/results.txt"
done
