#!/bin/bash
# smoke.sh -- prove an Isaac ROS container is usable. Read-only by default.
#
# This script never starts a container or builds an image. Point it at your
# own agent container (SKILL.md: agent_container.sh up <task>, then
# `eval "$(agent_container.sh env <task>)"`); if that is not running it exits 1.
#
# Usage:
#   .claude/skills/isaac-ros-docker/smoke.sh            # checks only
#   .claude/skills/isaac-ros-docker/smoke.sh --sim      # + headless sim launch,
#                                                       # topic check, teardown
#
# Container name: isaac_ros_common/scripts/container.sh (same rule as dexec.sh).
set -uo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$(cd "$SKILL_DIR/../../../isaac_ros_common/scripts" && pwd)"
DEXEC="$SCRIPTS/dexec.sh"
KILL_LAUNCH="$SCRIPTS/kill_launch.sh"
source "$SCRIPTS/container.sh"
RUN_SIM=0
[ "${1:-}" = "--sim" ] && RUN_SIM=1

fail() { echo "FAIL: $*" >&2; exit 1; }
ok()   { echo "  ok: $*"; }

echo "== 1. container running?"
if [ "$(docker inspect -f '{{.State.Running}}' "$CONTAINER" 2>/dev/null)" != "true" ]; then
    echo "No container named '$CONTAINER' is running." >&2
    echo "Create your own: $SCRIPTS/agent_container.sh up <task>; export ISAAC_ROS_CONTAINER=isaac-agent-<task>" >&2
    exit 1
fi
ok "$CONTAINER up"
# Dockerfile.mac (docker/README.md) has no NVIDIA by design.
MAC=0
[ "$(docker inspect -f '{{.Config.Image}}' "$CONTAINER")" = thornbots-mac ] && MAC=1
if [ "$MAC" -eq 1 ]; then
    ok "Mac image: no NVIDIA, gz on llvmpipe, no display; watch in Foxglove"
else
# --gpus all through a stale /etc/cdi/nvidia.yaml mounts no driver libs.
docker exec "$CONTAINER" sh -c 'ldconfig -p | grep -q "libcuda.so.1 " || ls /usr/lib/*/tegra/libcuda.so.1' >/dev/null 2>&1 \
    || fail "no libcuda.so.1 in the container: the host's CDI spec is stale (SKILL.md: Troubleshooting)"
ok "NVIDIA driver libraries mounted"
fi

echo "== 2. bind mount is the workspace ROOT (build/ install/ log/ src/)"
docker inspect -f '{{range .Mounts}}{{.Source}} -> {{.Destination}}{{"\n"}}{{end}}' "$CONTAINER" | grep isaac_ros-dev
"$DEXEC" -- ls /workspaces/isaac_ros-dev | tr '\n' ' '; echo
"$DEXEC" -- test -d /workspaces/isaac_ros-dev/src || fail "no src/ in the mount (wrong -w for agent_container.sh, or ISAAC_ROS_WS wrong when isaac-ros activate ran?)"
ok "src/ present"
if [ -n "$(docker inspect -f '{{index .Config.Labels "thornbots.agent"}}' "$CONTAINER")" ]; then
    # Agent container: this checkout is mounted at .../src, build/install/log are its own volumes.
    WS_SRC="$(cd "$SKILL_DIR/../../.." && pwd -P)"
    MOUNT_SRC=$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/workspaces/isaac_ros-dev/src"}}{{.Source}}{{end}}{{end}}' "$CONTAINER")
    if [ "$MOUNT_SRC" = "$WS_SRC" ]; then
        ok "agent container mounts this checkout ($WS_SRC)"
    else
        echo "  WARN: mounts $MOUNT_SRC, not this checkout's $WS_SRC; edits here won't run there" >&2
    fi
else
    WS_ROOT="$(cd "$SKILL_DIR/../../../.." && pwd)"
    MOUNT_SRC=$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/workspaces/isaac_ros-dev"}}{{.Source}}{{end}}{{end}}' "$CONTAINER")
    if [ "$MOUNT_SRC" = "$WS_ROOT" ]; then
        ok "mount is this checkout's workspace ($WS_ROOT)"
    else
        echo "  WARN: mount is $MOUNT_SRC, not this checkout's $WS_ROOT; edits here won't run there" >&2
    fi
fi

echo "== 3. env parity through dexec.sh (bare 'docker exec' gets none of this)"
"$DEXEC" -- bash -c 'echo "  user=$(whoami) ROS_DOMAIN_ID=$ROS_DOMAIN_ID GZ_PARTITION=$GZ_PARTITION RMW=$RMW_IMPLEMENTATION"
echo "  MCB PTY link: /tmp/mcb_emulator_pty-$GZ_PARTITION-$ROS_DOMAIN_ID"
echo "  FASTRTPS_DEFAULT_PROFILES_FILE=$FASTRTPS_DEFAULT_PROFILES_FILE DISPLAY=$DISPLAY"' \
    || fail "dexec.sh env probe failed"

echo "== 4. which workspace each package resolves to (see SKILL.md: Two workspaces)"
printf '  %-22s %-42s %s\n' PACKAGE 'dexec.sh (your src/ edits win)' 'user terminal (bashrc only)'
for p in sim thornbots_pkg sentry_localization sllidar_ros2; do
    a=$("$DEXEC" -- ros2 pkg prefix "$p" 2>&1 | tail -1)
    b=$(docker exec -u "$CONTAINER_USER" "$CONTAINER" bash -c \
        "export PS1='\$ '; source /etc/bash.bashrc >/dev/null; ros2 pkg prefix $p" 2>&1 | tail -1)
    printf '  %-22s %-42s %s\n' "$p" "$a" "$b"
done

echo "== 5. ROS graph reachable"
"$DEXEC" -- ros2 topic list || fail "ros2 topic list failed"

echo "== 6. nothing already running (do not kill what you did not start)"
LIVE=$("$DEXEC" -- ps aux | grep -E 'gz sim|gz_server|slam_toolbox|amcl|map_server|ekf_filter_node|pose_translator|pose_emulator|ros2 launch' | grep -v grep)
if [ -n "$LIVE" ]; then
    echo "$LIVE"
    echo "  ^ a session is already live. Do not touch what you did not start; in the user's container, ask." >&2
    [ "$RUN_SIM" -eq 1 ] && fail "refusing to launch sim on top of a live session"
else
    ok "clean"
fi

[ "$RUN_SIM" -eq 0 ] && { echo "== done (pass --sim to also launch the sim stack)"; exit 0; }

echo "== 7. gz-sim installed? (fresh containers need install-sim.sh)"
# dexec.sh sources ROS first: Jazzy's gz is on PATH only after that.
if ! "$DEXEC" -- bash -c 'command -v gz' >/dev/null 2>&1; then
    echo "  gz missing. Run this ONCE per container, backgrounded -- it pulls" >&2
    echo "  a few hundred apt packages and takes minutes, and a foreground timeout that" >&2
    echo "  kills it leaves apt done but sim unbuilt:" >&2
    echo "    $DEXEC -r -- src/isaac_ros_common/docker/scripts/install-sim.sh" >&2
    exit 1
fi
ok "gz-sim present"

echo "== 8. launch sim headless, detached"
# Runs under the baked DDS profile on purpose: local discovery must work with
# it.
NOPROFILE=''
"$DEXEC" -- bash -c "$NOPROFILE ros2 daemon stop" >/dev/null 2>&1
LAUNCHED=$("$DEXEC" -d -- bash -c "$NOPROFILE exec ros2 launch sim sim.launch.py gui:=false")
echo "$LAUNCHED"
LOG=$(printf '%s\n' "$LAUNCHED" | sed -n 's/.*(log: \(.*\))$/\1/p')
echo "   waiting for /clock (rviz opens on the user's display)..."
# A message, not a topic name: only a stepping gz server publishes one.
CLOCK=0
for i in $(seq 1 30); do
    sleep 2
    "$DEXEC" -- bash -c "$NOPROFILE timeout 5 ros2 topic echo --once /clock rosgraph_msgs/msg/Clock" \
        >/dev/null 2>&1 && { CLOCK=1; break; }
    # Give up early once the launch has had time to appear and is gone.
    [ "$i" -lt 5 ] || "$KILL_LAUNCH" -l | grep -q 'ros2 launch' || break
done
"$DEXEC" -- bash -c "$NOPROFILE ros2 topic list"

echo "== 9. teardown (kill_launch.sh, never pkill)"
PID=$("$KILL_LAUNCH" -l | awk '/ros2 launch/ {print $1; exit}')
if [ -n "$PID" ]; then
    "$KILL_LAUNCH" "$PID"
    sleep 3
    "$KILL_LAUNCH" -l
fi
if [ "$CLOCK" -ne 1 ] || [ -z "$PID" ]; then
    echo "--- last lines of $LOG (in $CONTAINER)" >&2
    "$DEXEC" -- tail -n 40 "$LOG" >&2
    [ "$CLOCK" -eq 1 ] || echo "  no /clock message: the sim never started" >&2
    [ -n "$PID" ] || echo "  no ros2 launch root: the launch exited" >&2
    fail "sim smoke test failed; launch log: $LOG in $CONTAINER"
fi
ok "/clock publishing"
echo "== done"
