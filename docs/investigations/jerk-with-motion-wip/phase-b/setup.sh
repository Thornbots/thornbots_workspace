#!/bin/bash
# setup.sh SIDE [PKG=REF ...]: stage nightly plus the given package refs in $B/SIDE/src, start
# container isaac-agent-SIDE with $OUT at /evidence, and build. Remove it with
# agent_container.sh down SIDE, then git worktree remove $B/SIDE/src.
set -euo pipefail
W=${W:?workspace checkout} B=${B:?stage directory} OUT=${OUT:?results directory}
IMAGE=${IMAGE:-ghcr.io/thornbots/isaac-ros:ros-ci-49aaa6dadd5cd392c681e76a-amd64}
SIDE=$1; shift
PKGS=(thornbots_pkg sim sentry_localization rf2o_laser_odometry ros2_dji_serial_bridge
  Realsense_ROI_Depth_Rectifier sllidar_ros2 nav_pkg robot_localization)
mkdir -p "$OUT" "$B/$SIDE"
git -C "$W" worktree add --detach "$B/$SIDE/src" origin/nightly
cd "$B/$SIDE/src"
git submodule update --init isaac_ros_common "${PKGS[@]}"
for pin in "$@"; do
  git -C "${pin%%=*}" fetch -q origin "${pin#*=}"
  git -C "${pin%%=*}" checkout -q --detach FETCH_HEAD
done
git submodule status "${PKGS[@]}" | tee "$OUT/$SIDE-pins.txt"
isaac_ros_common/scripts/agent_container.sh up "$SIDE" -w "$PWD" -e "$OUT" -c "${CPUS:-6}" -i "$IMAGE"
ISAAC_ROS_CONTAINER=isaac-agent-$SIDE isaac_ros_common/scripts/dexec.sh -- env MAKEFLAGS=-j3 \
  colcon build --base-paths "${PKGS[@]/#/src/}" --parallel-workers 2 \
  --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release
