#!/bin/bash
# In-container helpers for the candidate/baseline comparison: inner2.sh PHASE [ARGS]
set -o pipefail
cd /workspaces/isaac_ros-dev || exit 1
EV=/evidence
P=(src/thornbots_pkg src/sim src/sentry_localization src/rf2o_laser_odometry
   src/ros2_dji_serial_bridge src/Realsense_ROI_Depth_Rectifier src/sllidar_ros2 src/nav_pkg
   src/robot_localization)
export MAKEFLAGS=-j2 ROS_LOCALHOST_ONLY=1
unset AMENT_PREFIX_PATH CMAKE_PREFIX_PATH COLCON_PREFIX_PATH
source /opt/ros/jazzy/setup.bash
case $1 in
build)
    colcon build --base-paths "${P[@]}" --parallel-workers 2 --cmake-args -DBUILD_TESTING=ON \
        -DCMAKE_BUILD_TYPE=Release ;;
stock) # upstream 3.8.3, exported by the driver to /evidence/stock-src
    colcon --log-base /tmp/stock/log build --base-paths $EV/stock-src --build-base /tmp/stock/build \
        --install-base /tmp/stock/install --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release ;;
ekfdiag) # fork|stock: five runs each with localhost-only on and off
    if [ "$2" = stock ]; then B=/tmp/stock/build/robot_localization; source /tmp/stock/install/setup.bash
    else B=$PWD/build/robot_localization; source install/setup.bash; fi
    for mode in on off; do
        if [ $mode = on ]; then export ROS_LOCALHOST_ONLY=1
        else unset ROS_LOCALHOST_ONLY ROS_AUTOMATIC_DISCOVERY_RANGE; fi
        for i in 1 2 3 4 5; do
            log=$EV/ekfdiag-$2-$mode-$i.log
            ctest --test-dir "$B" -R '^test_filter_base_diagnostics_timestamps$' --verbose > "$log" 2>&1
            echo "$2 localhost_only=$mode run=$i rc=$? $(grep -oE '\[ +(OK|FAILED) +\] Filter[A-Za-z.]+' "$log" | sort -u | tr '\n' ' ') load=$(cut -d' ' -f1 /proc/loadavg)"
        done
    done ;;
drift)
    source install/setup.bash
    src/sim/tools/run_suite.sh localization_drift headless:=true foxglove:=false log_dir:=$EV/drift-$2 \
        > $EV/drift-$2.console 2>&1 ;;
esac
