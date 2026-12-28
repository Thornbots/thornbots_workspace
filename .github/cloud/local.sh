#!/bin/bash
# In-container: build the candidate and run every registered test.
set -o pipefail
WS=/workspaces/isaac_ros-dev
EV=/evidence
FW=$WS/src/firmware/MCBV3
export MCB_FIRMWARE_BINARY=$FW/MCB-project/build/sim/scons-release/MCB-project.elf
export ROS_LOCALHOST_ONLY=1 MAKEFLAGS=-j2 CMAKE_BUILD_PARALLEL_LEVEL=8
cd "$WS" || exit 1
P=(src/thornbots_pkg src/sim src/sentry_localization src/rf2o_laser_odometry
   src/ros2_dji_serial_bridge src/Realsense_ROI_Depth_Rectifier src/sllidar_ros2 src/nav_pkg
   src/robot_localization)
: > $EV/status.tsv
git config --global --add safe.directory '*'
step() {
    local name=$1 t0 rc
    shift
    t0=$(date +%s)
    "$@" > "$EV/$name.log" 2>&1
    rc=$?
    printf '%s\trc=%s\t%ss\n' "$name" "$rc" $(($(date +%s) - t0)) | tee -a $EV/status.tsv
    return $rc
}
firmware() { cd "$FW/MCB-project" && /opt/mcb-tools/bin/scons build-sim robot=sentry profile=release compiler-suffix=-14 -j4; }
build() {
    source /opt/ros/jazzy/setup.bash
    colcon build --base-paths "${P[@]}" --parallel-workers 2 --event-handlers console_direct+ \
        --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release
}
tests() {
    source /opt/ros/jazzy/setup.bash; source install/setup.bash
    colcon test --base-paths "${P[@]}" --packages-skip robot_localization \
        --event-handlers console_direct+ --return-code-on-test-failure
    local rc=$?
    ls build > $EV/packages.txt
    for d in build/*; do [ "$d" = build/robot_localization ] || colcon test-result --test-result-base "$d" --verbose; done > $EV/test-result.txt 2>&1 || rc=1
    return $rc
}
rl_tests() {
    source /opt/ros/jazzy/setup.bash; source install/setup.bash
    colcon test --base-paths "${P[@]}" --packages-select robot_localization \
        --event-handlers console_direct+ --return-code-on-test-failure
    local rc=$?
    colcon test-result --test-result-base build/robot_localization --verbose > $EV/rl-result.txt 2>&1
    return $rc
}
venv() { python3 -m venv /tmp/v && /tmp/v/bin/pip install -q -r src/.github/quality/requirements.txt -r src/docs/rules/rm2027/pdf-requirements.txt; }
host() { cd src && PATH=/tmp/v/bin:/opt/mcb-tools/bin:$PATH bash .github/scripts/test_host_packages.sh "$1" "$2"; }
quality() { cd src && PATH=/tmp/v/bin:$PATH /tmp/v/bin/python -m unittest discover -s .github/quality; }
scripts() { cd src && PATH=/tmp/v/bin:$PATH /tmp/v/bin/python -m unittest discover -s scripts/tests -p 'test_*.py'; }
fw_unit() { cd "$FW" && PATH=/opt/mcb-tools/bin:$PATH CXX=g++-14 bash tools/test_cpp.sh; }
fw_control() { cd "$FW" && PATH=/opt/mcb-tools/bin:$PATH CXX=g++-14 bash tools/test_control_sim.sh; }
fw_hosted() { cd "$FW" && PATH=/opt/mcb-tools/bin:$PATH CXX=g++-14 bash tools/test_hosted_cpp.sh; }

dpkg -l | grep -E 'gz-(sim|physics|sensors|transport)-vendor|nav2-amcl |rmw-fastrtps-cpp ' | awk '{print $2, $3}' > $EV/versions.txt
git -C src rev-parse HEAD >> $EV/versions.txt
step venv venv
# Independent groups run side by side; each step keeps its own log.
( (step host_startup host isaac-ros-startup startup)
  (step host_common host isaac_ros_common common)
  (step quality_unit quality)
  (step scripts_unit scripts) ) &
( (step firmware firmware); (step fw_unit fw_unit) & (step fw_control fw_control) & (step fw_hosted fw_hosted) & wait ) &
step build build; built=$?
wait
if [ $built -eq 0 ]; then
    (unset ROS_LOCALHOST_ONLY; export ROS_DOMAIN_ID=50; step rl_tests rl_tests)  # the setting breaks a diagnostics test
    (step tests tests)
    wait
fi
chown -R --reference=/workspaces/isaac_ros-dev/src/AGENTS.md "$FW" src/isaac-ros-startup src/isaac_ros_common 2>/dev/null
echo DONE >> $EV/status.tsv
