# Where the project is going

Measure the real robot, run the matching sim scenario, find the differences and fix them (2026-11-05). Sim feature
work is paused until sim/robot comparisons show where it matters; runs are consistent (T17 and Renode board repeats accepted 2026-11-07).
This file owns unfinished Mini/software/sim work. Physical validation lives in [ROBOT_TESTS](ROBOT_TESTS.md); usage,
design and measurements stay in linked docs. Remove completed items once their implementation and integration have
landed.

## Where we actually are

| Area | Current evidence | Home |
| --- | --- | --- |
| Localization | Native suite passes. `jerk_with_motion` passed 30 of 30 runs with the shove fix, with thin margin | [Floors and limits](../sim/README.md#floors-and-limits) |
| Estimation | Bench baseline recorded | [Floors and limits](../sim/README.md#floors-and-limits) |
| Firmware / CV | Raw aim is isolated from navigation; board stages pass diagnostic tier | [Type C](../sim/README.md#type-c-board-execution-with-renode) |
| Robots | All four Orins on JetPack 7.2.1/Jazzy; robot acceptance remains; each robot runs its own ROS domain ([T38](ROBOT_TESTS.md#robot-acceptance)) | [T38](ROBOT_TESTS.md#robot-acceptance) |

## Short todos

- **High shots — sentry — needs measured shots:** 23 m/s and a bias fix for about 1° of a roughly 3.5° miss are
  merged ([MCBV3 #195](https://github.com/Thornbots/MCBV3/pull/195), [sim #216](https://github.com/Thornbots/sim/pull/216)).
  The rest needs shot heights measured on the robot. Status in [BLOCKED](BLOCKED.md).
- **Engineer arm — firmware / ROS — hardware map pending:** Confirm the driven
  axes, coupling and tool frame, then define the joint-space control interface.
  [IK and joint control design](investigations/engineer-arm-ik-2026-12-05.md).
- **T29 — workspace / common — Mac shipping validation open:** Ship the full robot image from the
  Mac mini to `ts-nano-dev`, a nonrobot board that only `archlinux`'s second Tailscale network
  reaches; from the Mini, a per-command SSH `ProxyCommand` through `archlinux` works. Needs at least
  100 GB free on the Mini (76 GB on 2026-12-27). Equipped-robot startup is tracked in
  [ROBOT_TESTS](ROBOT_TESTS.md#robot-image-workflow).

## Tracks, in order of work

Order: R, then the remaining software items.

<a id="localization-policy"></a>
<a id="h-slam-at-amcls-level"></a>

**Localization (2026-11-05):** AMCL is the match backend; SLAM is second class. Track H (SLAM at amcl's level),
SLAM tuning and carried-map work are dropped. Map building for AMCL stays in scope.

### R. Real robot against sim

- **R-compare — robot / sim — open:** For each [ROBOT_TESTS](ROBOT_TESTS.md) measurement (drift, moving-aim
  delays, plant response, camera/lidar), run the same scenario in sim on consistent runs, record the
  differences in the PR, and fix whichever side is wrong. The original Mac/Archlinux same-hit-sequence
  comparison remains an external dependency and is not claimed from Mini repeats.
- **SIM-plant-model — sim / firmware — blocked on physical measurements:** Apply measured tire/braking/suspension
  and board gimbal/indexer response to the simulation, then rerun affected plant and combat regressions under
  existing limits. Depends on [SIM-plant-calibration](ROBOT_TESTS.md#consolidated-hardware-checks); measurement
  is physical, model implementation and regression remain software work. Also model the odometry Pico's roughly
  260 ms refresh, which sim doesn't. [Model](../sim/README.md#mcb-emulator).

<a id="a-the-match-test"></a>
<a id="a-acceptance-details"></a>

<a id="g-estimation-accuracy"></a>
<a id="j-lidar-and-camera"></a>

### Paused sim work

Paused 2026-12-28. Each open item says in its PR or issue what works, what is missing and the next step.
Not started: match combat floors and sim model (A-combat, A-model), calibrated radial/diagonal moving-aim floors (B-moving; `ShotShooterSuite` in `shot_hit_suite` now covers moving-shooter cells and `lead=on` vs `lead=off`), and sim field
integration under RULES-S2. Full text: [previous roadmap](https://github.com/Thornbots/thornbots_workspace/blob/4331d436c84d02b9b983a616e2bb969b10e999f4/docs/ROADMAP.md).

- **Release to `main` — open:** needs every suite to pass on one commit, except `ekf` failures matching sim #211.
  [Steps](https://github.com/Thornbots/thornbots_workspace/issues/344),
  [status](https://github.com/Thornbots/thornbots_workspace/issues/347).
- **Large shoves — localization — thin margin:** the fix keeps good scan matches up to 12 m/s, but the largest shoves
  still end close to the 0.4 m limit. [Findings](https://github.com/Thornbots/sim/issues/201).
- **Random `ekf` failures — sim — accepted:** the emulator's parked noise fails about one run in eight. We keep the noise
  and record a failure that matches [sim #211](https://github.com/Thornbots/sim/issues/211).
- **Nav2 path planning — merged, off by default:** needs a robot run. Next: check for room before a
  [Nav2 hold spins the robot](https://github.com/Thornbots/nav_pkg/issues/19). Avoiding other robots is on nav_pkg's `feat/nav2-live-obstacles`.
- **T23, lidar-guided aiming — merged, off by default:** needs the [robot check](ROBOT_TESTS.md#lidar-and-camera).
- **MCB reboot while driving — partly done:** odometry restarts no longer read as motion. Relay recovery is merged but
  off, because a rebooted MCB also loses its heading ([thornbots_pkg #130](https://github.com/Thornbots/thornbots_pkg/pull/130)). Next: restore
  the heading.
- **Firmware — open:** [powering on with the head turned sets a wrong yaw zero](https://github.com/Thornbots/MCBV3/issues/189),
  [the yaw motor kicks when its power returns](https://github.com/Thornbots/MCBV3/issues/194). The
  [goal timeout](https://github.com/Thornbots/MCBV3/pull/191) stays off until its robot check.
- **T15, G.1 — tracker / camera — after the release:** the bench's inputs are corrected. With the robot's own plate
  angles, six head-on cells fail on angle error. The camera's uncertainty is wrong near head-on, and fixing only that
  makes turned plates worse, so the tracker has to change too
  ([ROI depth #37](https://github.com/Thornbots/Realsense_ROI_Depth_Rectifier/issues/37)). G.2 and G.3 are not started.
- **Sim gaps — sim — paused:** only `estimation.launch.py` calls `leave_sigint_to_launch`, so an early Ctrl-C can hang
  the other suites. Tracking's two default `stationary45` cells have no accuracy limits. Drift thresholds and the 1.0 s
  dwell are only validated at 4.0 m/s. A full board `mcb_parked` sweep has no calibrated floors.
- **CV bench — sim — paused:** decide whether images mode should use the robot's 0.25 confidence threshold instead of
  0.1, then check false spin and 45° outliers with real-model inputs.
- **Moving aim — tracker / firmware — paused:** find the cause of the lag at spin-up, and of the acquisition transient
  from chassis roll missing in POSE and TF.
- **T40 route checks — sim — paused:** on the board backend, [localization diverges while the robot is moved back between
  games](https://github.com/Thornbots/sim/issues/200). We power-cycle between games, so matches don't hit it.
- **Mapping saves — sim — one cause open:** under CPU load the sim publishes `/clock` 0.2 to 0.8 s behind the scans, so
  the save check is right to reject them. [Investigation](https://github.com/Thornbots/thornbots_workspace/blob/bdc3303713d41669591bfcd9a3642f913d155442/docs/investigations/mapping-diagnostics-2026-12-27.html).
- **Unknown team — thornbots_pkg — open:** until the referee gives a team, the target selector accepts both colours
  (`is_excluded_by_team`), so our own robots can be picked.
- **T7 — thornbots_pkg — swept 2026-12-27:** Keep `process_noise_accel` at 2.0: no value from 0.5 to 8 fixes the
  velocity lag at path reversals. Follow-up: re-test 4.0 with the aim bench after the tracker's radius change.
  Also open: launch overrides for `process_noise_jerk` and
  `accel_time_constant_s`. [Sweep](https://github.com/Thornbots/thornbots_workspace/blob/bdc3303713d41669591bfcd9a3642f913d155442/docs/investigations/tracker-accel-noise-2026-12-27.html).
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

Physical acceptance moved to [ROBOT_TESTS](ROBOT_TESTS.md#robot-acceptance). This compatibility anchor
keeps package links working until their owning repositories update them.
