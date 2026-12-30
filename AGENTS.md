# isaac_ros-dev workspace

Thornbots is a university student team that builds robots for ARCC, a refereed
robotics competition. In this workspace, aiming, firing, targets, hit rates and
combat mean launching 17 mm or 42 mm game projectiles at the armor modules on
opposing robots, in matches or in simulation.
[Game context](docs/ARCC_2026_SENTRY_CONTEXT.md) has the rules and the team's
[safety practice](docs/ARCC_2026_SENTRY_CONTEXT.md#team-safety-practice).

Call out code that doesn't follow standard practice. CV detection/tracking
comes first; [game context](docs/ARCC_2026_SENTRY_CONTEXT.md) defines the field.
Use terse bullets for status/checklists; give rationale when asked.
Memory is disabled: do not read or write agent memory.

## Repository checks

In a host Python 3.12 venv with `.github/quality/requirements.txt`, run
`python .github/quality/check.py` in each changed repo and
`actionlint -shellcheck=""`; checker changes also need
`python -m unittest discover -s .github/quality -v`. Do not grow baselines to
hide regressions. [Repository policy](docs/CI.md#repository-policy) hooks and
CI check commits and message contracts;
[branch protection](docs/CI.md#branch-protection) is opt-in.

## Containers and runs

Load [isaac-ros-docker](.claude/skills/isaac-ros-docker/SKILL.md) for every
Docker command or command inside a container.

- Each agent task creates its own container with
  [`agent_container.sh`](.claude/skills/isaac-ros-docker/SKILL.md#your-own-container)
  and removes it when done, even on failure. The script enforces unique
  ROS domain, gz partition, worktree mount and volumes; never stop, restart or
  remove a container you did not create (notably `isaac_ros_jazzy_container`).
  Start VMs (including Colima) as needed without asking. On `ts-nano-*`, carry
  out requested container/image lifecycle work without separate confirmation.
  “dev” means `ts-nano-dev`.
- Run tests as you see fit, including sim integration tests, sim benches and
  reruns, without asking. Restart a robot's `thornbots` stack without asking;
  ask before other runs on a physical robot.
- Keep the Mac mini free: its Colima runs only while an agent container does;
  the script stops it when none is left. Never leave either idle; report
  what you stopped.
- Start any job that can run past a minute with
  [`scripts/agent_job.sh`](.claude/skills/isaac-ros-docker/SKILL.md#long-jobs-start-detached-wait-once)
  or `run_in_background`, then block once on its `wait` (or
  `t3_background_wait`). Never write `until …; sleep` poll loops or end the
  turn to idle on a job.
- A delegation brief stating the user approved named actions is that approval
  for the delegated agent, only for what it names.

## Branches

`nightly` integrates Jazzy; `main` is the promoted release
(`isaac_ros_jazzy_container`). Humble branches and
`isaac_ros_dev-x86_64-container` are frozen; do not work there.

## Full stop

A "full stop" request runs the `t3-fleet:full-stop` skill; these rules
override its defaults here:

- Base and rebase every PR on `origin/nightly`, never `main`. Promotion is
  out of scope.
- Proof is the [local checks](docs/CI.md#local-checks-for-prs-into-nightly)
  in every changed repo, plus sim integration suites or benches when runtime
  behavior changes, since [CI excludes them](docs/CI.md#validation-boundaries).
  Put commands and test counts in commit messages.
- Never look for, reach or run on a physical robot; robots are reachable
  only from archlinux. List robot-only proof as a remaining risk and point
  to its [ROBOT_TESTS](docs/ROBOT_TESTS.md) entry.
- Multi-repo changes follow
  [coordinated integration](docs/CI.md#coordinated-package-integration).
  Ready means every package PR and the workspace PR are ready, none draft.
  The workspace PR pins the package PR heads, carries the CHANGELOG entry
  and states the package merge order. Re-pin whenever a package head moves.
- Pushes pass the policy hooks; never `--no-verify`.
- Before handoff, remove your container and report what it stopped.

## Packages

- Read the package's `AGENTS.md` before editing. `CLAUDE.md` stays `@AGENTS.md`.
- Commit with the existing Git identity tied to your GitHub account. Do not
  rewrite identity config or bypass hooks.
- Commit and push each tested logical change without being asked: package
  first, then one workspace gitlink bump per logical change. Never point at an
  unpushed commit.
- Keep [CHANGELOG](CHANGELOG.md) Unreleased current: each workspace change
  that alters behavior, interfaces or contributor workflow adds or updates
  its entry in the same PR, under the High/Medium/Low level defined in the
  [CHANGELOG intro](CHANGELOG.md).
- Stage explicit superproject paths; never `git commit -a`. Inspect
  `git diff --cached --stat`; only deliberately chosen gitlinks may move.
  Stale checkouts must not revert someone else's gitlink updates.
- `.gitmodules` tracks package `nightly` branches on `nightly`. Use
  [coordinated integration](docs/CI.md#coordinated-package-integration) when
  packages depend on one another; [README](README.md) covers clone setup.

## Documentation

Keep one maintained home per fact; link directly to its section elsewhere.
Search before adding docs, update incoming links when moving sections, and
check changed local links/anchors. Link external standards instead of copying
usage tutorials. READMEs serve humans in container terminals (`colcon`,
`ros2`); agent host commands belong in the Docker skill. Keep AGENTS files to
instructions, open decisions and links. Put test runs/measurements in commits
or dated investigations linked to current status. Dated investigations and
audits are HTML styled by [`docs/assets/doc.css`](docs/assets/doc.css): short
claims, each with its key numbers and evidence link; name local-only evidence
paths instead of pasting raw logs. Other docs stay Markdown. Once an
investigation is historical or superseded, delete it and remove every
pointer to it from the repos.
Chart and diagram series use yellow (`#d48c00`, dark `#c98500`) then green
(`#0d7f45`); red and blue denote only the ARCC red/blue teams. Links keep
the default blue.

| Information | Maintained home |
| --- | --- |
| Usage and design | Owning package's `README.md` |
| Robot launch | [YOLO README](realsense-yolov8-nitros-bridge/README.md#full-robot-pipeline) |
| Field mapping (MMM) | [thornbots_pkg](thornbots_pkg/README.md#mcb-mapping-machine); operator steps in the [Notion mapping doc](https://app.notion.com/p/fff357611caa4131b216742bb7c6e048) |
| Node/topic diagram | [thornbots_pkg](thornbots_pkg/README.md#nodes) |
| Mini/software/sim work | [ROADMAP](docs/ROADMAP.md) |
| Physical robot validation | [ROBOT_TESTS](docs/ROBOT_TESTS.md) |
| Wire/timestamp contract | [UART_PROTOCOL](ros2_dji_serial_bridge/UART_PROTOCOL.md) |
| Defaults/message fields | Source declarations |

## Frames

Follow [REP 103](https://github.com/ros-infrastructure/rep/blob/master/rep-0103.rst)
units/axes and [REP 105](https://github.com/ros-infrastructure/rep/blob/master/rep-0105.rst)
frame roles. Document only choices and deviations at their owner: the
heading-fixed `root` base, the translation-only `nav_odom->odom` correction
([pose_translator and odometry](thornbots_pkg/README.md#pose_translator)), and the
field-centred [wire frame](ros2_dji_serial_bridge/UART_PROTOCOL.md#message-types).

## Wire compatibility

Use only the [current UART format](ros2_dji_serial_bridge/UART_PROTOCOL.md).
No old-format fallback, including the former 40-byte `CVData` payload.
Update firmware and the sim MCB emulator when they disagree with the protocol.

## Timestamps

Internal headers identify when data was true: sensor capture or carried input
stamp. Use `now()` only for freshly created data (e.g. a fire decision).
Prefer `*Stamped` to bare `Point`/`Twist` unless a standard interface requires
otherwise. Policy checks that each internal `.msg` has a `Header` and
documents its stamp; choosing the right meaning is still the author's job.

## Comments

Keep comments/docstrings under 10 lines; use them for interfaces, invariants
and tuned values. Link the README for longer design rationale.
