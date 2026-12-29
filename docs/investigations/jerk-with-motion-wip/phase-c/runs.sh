#!/bin/bash
# sim#201 step 3: max_speed 6 (b6) against B, max_good_speed 12 (b12); same tree otherwise. Fixed plan, no reruns.
source "$(dirname "$0")/env.sh"; B=$R/bin
val() { docker run --rm --network none --cpus 1 --memory 1g -v "isaac-agent-drift-$1-install:/workspaces/isaac_ros-dev/install:ro" --entrypoint bash "$IMAGE" -c 'cd /workspaces/isaac_ros-dev; source /opt/ros/jazzy/setup.bash; source install/setup.bash; export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST; ros2 run rf2o_laser_odometry rf2o_laser_odometry_node --ros-args -r __node:=rf2o_laser_odometry --params-file install/sentry_localization/share/sentry_localization/config/rf2o.yaml >/dev/null 2>&1 & sleep 5; ros2 param list /rf2o_laser_odometry >/dev/null; sleep 1; for p in max_speed max_good_speed; do ros2 param get /rf2o_laser_odometry $p; done' 2>&1 | tr '\n' ' '; }
for s in b6 b12; do echo "$s $(val $s)"; done | tee "$R/out/sides-c.txt"
grep -q '^b6 .*6.0.*not set' "$R/out/sides-c.txt" && grep -q '^b12 .*6.0.*12.0' "$R/out/sides-c.txt" || { echo "WRONG SIDES"; exit 1; }
"$B/abc.sh" jerk_with_motion 1 30 b6 b12 real_time_factor:=2.2; echo JERK DONE
"$B/abc.sh" reboot_while_driving 1 3 b6 b12 real_time_factor:=2.2
"$B/abc.sh" ekf 1 3 b6 b12 real_time_factor:=2.2; echo SHORT DONE
"$B/abc.sh" all 1 6 b6 b12 real_time_factor:=2.2
note "loop end"
