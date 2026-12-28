#!/bin/bash
# In-container: runs.sh LABEL FIRST LAST SCENARIO BAG(0|1) [launch args]
source /opt/ros/jazzy/setup.bash; source install/setup.bash
L=$1; A=$2; Z=$3; S=$4; BAG=$5; shift 5
for i in $(seq $A $Z); do
  D=/out/$L-$i; rm -rf $D $D.bag
  if [ $BAG = 1 ]; then
    # Not "amcl" in the command line: run_suite.sh takes that for a live stack.
    set -m  # else a background job ignores SIGINT
    ros2 bag record -s mcap -o $D.bag -e '^/(sim/raw_odom|odom|scan_odom|scan_odom/quality|localization/scan_odom|localization/odom|am.l_pose|particle_cloud|tf|clock|cmd_vel|scan)$' > $D.rec 2>&1 & P=$!
    set +m
  fi
  ARGS=(); [ "$S" = all ] || ARGS+=("scenario:=$S")
  src/sim/tools/run_suite.sh localization_drift "${ARGS[@]}" headless:=true foxglove:=false log_dir:=$D "$@" > $D.console 2>&1; rc=$?
  if [ $BAG = 1 ]; then kill -INT $P; timeout 20 tail --pid=$P -f /dev/null || { echo 'recorder killed' >> $D.rec; kill -KILL $P; }; python3 /out/extract.py $D.bag $D.jsonl > $D.ext 2>&1; fi
  echo "RESULT $L $i rc=$rc $(grep -m1 -oE 'jerk_with_motion: [0-9]/8' $D.console) rtf=$(awk '/tests-1\]   total/ {print $NF}' $D.console)" | tee -a /out/results-$L.txt
done
