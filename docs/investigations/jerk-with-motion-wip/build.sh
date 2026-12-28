#!/bin/bash
# In-container build of the workspace mounted at the current directory.
set -o pipefail
source /opt/ros/jazzy/setup.bash
ros2 bag record --help > /dev/null && echo "bag ok"
MAKEFLAGS=-j3 colcon build --base-paths src/* --parallel-workers 2 --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release > /out/build-$1.log 2>&1
rc=$?; tail -5 /out/build-$1.log; exit $rc
