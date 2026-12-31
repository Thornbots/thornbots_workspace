#!/usr/bin/env bash
# Host-side nightly image build/test/push: docs/CI.md#nightly-tests.
set -euo pipefail
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
SRC="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$SRC"
# shellcheck source=.github/scripts/base_absent.sh
. "$SRC/.github/scripts/base_absent.sh"
ACM="$SRC/isaac_ros_common/scripts/agent_container.sh"
task_dir="$(mktemp -d /tmp/nightly-publish.XXXXXXXX)"
task="publish-$(basename "$task_dir" | tr '[:upper:].' '[:lower:]-')"
rmdir "$task_dir"
build_root="$(mktemp -d "$SRC/../robot-publish.XXXXXXXX")"
cleanup() {
    local rc=$?
    "$ACM" down "$task" || rc=1
    rm -rf "$build_root"
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP
colima status >/dev/null 2>&1 || colima start
export DOCKER_HOST="unix://$HOME/.colima/default/docker.sock"

# setup_workspace.sh writes above the workspace, so build in an isolated clone.
git clone --quiet --shared --no-checkout "$SRC" "$build_root/ws/src"
git -C "$build_root/ws/src" checkout --quiet --detach "$(git rev-parse HEAD)"
SRC="$build_root/ws/src"
cd "$SRC"
# Must match the image gitlinks pull_robot_image.sh checks, children included.
while read -r _ package; do
    case "$package" in sim|firmware|firmware/*) continue ;; esac
    git submodule update --init --recursive --checkout -- "$package"
done < <(git config --file .gitmodules --get-regexp '^submodule\..*\.path$')

docker builder prune -f --reserved-space 12GB
missing_bases=""
for base in $(DRY_RUN=1 bash isaac_ros_common/scripts/build_robot_image.sh | tail -n +2); do
    name="${base##*/}"
    cache="ghcr.io/thornbots/isaac-ros:base-${name%:latest}"
    if docker pull -q "$cache"; then
        # containerd can reuse snapshots without blobs; fetch them before the nvcr alias,
        # or BuildKit's export tries nvcr for a missing blob.
        digest="$(docker image inspect --format '{{index .RepoDigests 0}}' "$cache")"
        colima ssh -- sudo ctr -n moby content fetch --platform linux/arm64 "$digest"
        docker tag "$cache" "$base"
    else
        missing_bases="$missing_bases $base"
    fi
done
bash isaac_ros_common/scripts/build_robot_image.sh
names="$(DRY_RUN=1 bash isaac_ros_common/scripts/build_robot_image.sh)"
source_tag="${names%%$'\n'*}"
docker image inspect "$source_tag" >/dev/null
revision="$(git rev-parse HEAD)"
registry_tag="ghcr.io/thornbots/isaac-ros:sha-${revision}-arm64-jetpack"
docker tag "$source_tag" "$registry_tag"
echo "Robot image: $registry_tag (CLI image: $source_tag)"
"$ACM" up "$task" -w "$SRC" -i "$registry_tag"
ISAAC_ROS_CONTAINER="isaac-agent-$task" bash isaac_ros_common/scripts/dexec.sh -r -- /bin/bash -c '
    set -eo pipefail
    source /opt/ros/jazzy/setup.bash
    source /workspaces/ros2_ws/install/setup.bash
    cd /workspaces/ros2_ws
    colcon test --return-code-on-test-failure --event-handlers console_direct+
    colcon test-result --verbose'
echo 'In-image colcon test: PASS'
# A copy: the test container stays up (so Colima does) and already mounts $SRC.
overlay_ws="$build_root/overlay"
mkdir -p "$overlay_ws"
cp -R "$SRC" "$overlay_ws/src"
docker image inspect --format '{{.Id}}' "$registry_tag" > "$overlay_ws/.robot-image"
bash "$overlay_ws/src/isaac_ros_common/scripts/build_robot_overlay.sh"
echo 'Offline robot overlay build: PASS'
[ "${NIGHTLY_PUBLISH_PUSH:-1}" != 0 ] || { echo 'Push disabled; build and test only'; exit 0; }

push_tag() {
    local tag="$1" output rc
    rc=0
    output="$(docker push "$tag" 2>&1)" || rc=$?
    printf '%s\n' "$output"
    if [ "$rc" -ne 0 ]; then
        if printf '%s\n' "$output" | grep -Ei 'unauthorized|denied|authentication|forbidden|no basic auth|401|403' >/dev/null; then
            echo 'Publish auth failed: docker login ghcr.io with a write:packages token.'
        fi
        return "$rc"
    fi
}
for base in $missing_bases; do
    name="${base##*/}"
    cache="ghcr.io/thornbots/isaac-ros:base-${name%:latest}"
    base_absent "$cache" || continue
    docker tag "$base" "$cache"
    push_tag "$cache"
done
push_tag "$registry_tag"
branch_tag=ghcr.io/thornbots/isaac-ros:nightly-arm64-jetpack
docker tag "$registry_tag" "$branch_tag"
push_tag "$branch_tag"
# Best effort from here: never fail a finished publication.
while read -r tag; do
    case "$tag" in
        ghcr.io/thornbots/isaac-ros:sha-*-arm64-jetpack)
            [ "$tag" = "$registry_tag" ] || docker image rm "$tag" || echo "Kept $tag"
            ;;
    esac
done < <(docker image ls --format '{{.Repository}}:{{.Tag}}')
docker builder prune -f --reserved-space 12GB || echo 'Build cache prune failed'
docker image prune -f || echo 'Dangling image prune failed'
