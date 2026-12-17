#!/usr/bin/env bash
# Run from the project root. The take owns its container, display and build.
set -eo pipefail

record() {
    local suite=$1
    local -a root=() options=() extra=()
    if (( EUID != 0 )); then root=(sudo -n); fi
    if [[ $suite == mcb_* ]]; then
        extra=(gcc-14 g++-14 python3-venv)
        options=(--backend hosted)
    fi
    unset DISPLAY XAUTHORITY
    "${root[@]}" apt-get update -qq
    "${root[@]}" env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ffmpeg wmctrl xdotool x11-utils python3-pil xvfb openbox "${extra[@]}"
    local paths=(src/{thornbots_pkg,sim,sentry_localization,rf2o_laser_odometry,ros2_dji_serial_bridge}
                 src/{Realsense_ROI_Depth_Rectifier,sllidar_ros2,nav_pkg,robot_localization})
    rosdep update --rosdistro jazzy
    rosdep install --from-paths "${paths[@]}" --ignore-src --rosdistro jazzy -y

    if [[ $suite == mcb_* ]]; then
        python3 -m venv /tmp/mcb-tools
        /tmp/mcb-tools/bin/pip install scons==4.11.1 pyelftools==0.32 Jinja2==3.1.6
        # SCons writes alongside sources; never write into the mounted checkout.
        tar -C src/firmware/MCBV3 --exclude=build --exclude=.git -cf - MCB-project taproot-scripts |
            tar -C /tmp -xf -
        export MCB_PROJECT=/tmp/MCB-project
        MCB_BUILD_JOBS=2 PATH="/tmp/mcb-tools/bin:$PATH" src/sim/tools/build_mcb_firmware.sh
        export MCB_FIRMWARE_BINARY="$MCB_PROJECT/build/sim/scons-release/MCB-project.elf"
        test -x "$MCB_FIRMWARE_BINARY"
    fi

    # A 4 GiB Colima VM cannot compile several ROS packages in parallel.
    MAKEFLAGS=-j1 CMAKE_BUILD_PARALLEL_LEVEL=1 colcon build --base-paths "${paths[@]}" --executor sequential \
        --cmake-args -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release \
        "-DCMAKE_CXX_FLAGS_RELEASE=-O1 -DNDEBUG"
    # shellcheck disable=SC1091
    source install/setup.bash
    echo "Recording $suite on a private virtual display..."
    python3 src/sim/tools/record_e2e.py capture "$suite" /evidence/take "${options[@]}"
    python3 src/sim/tools/record_e2e.py render /evidence/take "/evidence/$suite.mp4"
}

case ${1:-} in
    aim|tracking|ekf|localization_drift|mcb_parked|mcb_drive|mcb_match) suite=$1 ;;
    *) echo "Choose a supported sim suite." >&2; exit 2 ;;
esac
if [[ ! -f sim/tools/suite_summary.py || ! -x isaac_ros_common/scripts/agent_container.sh ]]; then
    echo "Run from a nightly workspace with initialized sim and isaac_ros_common." >&2
    exit 1
fi
if [[ $suite == mcb_* && ! -d firmware/MCBV3/taproot-scripts/scons-tools ]]; then
    echo "Initialize firmware/MCBV3 and its taproot-scripts submodule first." >&2
    exit 1
fi

mkdir -p "$HOME/Movies/Thornbots"
out=$(mktemp -d "$HOME/Movies/Thornbots/$suite-$(date +%Y%m%d-%H%M%S)-XXXXXX")
echo "Video and logs: $out"
isaac_ros_common/scripts/agent_container.sh run "video-${suite//_/-}-$$" -r -e "$out" -- \
    bash -eo pipefail -c "$(declare -f record); record \"\$1\"" video "$suite" 2>&1 | tee "$out/build.log"
test -s "$out/$suite.mp4"
echo "Saved $out/$suite.mp4"
