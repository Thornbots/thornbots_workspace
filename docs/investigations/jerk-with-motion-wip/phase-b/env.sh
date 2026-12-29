# shellcheck shell=bash disable=SC2034
R=$HOME/thornbots-agents/drift; export AGENT_JOB_ROOT=$R/jobs ISAAC_AGENT_GPU=none
IMAGE=thornbots-sim:snapshot-2026-09-11-amd64
PKGS=(thornbots_pkg sim sentry_localization rf2o_laser_odometry ros2_dji_serial_bridge Realsense_ROI_Depth_Rectifier sllidar_ros2 nav_pkg robot_localization)
AC=$R/sides/jerk-new/src/isaac_ros_common/scripts
up() { "$AC/agent_container.sh" up "drift-$1" -w "$R/sides/$1/src" -e "$R/out" -c 8 -m 16g -i "$IMAGE"; }
ex() { local s=$1; shift; ISAAC_ROS_CONTAINER=isaac-agent-drift-$s "$AC/dexec.sh" -- bash -c 'source /opt/ros/jazzy/setup.bash; [ ! -f install/setup.bash ] || source install/setup.bash; exec nice -n 10 "$@"' run_suite.sh "$@"; }
note() { echo "$(date '+%F %T') $* | load $(cut -d' ' -f1-3 /proc/loadavg) | free $(free -g | awk 'NR==2{print $7}')G | who $(who | awk '{print $1"@"$2}' | paste -sd,)" | tee -a "$R/out/host.txt"; }
