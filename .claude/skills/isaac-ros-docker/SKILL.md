---
name: isaac-ros-docker
description: Load to run, launch, attach to, drive, screenshot, rebuild, or troubleshoot the isaac_ros-dev Isaac ROS Docker container, and before running `docker exec`, `colcon build`, or `ros2 launch`/`run`/`topic` against it, even if the user never says "docker". Covers creating and removing your own per-agent container, `smoke.sh`, `dexec.sh`/`kill_launch.sh`, the two-workspace shadowing trap, and the DDS discovery profile.
---

# Isaac ROS Docker dev container (Jazzy)

Paths are relative to the workspace's `src/`. Image: `isaac_ros` -> `realsense` (both from
`isaac-ros-cli`) -> [`Dockerfile.thornbots`](../../../isaac_ros_common/docker/README.md); Ubuntu
24.04, Jazzy, Isaac ROS 4.6, Python 3.12. If something here disagrees with a script, the script is
right: read it, don't guess flags.

## Your own container

Every agent task makes its own container from an existing image and removes it when done, even on
failure. Never build an image (`isaac-ros activate`, `docker build`, `buildx bake`), and never stop,
restart or `rm` a container you did not create, above all the user's `isaac_ros_jazzy_container`
(name from `docker.run.container_name` in `isaac_ros_common/.isaac-ros-cli/config.yaml`) and the
frozen Humble `isaac_ros_dev-x86_64-container`.

```bash
ACM=isaac_ros_common/scripts/agent_container.sh
$ACM up my-task [-w SRC] [-e EVIDENCE_DIR] [-c CPUS] [-m MEM] [-i IMAGE]   # prints the env
export ISAAC_ROS_CONTAINER=isaac-agent-my-task   # dexec.sh, smoke.sh, kill_launch.sh use it
.claude/skills/isaac-ros-docker/smoke.sh
$ACM down my-task                                # removes container and its volumes
$ACM run my-task [opts] -- bash my-script.sh     # up, run, down, even on failure or SIGTERM
$ACM ls                                          # labelled containers and volumes
$ACM clean -t 6 -n                               # preview stale ones, every agent's
```

- Use `run` for anything scripted. After a separate `up`, the `down` is yours even after errors.
- **Never run `clean` without `-n`:** it removes other agents' idle containers and volumes too. Use
  `down` for your own task.
- Task names match `[a-z0-9][a-z0-9-]{0,39}`; the container is `isaac-agent-<task>`.
- Image: whatever the user's container runs, else the newest local `*thornbots*amd64`; on a Mac,
  `thornbots-mac`. `-i` overrides.

What the script enforces, so you don't have to:

- **Isolation:** a unique `ROS_DOMAIN_ID` (100-199 picked; `-d` accepts 2-232 if free) and
  `GZ_PARTITION=agent-<task>-<domain>`. sim's MCB PTY link is
  `/tmp/mcb_emulator_pty-<partition>-<domain>` in the container's own `/tmp`.
- **Network:** default bridge, private IPC, no published ports, not privileged. Remote DDS and
  Foxglove are off (`THORNBOTS_REMOTE_DDS=false`, `THORNBOTS_FOXGLOVE=false`). `up -F` turns on
  Foxglove; `up -T` turns on remote DDS on its own bridge (Colima only, not with `-n`).
- **Colima egress guard:** the VM drops bridged traffic to Tailscale's `100.64.0.0/10`
  (`THORNBOTS-AGENT` chain in `DOCKER-USER`, re-created by the `thornbots-agent-guard` unit). Without
  it a bridged container's discovery to the robots' Tailscale IPs hung the VM's NAT. Don't remove it.
- **Mounts:** only your worktree (`-w`, default the checkout holding the script) at
  `/workspaces/isaac_ros-dev/src`, optional `/evidence`, and per-task `build`/`install`/`log`
  volumes. It refuses the user's `$ISAAC_ROS_WS/src` and a worktree another agent container mounts.
  Git runs on the host.
- **CPU/memory:** unlimited unless `-c`/`-m` (or `ISAAC_AGENT_CPUS`/`ISAAC_AGENT_MEM`). Cap long
  benches so others keep their share. `ISAAC_AGENT_GPU=none` drops the NVIDIA runtime.
- **Mac mini (`blaises-mini`, Colima):** run the script from a checkout on the mini. `up` starts
  Colima; `down`, `clean` and the end of `run` stop it only when no container is left running.

Robot overlay builds use `build_robot_overlay.sh`, which calls `up` with `-p <artifact root>`
(persistent `build/install/log`), `-n` (no network), `-z` (clean environment) and `-r` (read-only
source) for checks. Never build the overlay while the robot's stack runs. See
[building the robots' image](../../../isaac_ros_common/docker/README.md#building-the-robots-image).

A person starting or rebuilding their own (non-agent) container: see
[Building](../../../isaac_ros_common/docker/README.md#building) and, on a Mac,
[`Dockerfile.mac`](../../../isaac_ros_common/docker/README.md#dockerfilemac). Robot images come
from GHCR; the dev image is built locally with `isaac-ros activate --build-local`.

## Running commands: `dexec.sh`

Never hand-roll `docker exec`. `dexec.sh` sources `/etc/bash.bashrc` with `PS1` set (it is
interactive-only and silently does nothing otherwise), then `ros2_ws`, then the
`isaac_ros-dev` overlay (which wins), re-asserts the container's domain and partition (older
images hardcode domain 1 in bashrc), applies the DDS profile, and runs as `admin` where it exists
so X11 apps work.

```bash
D=isaac_ros_common/scripts/dexec.sh
$D -- ros2 topic list
$D -r -- apt-get install -y ros-jazzy-foo          # as root
$D -w /some/dir -- ls                              # other workdir
$D -d -- ros2 launch sim sim.launch.py             # detached; log in the container's /tmp
isaac_ros_common/scripts/kill_launch.sh -l                     # list owned ROS launch/run roots
isaac_ros_common/scripts/kill_launch.sh <ros2-launch-pid>      # SIGINT that tree
isaac_ros_common/scripts/kill_launch.sh --match sim.launch.py  # SIGINT matching owned trees
```

- Stop launches only with `kill_launch.sh`, never `pkill`/`killall` or a loop over `ps`: orphaned
  children beside a relaunch give duplicate nodes. It refuses PID 1 and foreign processes
  ([safe launch stopping](../../../isaac_ros_common/README.md#safe-launch-stopping)).
- Take the PID from `kill_launch.sh -l`, not `ps | grep "ros2 launch"`, which also matches
  `dexec.sh`'s wrapper.
- **Never interpolate a file list into `dexec.sh -- bash -c "…"`.** Newlines become command
  separators and every path after the first runs as a command (sim's test wrappers are
  executable, so this once launched a sim stack). Use `find … -print0 | xargs -0 dexec.sh -- cmd`.
- Host `/tmp` is not the container's `/tmp`. Put helper scripts under the mounted `src/`.
- Run source-rewriting scripts (`ast`/`tokenize`) inside the container: host Python is newer than
  the container's 3.12 and can emit code 3.12 rejects.
- In a `while read` loop, give `dexec.sh` `< /dev/null`, or it eats the loop's input.

## Long jobs: start detached, wait once

Anything that can run past a minute (sim suites, benches, `install-sim.sh`, `agent_container.sh
run`, colcon over several packages) goes through [`scripts/agent_job.sh`](../../../scripts/agent_job.sh):

```bash
J=scripts/agent_job.sh
$J start aim-r1 -- isaac_ros_common/scripts/dexec.sh -- src/sim/tools/run_suite.sh aim
$J wait aim-r1                             # exit = job's rc; 124 after -t (540 s): wait again
$J wait aim-r1 -m 'accepted [0-9]' -c 4    # or return once the log matches 4 times
$J wait -f ~/evidence/host.log -m '^rc='   # a log written by something else
$J status; $J stop aim-r1                  # stop: SIGTERM to the host side only
```

- Run `dexec.sh` in the foreground inside the job, not `-d`: a detached log lands in the
  container's `/tmp`.
- For waits past 9 minutes, run `wait` with `run_in_background` and `t3_background_wait`, or a
  Monitor on the log. No `until grep; sleep` poll loops, and don't end the turn to idle.
- Job names are never reused; `~/.local/state/agent-jobs/<name>` keeps `cmd`, `log` and `rc`.
  `wait` returns 125 if the runner was SIGKILLed before writing `rc`, 1 if the job ended before
  `-m` matched.
- `stop` and `TaskStop` reach only the host side. Stop container processes with `kill_launch.sh`.

## Setting up a fresh container

The image leaves out `sim` and gz-sim (robots never run Gazebo). Before the first sim launch, run
once, as a long job (it installs a few hundred apt packages and builds `sim`):

```bash
scripts/agent_job.sh start sim-setup-my-task -- \
  isaac_ros_common/scripts/dexec.sh -r -- src/isaac_ros_common/docker/scripts/install-sim.sh
```

A foreground call that times out is SIGKILLed and leaves gz installed but `sim` unbuilt, which
fails later in unrelated-looking ways. Re-running is safe.

## Building, testing and which workspace wins

A fresh agent container has empty `build/` and `install/`. Start with `colcon build
--packages-up-to <pkg>` (`--packages-select` fails on missing dependencies), then iterate with
`--packages-select <pkg>`. Test with `colcon test --packages-select <pkg>`. Build the whole
workspace only for changes to shared interfaces.

### Two workspaces: `ros2_ws` silently shadows your `src/` edits

The image bakes eight packages into `/workspaces/ros2_ws` (directory vs. package names:
[table](../../../isaac_ros_common/docker/README.md#directory-name-vs-ros-package-name)); your
`src/` builds into `/workspaces/isaac_ros-dev`. Which copy runs depends on the entry point:

| Entry point | Sources | Resolves to |
|---|---|---|
| A plain shell (the user's terminal) | `/etc/bash.bashrc`: only `ros2_ws/install` | the baked snapshot |
| `dexec.sh` | bashrc, `ros2_ws`, then `isaac_ros-dev` (wins) | your `src/` build |

Nothing warns you. Before concluding an edit "had no effect", or trusting a measurement after an
edit, check through the entry point you will launch from:

```bash
dexec.sh -- ros2 pkg prefix sentry_localization
# /workspaces/ros2_ws/install/...       -> your src/ edit is NOT live
# /workspaces/isaac_ros-dev/install/... -> your src/ edit IS live
```

- A package built only in `isaac_ros-dev` (e.g. `sim`) is "not found" from a plain shell.
- The running image can lag `Dockerfile.thornbots`: its tag hashes only the Dockerfiles, not package
  sources. `dexec.sh -- ls /workspaces/ros2_ws/src` is the ground truth for what is baked in.
- `smoke.sh` step 4 prints the resolution for both entry points.
- The robot overlay avoids this: it builds against `/opt/ros/jazzy` only and startup sources only
  the overlay.

## Before and after any test or sim launch

```bash
.claude/skills/isaac-ros-docker/smoke.sh        # container, mount, env, resolution, graph, live session
.claude/skills/isaac-ros-docker/smoke.sh --sim  # + headless sim launch, /clock check, teardown
```

`smoke.sh` never creates a container. Its step 6 is the live-session check; by hand:

```bash
dexec.sh -- ps aux | grep -E 'gz sim|gz_server|slam_toolbox|amcl|map_server|ekf_filter_node|pose_translator|pose_emulator|ros2 launch' | grep -v grep
```

- A live session collides on topics and corrupts measurements without an error. If one is running
  and you didn't start it, **ask before touching it**.
- Afterwards stop what you started (`kill_launch.sh <pid>`; ad hoc C++ holds children in a
  `sim::LaunchTree`, whose destructor kills the process group) and re-run the check.
- sim launches with a GUI by default; tests take `headless:=true`. `smoke.sh --sim` passes
  `gui:=false`, which drops only the gz window: rviz has its own `rviz:=`.

## Never do

- Never stop, restart or `rm` a container you did not create.
- Never build an image; rebuilding the dev image is the user's call.
- Never mount or edit the user's shared `$ISAAC_ROS_WS/src`; use your own worktree.
- Delete only paths you created, by exact path, never a parent directory such as `~/workspaces`
  or a job root.
- Never kill a process you did not start, or use `pkill`/`killall` in a container.
- Never poll with sleep loops; use `agent_job.sh wait`.

## DDS and remote discovery

- Off by default everywhere (robot, sim, agent containers): `THORNBOTS_REMOTE_DDS=false`. Shells get
  a [loopback-only profile](../../../isaac_ros_common/docker/README.md#shell-discovery); launches use
  `thornbots_pkg`'s `fastdds_local.xml`. A shell and the stack it inspects must agree on remote DDS
  and `ROS_DOMAIN_ID`. Robot domains: sentry 7, standard 3, hero 1.
- List nodes with `ros2 node list --no-daemon --spin-time 10`; shorter waits give partial lists.
- `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` reaches only participant ids 0-31, and the stack has more
  than 32 participants: don't use it for the stack.
- Every node that `thornbots_pkg/launch/auto.launch.py` starts itself is UDP only, with
  `thornbots_pkg/config/fastdds_udp_only{,_local}.xml`: over shared memory, a respawned node can come
  back and receive nothing. The camera launch keeps shared memory for its pictures.
  `sentry_localization` does the same with its own diverged copy, `config/fastdds_no_shm{,_local}.xml`:
  change one, check the other.
- On a robot, logind must keep `RemoveIPC=no`, or Fast DDS shared memory is deleted and nodes stop
  hearing each other ([constraints](../../../isaac-ros-startup/README.md#constraints)).

### Cross-machine ROS 2 over Tailscale

Remote DDS on (`THORNBOTS_REMOTE_DDS=true` on both sides: robot `launch.env`, agent `up -T`, launch
`remote_dds:=true`) uses `/etc/fastdds/profile.xml`, from `isaac_ros_common/docker/fastdds_cable.xml`:
SIMPLE discovery plus the robots' Tailscale IPs as unicast initial peers. One side listing the other
is enough; both need the same `ROS_DOMAIN_ID`. A new robot needs its Tailscale IP added there.

- Keep `239.255.0.1` in `<initialPeersList>`: an explicit list replaces Fast DDS's default multicast
  peer, and local discovery breaks without it.
- `maxInitialPeersRange` is 32: at the default 4, remote participants past id 3 are never found.
  The stack can exceed 32 participants, so those past id 31 are not reached through the peers list.
- Keep messages over the link at or below 8,000 bytes
  ([payload limit](../../../isaac_ros_common/docker/README.md#remote-dds-payload-limit)).
- Test a link with [`scripts/dds_link_probe.py`](../../../scripts/dds_link_probe.py) in a ROS
  container on each machine, an unused domain and no robot peers:

```bash
python3 dds_link_probe.py profile fastdds_cable.xml /tmp/dds.xml --peer OTHER_TAILSCALE_IP
export ROS_DOMAIN_ID=157 FASTRTPS_DEFAULT_PROFILES_FILE=/tmp/dds.xml
python3 dds_link_probe.py run here there    # on the other machine: run there here
```

Profile changes need an image rebuild (the user's call) and `ros2 daemon stop && ros2 daemon start`.
`RMW_FASTRTPS_PUBLICATION_MODE` is not the cause of discovery failures; don't re-blame it.

## Symptom -> fix

- `ros2 topic list` nearly empty, `hz`/`echo` hang, a TF frame "does not exist" -> shell and stack
  disagree on `ROS_DOMAIN_ID` or remote DDS, or the shell skipped `dexec.sh`.
- Edit "had no effect" -> two workspaces: `ros2 pkg prefix <pkg>` through your entry point.
- `ros2 launch sim` can't find gz plugins, or `dexec.sh -- bash -c 'command -v gz'` is empty ->
  run `install-sim.sh`. `gz` is on `PATH` only after sourcing ROS, which `dexec.sh` does.
- No `nvidia-smi`/`libcuda.so.1`, gz headless segfaults in `Ogre2RenderEngine`, or rviz on
  `llvmpipe` -> the host's `/etc/cdi/nvidia.yaml` is stale. Ask the user to run
  `sudo nvidia-ctk cdi generate --output=/etc/cdi/nvidia.yaml`; re-run results taken meanwhile.
- rviz `Frame [map] does not exist` after a bare `ros2 launch sim sim.launch.py` -> by design:
  `auto.launch.py` owns TF.
- Nodes visible from another machine but not from a shell on the robot -> logind deleted the SHM
  files: compare `ls /dev/shm | grep -c fastrtps` with `grep -c fastrtps /proc/<pid>/maps`.
- Topics from another machine never arrive -> remote DDS is off by default; see above.
- `dexec.sh` says the container is not running -> set `ISAAC_ROS_CONTAINER`.
- GUI app "could not connect to display" -> it ran as root; use `dexec.sh` (runs as `admin`).
- Screenshot of a container GUI -> `~/.config/sway/screenshot-app.sh app <tag> RViz <out.png>`,
  twice: GL windows come back black the first time.
- Mac: no display; watch in Foxglove at `ws://<Mac tailscale IP>:8765` (`up -F`). If `docker`
  stops answering, re-run `isaac_ros_common/scripts/mac-keepalive.sh`; never kill its tmux session.
- "not a member of docker group" -> `sudo usermod -aG docker $USER && newgrp docker`.
