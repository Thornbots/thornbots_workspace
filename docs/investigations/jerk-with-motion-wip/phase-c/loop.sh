#!/bin/bash
# sim#201 step 3: max_speed 6 (b6) against B, max_good_speed 12 (b12); same tree otherwise. Fixed plan, no reruns.
source "$(dirname "$0")/env.sh"; B=$R/bin
"$R/sides/b6/src/scripts/agent_job.sh" wait bbuild -t 2400 -p 1200 | tail -2
grep -q 'build b6 rc=0' "$R/out/host.txt" || exit 1
up b12 >/dev/null || exit 1
for v in build install; do docker run --rm --label thornbots.agent-helper=drift --cpus 4 --memory 2g -v "isaac-agent-drift-b6-$v:/a:ro" -v "isaac-agent-drift-b12-$v:/b" --entrypoint bash "$IMAGE" -c 'cp -a /a/. /b/' || exit 1; done
ex b12 rm -rf build/rf2o_laser_odometry install/rf2o_laser_odometry build/sentry_localization install/sentry_localization
ex b12 env MAKEFLAGS=-j8 colcon build --base-paths "${PKGS[@]/#/src/}" --packages-select rf2o_laser_odometry sentry_localization --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release > "$R/out/build-b12.log" 2>&1; rc=$?
note "build b12 rc=$rc"; [ $rc = 0 ] || exit 1
val() { docker run --rm --network none --cpus 1 --memory 1g -v "isaac-agent-drift-$1-install:/workspaces/isaac_ros-dev/install:ro" --entrypoint bash "$IMAGE" -c 'cd /workspaces/isaac_ros-dev; source /opt/ros/jazzy/setup.bash; source install/setup.bash; export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST; ros2 run rf2o_laser_odometry rf2o_laser_odometry_node --ros-args -r __node:=rf2o_laser_odometry --params-file install/sentry_localization/share/sentry_localization/config/rf2o.yaml >/dev/null 2>&1 & sleep 5; for p in max_speed max_good_speed; do ros2 param get /rf2o_laser_odometry $p; done' 2>&1 | tr '\n' ' '; }
for s in b6 b12; do echo "$s $(val $s)"; done | tee "$R/out/sides-c.txt"
grep -q '^b6 .*6.0.*not set' "$R/out/sides-c.txt" && grep -q '^b12 .*6.0.*12.0' "$R/out/sides-c.txt" || { echo "WRONG SIDES"; exit 1; }
"$B/abc.sh" jerk_with_motion 1 30 b6 b12 real_time_factor:=2.2; echo JERK DONE
"$B/abc.sh" reboot_while_driving 1 3 b6 b12 real_time_factor:=2.2
"$B/abc.sh" ekf 1 3 b6 b12 real_time_factor:=2.2; echo SHORT DONE
"$B/abc.sh" all 1 6 b6 b12 real_time_factor:=2.2
note "loop end"
