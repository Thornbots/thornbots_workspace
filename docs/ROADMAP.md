# Where the project is going

Measure the real robot, run the matching sim scenario, find the differences and fix them (2026-11-05). Sim feature
work is paused until sim/robot comparisons show where it matters; runs are consistent (T17 and Renode board repeats accepted 2026-11-07).
This file owns unfinished Mini/software/sim work. Physical validation lives in [ROBOT_TESTS](ROBOT_TESTS.md); usage,
design and measurements stay in linked docs. Remove completed items once their implementation and integration have
landed.

## Where we actually are

| Area | Current evidence | Home |
| --- | --- | --- |
| Localization | Native suite passes recorded. `jerk_with_motion` passed 30 of 30 runs with the shove fix ([thresholds](../sim/README.md#thresholds)) | [Drift](../sim/README.md#localization-drift-suite), [EKF](../sim/README.md#ekf-ground-truth-suite), [native validation](https://github.com/Thornbots/sim/commit/4e9445a6c1be7562e188d70a94435a47bad8043d) |
| Estimation | Bench baseline recorded | [Bench](../sim/README.md#run-the-tests), [baseline](../sim/docs/cv-bench-results-2026-09-28.md) |
| Firmware / CV | Raw aim is isolated from navigation; board stages pass diagnostic tier. Fresh Mac hosted repeats clear all spinning cells and improve every stage; three accepted board drive/match repeats improve hits over nightly | [Type C](../sim/README.md#type-c-board-execution-with-renode), [board verification](../sim/docs/mcb-auto-drive-2026-10-12.md), [accuracy repeats](../sim/docs/aim-accuracy-2026-10-12.md#spinning-correction-and-board-comparison) |
| Robots | All four Orins on JetPack 7.2.1/Jazzy; robot acceptance remains; each robot runs its own ROS domain ([T38](ROBOT_TESTS.md#robot-acceptance)) | [T38](ROBOT_TESTS.md#robot-acceptance) |

## Short todos

- **Shot speed and high shots — agent work:** AI safeguards stopped this work partway. Steps are in
  [BLOCKED](BLOCKED.md).
- **Engineer arm — firmware / ROS — hardware map pending:** Confirm the driven
  axes, coupling and tool frame, then define the joint-space control interface.
  [IK and joint control design](investigations/engineer-arm-ik-2026-12-05.md).
- **T29 — workspace / common — Mac shipping validation open:** Ship the full robot image from the
  Mac mini to `ts-nano-dev`, a nonrobot board that only `archlinux`'s second Tailscale network
  reaches; from the Mini, a per-command SSH `ProxyCommand` through `archlinux` works. Needs at least
  100 GB free on the Mini (76 GB on 2026-12-27). Equipped-robot startup is tracked in
  [ROBOT_TESTS](ROBOT_TESTS.md#robot-image-workflow).
  [Earlier evidence](investigations/robot-publication-2026-11-11.html).

## Tracks, in order of work

Order (2026-11-05): R, then the remaining software items. Navigation waits
until after the Midwest competition.

<a id="localization-policy"></a>
<a id="h-slam-at-amcls-level"></a>

**Localization (2026-11-05):** AMCL is the match backend; SLAM is second class. Track H (SLAM at amcl's level),
SLAM tuning and carried-map work are dropped. Map building for AMCL stays in scope.

### R. Real robot against sim

- **R-compare — robot / sim — open:** For each [ROBOT_TESTS](ROBOT_TESTS.md) measurement (drift, moving-aim
  delays, plant response, camera/lidar), run the same scenario in sim on consistent runs ([T17 record](../sim/docs/t17-consistent-runs-2026-11-05.md)), record the
  differences in a dated investigation, and fix whichever side is wrong. The original Mac/Archlinux same-hit-sequence
  comparison remains an external dependency and is not claimed from Mini repeats.
- **SIM-plant-model — sim / firmware — blocked on physical measurements:** Apply measured tire/braking/suspension
  and board gimbal/indexer response to the simulation, then rerun affected plant and combat regressions under
  existing limits. Depends on [SIM-plant-calibration](ROBOT_TESTS.md#consolidated-hardware-checks); measurement
  is physical, model implementation and regression remain software work. [Model](../sim/README.md#mcb-emulator).

<a id="a-the-match-test"></a>
<a id="a-acceptance-details"></a>
<a id="d-and-e-acceptance-details"></a>

<a id="b-hit-while-we-move"></a>
<a id="g-estimation-accuracy"></a>
<a id="j-lidar-and-camera"></a>
<a id="mapping-diagnostics"></a>

### Paused sim work

Paused 2026-12-28. Each open item says in its PR or issue what works, what is missing and the next step.
Not started: match combat floors and sim model (A-combat, A-model), calibrated radial/diagonal moving-aim floors (B-moving; `ShotShooterSuite` in `shot_hit_suite` now covers moving-shooter cells and `lead=on` vs `lead=off`), and sim field
integration under RULES-S2. Full text: [previous roadmap](https://github.com/Thornbots/thornbots_workspace/blob/4331d436c84d02b9b983a616e2bb969b10e999f4/docs/ROADMAP.md).

- **Release to `main` — blocked:** needs a reliable `jerk_with_motion` and every suite passing on one commit.
  [MCBV3 #183](https://github.com/Thornbots/MCBV3/pull/183) is merged and pinned. [Status and steps](https://github.com/Thornbots/thornbots_workspace/issues/344).
- **Large shoves — localization — thin margin:** the fix keeps good scan matches up to 12 m/s, but the largest shoves
  still end close to the 0.4 m limit. [Findings](https://github.com/Thornbots/sim/issues/201).
- **Random `ekf` failures — sim — accepted:** the emulator's parked noise fails about one run in eight. We keep the noise
  and record a failure that matches [sim #211](https://github.com/Thornbots/sim/issues/211).
- **Nav2 path planning — draft, off by default:** [nav_pkg #17](https://github.com/Thornbots/nav_pkg/pull/17),
  [thornbots_pkg #128](https://github.com/Thornbots/thornbots_pkg/pull/128),
  [sim #196](https://github.com/Thornbots/sim/pull/196). Avoiding other robots is on nav_pkg's `feat/nav2-live-obstacles`.
- **T23, lidar-guided aiming — draft, off by default:** [sim #197](https://github.com/Thornbots/sim/pull/197),
  [thornbots_pkg #134](https://github.com/Thornbots/thornbots_pkg/pull/134) and
  [#135](https://github.com/Thornbots/thornbots_pkg/pull/135) need the match and drift comparisons.
- **MCB reboot while driving — draft:** [rf2o #38](https://github.com/Thornbots/rf2o_laser_odometry/pull/38) stops the
  odometry restart from reading as motion. Relay recovery is merged but off, because a rebooted MCB also loses its
  heading ([thornbots_pkg #130](https://github.com/Thornbots/thornbots_pkg/pull/130)). Next: restore the heading.
- **Firmware — open:** [powering on with the head turned sets a wrong yaw zero](https://github.com/Thornbots/MCBV3/issues/189),
  [the yaw motor kicks when its power returns](https://github.com/Thornbots/MCBV3/issues/194). The
  [goal timeout](https://github.com/Thornbots/MCBV3/pull/191) stays off until its robot check.
- **T15, G.1 — sim — the tracker needs no change:** two panel centres can't fix yaw and both radii. The robot also sends
  plate normals, and with them the stationary 45° cells are accurate. `update_facing()` already re-applies the radius
  limit. Left: [correct the bench's inputs](https://github.com/Thornbots/sim/issues/199). G.2 and G.3 are not started.
- **T40 route checks — sim — board backend open:** [localization diverges while the robot is moved back between
  games](https://github.com/Thornbots/sim/issues/200).
- **D-speed — draft:** [sim #198](https://github.com/Thornbots/sim/pull/198) makes the lockstep stages 14-16% faster.
- **Mapping saves — sim — one cause open:** under CPU load the sim publishes `/clock` 0.2 to 0.8 s behind the scans, so
  the save check is right to reject them. [Investigation](investigations/mapping-diagnostics-2026-12-27.html).
- **T7 — thornbots_pkg — swept 2026-12-27:** Keep `process_noise_accel` at 2.0: no value from 0.5 to 8 fixes the
  velocity lag at path reversals. Follow-up: re-test 4.0 with the aim bench after the tracker's radius change.
  [Sweep and other follow-ups](investigations/tracker-accel-noise-2026-12-27.html).
- **T8 — sim — partly done:** The fault where `speeds:=4` changed the target's spin is fixed
  ([sim 2c20a78](https://github.com/Thornbots/sim/commit/2c20a78)), and
  [sim #194](https://github.com/Thornbots/sim/pull/194) tests the fix. Left: a small carry-over between tracking-bench cells, at most 0.0002 (m or rad) in 2 of 12 cells.
  [Estimation bench](../sim/README.md#run-the-tests).

### F. CV nodes into their own repo

- **F-split — thornbots_pkg / workspace — queued:** Move CV nodes/cores/tests to `thornbots_cv`, retaining
  hardware/TF/relay here. Update callers/build integration and rerun both benches.
  [Ownership](../thornbots_pkg/README.md#nodes), [integration](../docs/CI.md#coordinated-package-integration).

## Consolidated commitments

<a id="additional-mini-work"></a>

### Additional Mini work

- **PORTABILITY-WSL — common — external validation dependency:** The documented Windows/WSL2 workflow is untested
  end to end and requires an x86_64 NVIDIA GPU host. Preserve that validation commitment and prerequisite; it cannot
  be accepted from this Mini-only run and is not robot work. [Workflow](../isaac_ros_common/docker/README.md#windows-wsl2).

<a id="issues-found"></a>

- **RULES-S2 — external — waiting on ARC publications:** The sim referee sends the 80 W (3v3) limit, or 120 W (Tournament) when set, that the
  [firmware](../firmware/MCBV3/README.md#chassis-power-limit) follows
  ([audit](rules/season2-geometry.md#chassis-power-audit--read-only-2026-11-03)). Geometry is transcribed in [season2-geometry](rules/season2-geometry.md), and sim's
  [default world](../sim/README.md#the-world-frame) is that field. Still unpublished, so re-check when ARC
  publishes: Season 2 Site Manual, dot-matrix
  armor style and dimensions (BS27 §2.1.4), zig-zag pole details (E27 §3.2.4.4).

<a id="later-needs-a-robot"></a>

Physical acceptance moved to [ROBOT_TESTS](ROBOT_TESTS.md#robot-acceptance). This compatibility anchor
keeps package links working until their owning repositories update them.
