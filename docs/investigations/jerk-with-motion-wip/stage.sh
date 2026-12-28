#!/bin/bash
# Clone one side: stage.sh NAME [pkg=ref ...]; default ref is each package's nightly.
set -e
B=${JERK_DIR:?set JERK_DIR}; mkdir -p $B/$1/src $B/out; cd $B/$1/src
declare -A R; for a in "${@:2}"; do R[${a%%=*}]=${a#*=}; done
for p in thornbots_pkg sim sentry_localization rf2o_laser_odometry ros2_dji_serial_bridge Realsense_ROI_Depth_Rectifier sllidar_ros2 nav_pkg robot_localization; do
  [ -d $p ] || git clone -q https://github.com/Thornbots/$p $p
  git -C $p fetch -q origin; git -C $p checkout -q --detach ${R[$p]:-origin/nightly}
  echo "$p $(git -C $p rev-parse HEAD)"
done | tee ../pins.txt
