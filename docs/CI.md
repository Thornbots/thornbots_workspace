# CI and robot images

`nightly` integrates package changes; `main` receives promoted releases. Workspace CI runs on pushes
and PRs into `main` and `nightly` and on dispatch. Package CI runs only for `main` and dispatch, so
package authors run the [local checks](#local-checks-for-prs-into-nightly) before merging into
`nightly`. The [nightly tests](#nightly-tests) run on the Mac mini. All `.gitmodules` entries track
`nightly`, with exact gitlink pins.

| Repositories | Automatic validation |
| --- | --- |
| Workspace and packages | Ruff, ShellCheck, targeted C++ lint, XML/YAML parsing, actionlint; [checker tests](../.github/quality/test_check.py) |
| Workspace and eight portable ROS packages | Ubuntu 24.04/Jazzy build and registered colcon tests |
| Workspace and isaac-ros-startup | Native CMake/CTest [log and CUDA-probe tests](../isaac-ros-startup/tests) |
| Workspace and isaac_ros_common | [Subprocess](../isaac_ros_common/isaac_common_py/tests) and [robot-image helper](../isaac_ros_common/tests) tests |
| Workspace | Native arm64 robot-image build and package tests |
| Workspace, covering bumped package commits | [Repository policy](#repository-policy) and its [tests](../.github/quality/test_policy.py) |
| MCBV3 | ARM builds for infantry, hero and sentry in every sysid mode, hosted control/UART tests, on `main` pushes and PRs into `main` |

The portable packages are thornbots_pkg, sim, sentry_localization, rf2o_laser_odometry,
ros2_dji_serial_bridge, Realsense_ROI_Depth_Rectifier, sllidar_ros2 and nav_pkg.

- Package workflows pin reusable tooling to an immutable workspace commit, and `workspace-ref` pins
  the dependency workspace. When integrated interfaces change, refresh `workspace-ref` in all eight
  package workflows; updating workspace `nightly` alone does not move it. Change tooling pins only
  when the tooling changes, and then move workflow references and their `tooling-ref` inputs
  together. A package `ros.yml` job with [content keys](#warm-portable-ros-ci) should pass
  `tooling-ref`; otherwise its scripts come from `workspace-ref`.
- The `robot_localization` fork has no workflow. Run its suite locally (`colcon test
  --packages-select robot_localization`; `test_filter_base_diagnostics_timestamps` also fails on
  stock 3.8.3). Workspace and nightly runs build it but skip its tests. It is not in the robot image
  or overlay, so robots keep apt 3.8.3.

## Local checks for PRs into nightly

In each changed package repo, and for anything workspace CI doesn't cover:

- Python 3.12 venv with `.github/quality/requirements.txt`: `python .github/quality/check.py` and
  `actionlint -shellcheck=""`; checker changes also need
  `python -m unittest discover -s .github/quality -v`.
- ROS packages: `colcon build` and `colcon test --packages-select <pkg>` in your own
  [agent container](../.claude/skills/isaac-ros-docker/SKILL.md#your-own-container).
- MCBV3: the tests in its [Continuous integration](../firmware/MCBV3/README.md#continuous-integration)
  section.
- Optional GitHub run on a pushed branch: `gh workflow run CI -R Thornbots/<repo> --ref <branch>`.
- A PR that changes a sim suite: [record a suite video](../sim/README.md#record-a-suite-video).

## Coordinated package integration

Push package feature branches first, then a workspace branch that bumps their gitlinks. Open PRs into
`nightly`; the workspace PR states the package merge order. Merge package PRs first with merge
commits, which keep the pinned heads reachable; re-pin only if a squash or rebase changes the SHA.
Then merge the workspace PR. Workspace merges never push or merge package branches.

## Warm portable ROS CI

[ros_ci.py](../.github/scripts/ros_ci.py) keys each portable package by its git tree, its workspace
dependencies' keys, the CI image tag, `ros.yml` and the CI scripts; sim also hashes the
`firmware/MCBV3` gitlink. A change re-keys the package and its dependents.

- A cached pass for exactly these keys: `ros / portable` only plans and looks it up.
- Otherwise it restores the newest install tree and, [in the CI image](../.github/scripts/ros_ci_container.sh),
  rebuilds and tests every package whose key is new or unpassed. Failed tests save a partial key; only
  a full pass saves the exact key.
- The CI image `ghcr.io/thornbots/isaac-ros:ros-ci-<hash>-amd64` hashes its
  [Dockerfile](../.github/ros-ci/Dockerfile) and the external rosdep keys. Pushes and dispatches publish
  a missing tag; PRs pull it, or build it locally (dispatch CI on the branch to publish it). Bump its
  `REFRESH` argument to take newer apt packages.
- Host helper suites skip the same way when package pin, tooling and runner image match a cached pass.
- Caches written by a PR are scoped to its merge ref; fork PRs cannot seed caches for other refs.

## Validation boundaries

- ROS CI runs registered unit tests; sim's integration suites are excluded (the nightly runs two).
- Workspace ROS CI builds the pinned hosted sentry firmware (GCC 14) before sim's UART and ROS-bridge
  tests and fails if it produces no executable. Package-only jobs omit it and may skip those cases.
- No job flashes firmware or deploys to a robot. Nothing validates motor dynamics, STM32 timing,
  camera capture or GPU inference.
- GPU/CUDA Isaac packages and the YOLO bridge use the manual `ROS Jazzy` workflow on the
  `isaac-ros-jazzy` runner (`isaac-ros-ci` environment, `ISAAC_ROS_CI_UNDERLAY` = an Isaac ROS 4.6
  install with `setup.bash`). Each run deletes the runner's `ws`.

## Repository policy

[policy.py](../.github/quality/policy.py) checks every commit new to a range, in the workspace and in
the package ranges its changed gitlinks newly cover:

- Gitlinks fast-forward from every parent's pin, so a stale checkout cannot rewind another change's
  bump. A new gitlink's imported history is trusted; later bumps are checked from its first pin.
- First-party top-level `.msg` files declare `std_msgs/Header header` with a comment mentioning
  `stamp`. Vendored and NVIDIA `isaac_ros_*_interfaces` are excluded.

Ranges are PR base to head and push `before` to `after`; new branches, manual runs and unreachable
`before` check everything not on `origin/main` or `origin/nightly`. History reachable from
[reviewed_history](../.github/quality/reviewed_history) is skipped; it is read from the base, and a
change may only add lines for gitlinks the base does not pin. To import new upstream history into an
existing package, first land a policy-only change adding its line, then the bump. CI runs `policy.py`
from the base revision, so a change cannot weaken the checker that judges it.

Hooks: `python3 scripts/install_policy_hooks.py --recursive` sets `core.hooksPath` in the workspace
and package checkouts to the main worktree's `.githooks`, and `push.recurseSubmodules=check`. Rerun it
to repair a path left in a removed worktree. Hooks check staged `.msg` files and pushed ranges.
`--no-verify` bypasses them, package CI doesn't run the policy, and package commits are checked only
when the workspace bumps them. Commit signing is not checked.

The quality gate checks tracked first-party files (not vendored Taproot/modm/SDK). Ruff checks
`E9,F`, ShellCheck errors, cpplint selected pitfalls. `.github/quality-baseline.json` holds reviewed
debt: existing findings pass, new or increased ones fail, parse errors always fail. Don't grow it to
hide regressions.

Rust is checked with `colcon test`, not here: every package with Rust nodes registers `rust_tests`, `rust_fmt` and
`rust_clippy` ([Rust nodes](../ros2_dji_serial_bridge/README.md#rust-nodes)).

## Nightly tests

[nightly_tests.sh](../.github/scripts/nightly_tests.sh) runs on the Mac mini (`blaises-mini`) at
02:17 local from a launchd agent written by `nightly_tests.sh install` (non-default `NIGHTLY_*`
settings are kept; a `NIGHTLY_URL` with a token is refused). Run it by hand with
`launchctl kickstart gui/$(id -u)/com.thornbots.nightly-ci`.

- It updates `~/ros2_ws/nightly-ci/src` to `origin/nightly` and runs in one
  [agent container](../.claude/skills/isaac-ros-docker/SKILL.md#your-own-container), removed afterwards.
- [Inside it](../.github/scripts/nightly_tests_inside.sh): the hosted sentry firmware build,
  `colcon build`/`test` as in [ros.yml](../.github/workflows/ros.yml)'s workspace job, then the
  Gazebo E2E stages GitHub CI doesn't run, `mcb_parked` and `mcb_drive` (`backend:=hosted`, headless).
- It skips, logging why, when another container on the mini runs a sim stack. A `lockf` lock on
  `~/ros2_ws/nightly-ci/.lockfile` allows one run at a time; never delete that file.
- Results go to `~/ros2_ws/nightly-ci/results/<date>/` (newest 14 kept): stage logs, `shas.txt` and
  `summary.txt`, whose first line has PASS/FAIL/SKIP per stage. PASS needs exactly one record for each
  of setup, firmware, build, test and the two E2E stages.
- After a local PASS, [nightly_publish.sh](../.github/scripts/nightly_publish.sh) builds and publishes
  the [robot image](#robot-registry); `summary.txt` records `publish=PASS|FAIL|SKIP`.
  `NIGHTLY_PUBLISH=0` disables it; `NIGHTLY_PUBLISH_PUSH=0` builds and tests without pushing.
- Finally it dispatches GitHub `CI` on `nightly` in every repo with that workflow (and MCBV3's
  `firmware.yml`) and appends the run URLs to `summary.txt`.

## Robot registry

Robot images are `ghcr.io/thornbots/isaac-ros:<branch>-arm64-jetpack` plus
`sha-<full workspace SHA>-arm64-jetpack`. Pulling and overlay builds:
[image README](../isaac_ros_common/docker/README.md#building-the-robots-image). Simulation images are
not published.

- `nightly`: the mini publishes after its nightly tests pass. It builds the JetPack chain natively
  under Colima, tests the packages and the offline overlay build in an agent container, and pushes
  the SHA tag before the branch tag. It uses the mini's existing `docker login` (needs a
  `write:packages` token) and never provisions credentials.
- `main`: the GitHub `publish robot image` workflow on pushes to `main`. PRs into `main` build and
  test without publishing. Dispatch publishes any branch (slashes become dashes), e.g. before a robot
  session: `gh workflow run "publish robot image" -R Thornbots/thornbots_workspace --ref nightly`.
- Base layers are cached as `isaac-ros:base-<layer>_<hash>-arm64-jetpack`, so both builders share
  them and a robot pulls only the layers above. A base is pushed only when the registry reports it
  unknown ([base_absent.sh](../.github/scripts/base_absent.sh)); any other answer, including
  `denied`, logs `Base push skipped`. The mini needs the bases publicly readable.
- A failed build keeps the previous branch tag. Private pulls need a login with `read:packages`.
  Normal startup never pulls. USB first boot does, and retries unfinished setup on
  later boots.

## Branch protection

`configure_branch_protection.py` prints an opt-in policy: named CI checks, an up-to-date branch, no
force pushes or deletion, applies to admins, zero reviews, linear history optional (coordinated
merges need merge commits). Default branch `main`; `--branch nightly` requires what workspace PRs into
`nightly` run, including `ros / portable`, and applies only with `--repo thornbots_workspace`, because
package PRs into `nightly` don't run their checks. MCBV3 is skipped for nightly. Without `--apply` it
changes nothing; `--apply` replaces the policy and needs admin access. The `policy` check is required
only once protection is applied.
