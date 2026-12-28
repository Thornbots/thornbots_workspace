#!/bin/bash
# In-container: suite.sh NAME SUITE [ARGS]; needs the workspace built by local.sh.
set -o pipefail
cd /workspaces/isaac_ros-dev || exit 1
name=$1 suite=$2; shift 2
export MCB_FIRMWARE_BINARY=$PWD/src/firmware/MCBV3/MCB-project/build/sim/scons-release/MCB-project.elf
export SIM_BUILD_REVISIONS=$PWD/revisions.json ROS_LOCALHOST_ONLY=1
source /opt/ros/jazzy/setup.bash; source install/setup.bash
O=/evidence/$name; mkdir -p "$O"; rc=0
if [ "$suite" = mcb_physics ]; then
  SIM_MCB_BACKEND=hosted ros2 run sim mcb_physics_suite > "$O/console.log" 2>&1 || rc=$?
else
  src/sim/tools/run_suite.sh "$suite" headless:=true foxglove:=false "$@" log_dir:="$O/run" > "$O/console.log" 2>&1 || rc=$?
fi
echo "$name rc=$rc" | tee -a /evidence/suites.txt
exit $rc
