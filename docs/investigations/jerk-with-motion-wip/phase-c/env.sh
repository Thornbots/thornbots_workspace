# shellcheck shell=bash disable=SC2034
R=$HOME/thornbots-agents/jerk201; export AGENT_JOB_ROOT=$R/jobs ISAAC_AGENT_GPU=none
IMAGE=thornbots-sim:snapshot-2026-09-11-amd64; C=isaac-agent-jerk201
PKGS=(thornbots_pkg sim sentry_localization rf2o_laser_odometry ros2_dji_serial_bridge Realsense_ROI_Depth_Rectifier sllidar_ros2 nav_pkg robot_localization)
AC=$R/now/src/isaac_ros_common/scripts
ex() { ISAAC_ROS_CONTAINER=$C "$AC/dexec.sh" -- bash -c 'source /opt/ros/jazzy/setup.bash; [ ! -f install/setup.bash ] || source install/setup.bash; exec nice -n 10 "$@"' run_suite.sh "$@"; }
note() { echo "$(date '+%F %T') $* | load $(cut -d' ' -f1-3 /proc/loadavg) | free $(free -g | awk 'NR==2{print $7}')G | who $(who | awk '{print $1"@"$2}' | paste -sd,)" | tee -a "$R/out/host.txt"; }
