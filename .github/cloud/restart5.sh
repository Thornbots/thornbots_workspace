#!/bin/bash
# Rerun the wall-clock-paced localization restart tests five times.
cd /workspaces/isaac_ros-dev; export ROS_LOCALHOST_ONLY=1 rc=0
source /opt/ros/jazzy/setup.bash; source install/setup.bash
for i in 1 2 3 4 5; do
  ctest --test-dir build/sentry_localization -R '^test_restart_continuity$' --verbose > /evidence/restart-$i.log 2>&1; r=$?
  [ $r = 0 ] || rc=1; echo "RESULT restart $i rc=$r $(grep -oE '[0-9]+ (passed|failed)[^=]*' /evidence/restart-$i.log | tail -1)" | tee -a /evidence/repeats.txt
done; exit $rc
