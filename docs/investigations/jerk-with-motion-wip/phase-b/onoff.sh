#!/bin/bash
# In-container: record one ekf run's inputs, then replay them into rf2o with the restart rule
# on, on, off, off. onoff.sh PREFIX. "on" twice shows whether replay itself repeats exactly.
source /opt/ros/jazzy/setup.bash; source install/setup.bash
D=/evidence/onoff-$1; rm -rf "$D"; mkdir -p "$D"
set -m  # else background jobs ignore SIGINT
rec() { ros2 bag record -s mcap -o "$1" -e "$2" > "$1.log" 2>&1 & REC=$!; }
end() { kill -INT "$1"; timeout 20 tail --pid="$1" -f /dev/null || kill -KILL "$1"; }
rec "$D/in" '^/(clock|tf|tf_static|odom|scan|scan_odom)$'
src/sim/tools/run_suite.sh ekf headless:=true foxglove:=false "log_dir:=$D/suite" > "$D/suite.console" 2>&1 &
S=$!
for _ in $(seq 60); do
  kill -0 $S 2>/dev/null || break
  timeout 8 ros2 param dump /rf2o_laser_odometry > "$D/params.yaml" 2>/dev/null && grep -q max_speed "$D/params.yaml" && break
  sleep 0.5
done
wait $S; echo "suite rc=$?"; end $REC
for run in on1 on2 off1 off2; do
  sed "s/reject_odom_steps: .*/reject_odom_steps: $([[ $run == on* ]] && echo true || echo false)/" "$D/params.yaml" > "$D/$run.yaml"
  grep -q "reject_odom_steps: $([[ $run == on* ]] && echo true || echo false)" "$D/$run.yaml" || { echo "no switch in $run.yaml"; exit 1; }
  install/rf2o_laser_odometry/lib/rf2o_laser_odometry/rf2o_laser_odometry_node --ros-args -r __node:=rf2o_laser_odometry --params-file "$D/$run.yaml" > "$D/$run.node" 2>&1 & N=$!
  rec "$D/$run" '^/scan_odom$'
  sleep 3
  ros2 bag play "$D/in" --topics /clock /tf /tf_static /odom /scan --delay 2 > "$D/$run.play" 2>&1
  sleep 2; end $N; end $REC
done
python3 /evidence/onoff_cmp.py "$D"
