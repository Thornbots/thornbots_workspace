#!/bin/bash
source /opt/ros/jazzy/setup.bash
MAKEFLAGS=-j3 colcon build --base-paths src/robot_localization --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release > /out/build-diag.log 2>&1 || { tail -30 /out/build-diag.log; exit 1; }
source install/setup.bash
colcon test --packages-select robot_localization --ctest-args -R 'cpplint|uncrustify|cppcheck|lint_cmake' >> /out/build-diag.log 2>&1
colcon test-result --test-result-base build/robot_localization --verbose
