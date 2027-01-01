# Physical robot validation

This is the maintained home for unfinished physical-robot acceptance. Software/sim work stays in
[ROADMAP](ROADMAP.md); passing sim does not establish robot acceptance. Preserve IDs, numerical gates and
linked owner contracts when recording results. Follow [robot-run authorization](../AGENTS.md#containers-and-runs)
and the linked package procedures before running hardware.

## Field starts

- **T40 — sentry_localization / thornbots_pkg — unmeasured:** Survey the independent red/blue team starts
  before the next event. `AUTO_LAUNCH_ARGS` in `/etc/thornbots/launch.env` is empty by default, so robots use
  `auto.launch.py`'s unmeasured ARCC Season 2 start centres (red -5.25, -3.0; blue 5.25, -3.0 m).
  Routes live on the Jetson in `thornbots_nav`'s `waypoint_nav` (`nav_route`, default `pipes`); firmware only tracks
  the NAV_GOAL point and waits for the first RELOCALIZE.
  [Configuration](../sentry_localization/README.md#initial-field-position),
  [wire contract](../ros2_dji_serial_bridge/UART_PROTOCOL.md#message-types).
  The failed ARCC-world ingress remains software work under [T40](ROADMAP.md#paused-sim-work).

## Robot image workflow

- **USB-install — isaac_ros_common — pending:** Build a stick, install a robot, and cut the network once during
  the workspace clone. The next boot should clone again, then pull the image and build the overlay. After copying
  the model and running `sudo systemctl start robot-firstboot`, `thornbots` should start; `sudo passwd -S "$USER"`
  must show `P` ([common #29](https://github.com/Thornbots/isaac_ros_common/pull/29), [common #30](https://github.com/Thornbots/isaac_ros_common/pull/30), [common #31](https://github.com/Thornbots/isaac_ros_common/pull/31)).
- **OLD-sticks — every robot — pending:** Rebuild installer sticks made before this change. On each robot already
  installed, `sudo passwd -S "$USER"` must show `P`, not `NP`; set a password if it doesn't.
- **NAV2-image — every robot — pending:** Publish and pull an image with `nav_pkg`'s Nav2 dependencies before rebuilding
  a robot's overlay, even with Nav2 off.
- **NAV2-holds — sentry — pending:** [Drawn-map steps](#nav2-holds).
- **DDS-range — every robot — pending:** With remote DDS off, discovery now stays inside one `ROS_DOMAIN_ID` (peer range
  120). Rebuild and restart the stack; shells need the new image. Then every node must still show up in
  `ros2 node list` ([#359](https://github.com/Thornbots/thornbots_workspace/pull/359)).
- **COMMON-mounts — isaac_ros_common — pending:** After the
  [host mount change](../isaac_ros_common/docker/README.md#host-mounts-on-a-robot), stop `thornbots` and start a new
  `isaac-ros activate` container. `docker inspect -f '{{range .Mounts}}{{println .Source}}{{end}}' isaac_ros_jazzy_container`
  must list none of the six home paths. Exit it, start `thornbots` and confirm the stack comes up
  ([common #35](https://github.com/Thornbots/isaac_ros_common/pull/35)).
- **T29 — startup / common — hardware acceptance:** Registry bases plus offline source overlays are the supported
  [workflow](../isaac_ros_common/docker/README.md#building-the-robots-image); local image builds/shipping remain emergency fallback.
  Remaining: restart a fully equipped robot on the overlay and confirm a working `thornbots` stack; the dev board
  lacks camera/lidar/model assets and the equipped robots were unreachable. Existing images also need a manual
  pull after upstream CLI/base configuration changes; their offline contract covers Thornbots Docker inputs/manifests.

## NAV2 holds

`hold_test.sh` runs `waypoint_nav` without a Nav2 planner on a map drawn around the robot, so it holds on open floor
with no real walls. Its goal stays within 1.8 m on the drawn map; a [hold in a match](../nav_pkg/README.md#nav2-planner)
can be 3 m away. **The robot drives there by itself and doesn't avoid people, robots or real walls.**

Setup:

- Open floor: 5 m clear around the whole robot, head and barrel included, and everyone outside it. No projectiles,
  left switch not up, safety glasses on. One person only holds the remote, with the e-stop in reach.
- Referee system on with a robot ID. In a 3v3 match the MCB drives only in game; any other stage or HP works.
- `sudo systemctl stop thornbots`, then in the container run your usual `auto.launch.py` with
  `enable_waypoint_nav:=false`. Localize, and check in Foxglove that the pose is right and steady.
- **Right switch out of up before every start of the script.** The MCB keeps driving to its last goal until auto-drive
  is re-engaged or it reboots, even when `waypoint_nav` sends nothing.

**Abort** with the right switch out of up, then the e-stop, if the robot leaves the line to the logged point, passes it
by 0.5 m, or anyone comes within 3 m. Ctrl+C on the script doesn't stop the robot. When done, stop the launch and
`sudo systemctl start thornbots`.

- **NAV2-hold — sentry — pending:** Pick the map side with the most floor (`+x`, `-x`, `+y` or `-y`) and run
  `ros2 run thornbots_nav hold_test.sh doorway -y`.
  1. Wait for `HOLDING POSITION at (x, y)`. Check that point is about 1 m toward your side and the way is clear. If the
     log shows anything else, stop here.
  2. Right switch up. It must drive to the point, stop, and only then spin. Note how far it drove and how far its centre
     moved while spinning.
  3. Right switch out of up, Ctrl+C. Repeat with `wall`: the point is about 0.2 m away.
  4. Repeat `doorway`, and halfway there stop the pose from another terminal: `pkill -STOP -f thornbots_pkg/mcb_relay`.
     It must still finish at the same point and spin there. Within 15 s the log must say `pose stopped arriving`.
     Right switch out of up, then `pkill -CONT -f thornbots_pkg/mcb_relay`.
- **NAV2-wrong-pose — sentry — pending:** Run it with `inside`, which draws an obstacle over the robot. The real pose
  stays right: never fake the pose itself, or the MCB drives to the fake place.
  1. Wait for `NO NAV_GOAL`. `ros2 topic echo /dji_serial_bridge/nav_goal` must print nothing.
  2. Right switch up for 10 s. It must stay still. If it moves, it had an old goal: abort.

Not tested on a robot: a pose that goes wrong after a goal was sent. There it holds where it is and **may spin without
checking for room**.

## Moving aim

- **B-shaky-aim — thornbots_pkg — pending:** Sentry parked, plate at 2–3 m held then moved, then
  covered/uncovered five times. Compare against run 301 (60 assign/clear cycles in 50 s, CVTarget `z`
  dips to 0.15 m, 110/193 ms capture-to-update p50/p95): expect no clears while the plate is visible,
  no idle-height dips, and a clear about 550 ms after covering. Repeat with `confidence_decay_tau_s:=0.30`
  to see whether the 0.60 s default is needed. [Constraints](../thornbots_pkg/README.md#constraints).
- **B-hardware — thornbots_pkg / bridge / MCBV3 — pending:** Validate separate raw aim/navigation frames and RELOCALIZE
  [mailbox loss](../ros2_dji_serial_bridge/UART_PROTOCOL.md#mcb-receive) under CV traffic. [Aim and navigation frames](../ros2_dji_serial_bridge/README.md#aim-and-navigation-frames).
- **B-timing — bridge / thornbots_pkg — unmeasured:** `pose_latency_s` is now 0; it was a 10 ms placeholder. Park a
  plate 3 m away, turn the head steadily left and right past it, and compare the target's position in `odom` with
  `pose_latency_s:=0.0` and `:=0.01`. Keep the value where it moves least between directions. Then measure what delay is
  left, set `camera_latency_s:=` on `auto.launch.py`, and verify YOLO stamp propagation.
  [Stamp contract](../ros2_dji_serial_bridge/UART_PROTOCOL.md#mcb--jetson).
- **B-settling — thornbots_pkg — sim measured, hardware pending:** Use spin alignment gating after chase/lead/filter
  ablations; measure real gimbal and indexing delays before hardware acceptance. The planner (spin gating,
  chase/lead) is firmware `aim::AimPlanner`: [MCBV3 aiming planner](../firmware/MCBV3/README.md#mcbv3-aiming-planner),
  [TARGET_STATE](../ros2_dji_serial_bridge/UART_PROTOCOL.md#target_state-id7--tracked-enemy-armor-model).
- **B-jump-hold — MCBV3 — sim measured, hardware pending:** Sentry firmware holds chase-mode fire for 60 ms after
  a new TARGET_STATE moves the aim point by more than 10 mm. Step a plan by 1–3 cm while the sentry drives and
  log the yaw/pitch settling time. 60 ms should cover it; set `AIM_JUMP_HOLD_S` to the measured time.
  Then confirm drive-phase fire is not starved against a real moving target.
  [Chase-mode jump hold](../firmware/MCBV3/README.md#chase-jump-hold).
- **AIM-cycles — MCBV3 sentry — unmeasured:** Flash with `aim-timing=true`, track a moving, spinning target with
  panel switches and the whole scheduler running, and read `aim::aim_timing` over SWD. `replan.maximum` must be at
  most 50400 cycles, `handoff` 84000 and `gate` 25200, with every `over_1ms` 0 and no missed 1 ms control
  deadline ([MCBV3 #141](https://github.com/Thornbots/MCBV3/pull/141), [budgets](../firmware/MCBV3/README.md#mcbv3-aiming-planner)).

- **B-manager-ticks — thornbots_pkg — pending:** With the real camera, cover and uncover a tracked plate. The
  TARGET_STATE clear should follow track loss within about one 5 ms decision tick of the confidence crossing,
  and no clear should come while detections keep arriving. A 5 Hz refresh tick that falls at an estimate's
  own stamp now forwards the previous model, then the estimate is judged; check refreshes still reach the MCB
  about every 200 ms while tracking.

- **B-uncertainty-limits — thornbots_pkg — unmeasured:** The target manager's `max_assign_*_std_*` limits are
  0 (off). Record `/cv/tracker/target_state` `variance` and `yaw_rate_variance` while tracking a plate held,
  moved, spun and partly covered at 1–6 m, and note the largest std on each while tracking was good. Set each
  launch argument just above that, repeat, and expect no extra clears while the plate is visible and faster
  clears when it goes wrong. [Assignment rules](../ros2_dji_serial_bridge/UART_PROTOCOL.md#target-assignment-update-and-clear).

- **B-target-state-rate — thornbots_pkg / bridge / MCBV3 — pending:** With `drift_tolerance_m` 0.02, track a
  moving plate while the sentry drives. TARGET_STATE should reach the MCB at about the detector rate (~60 Hz,
  about half the 115200 baud link) with no mailbox loss or POSE/RELOCALIZE delay, and the head should follow
  the plate without stepping. [Resend tolerance](../ros2_dji_serial_bridge/UART_PROTOCOL.md#target-assignment-update-and-clear),
  [sim measurements](https://github.com/Thornbots/thornbots_workspace/blob/bdc3303713d41669591bfcd9a3642f913d155442/docs/investigations/drive-gimbal-tracking-2026-11-28.html).

Software tests cover capture stamps from the selector to the UART. For B-timing, measure residual
UART/camera delay on the robot before selecting physical latency compensation.

## Parked localization

- **RECOVERY-start — sentry_localization — pending, do first:** Start normally as red and as blue at the team start.
  The map pose should match the start, and `Withholding` must not keep repeating in the log
  ([localization #69](https://github.com/Thornbots/sentry_localization/pull/69)).
- **REBOOT-heading — thornbots_pkg / MCBV3 — pending, required before `recover_after_mcb_reboot:=true`:** Parked 2 m from the
  start with the head turned about 90°, reset only the MCB; keep the Jetson running. Compare POSE yaw with the real heading
  before the first RELOCALIZE. With recovery off, the robot must stay parked
  ([thornbots_pkg #130](https://github.com/Thornbots/thornbots_pkg/pull/130)).
- **SHOVE-match — rf2o / sentry_localization — pending:** Compare `/localization/map_odom` with tape marks before and after
  each: shove the parked robot 0.3 m and then 0.6 m, spin it at full speed, and drive past a long flat wall. It should end
  within 0.4 m each time, and never jump while parked. If it's worse than with `max_good_speed: 0`, leave it at 0
  ([localization #78](https://github.com/Thornbots/sentry_localization/pull/78)).
- **CARRY-games — sentry — not needed while we power-cycle between games:** After a practice game, move the robot from the pipes point back to the Starting Zone
  without restarting, once lifted and once rolled. Record `/localization/map_odom`, `/odom`, `/mcb/navigation_odom`,
  `/dji_serial_bridge/relocalize`, `/scan` and `/joint_states`. `/mcb/navigation_odom` must be within 0.3 m of the taped
  start before the next game, and the route must then run. Until this passes, power-cycle the whole robot in the Starting
  Zone between games ([sim #200](https://github.com/Thornbots/sim/issues/200)).
- **MAPPING-start — thornbots_pkg / sentry_localization — pending:** Start at the team start with
  `LOCALIZATION_MODE=mapping` and a referee team. `/dji_serial_bridge/relocalize` must show that start within
  5 s (proposed) of the EKF starting, and `/mcb/navigation_odom` must publish. Parked, turn the head 180°: the position must
  move under 0.1 m (proposed) ([thornbots_pkg #121](https://github.com/Thornbots/thornbots_pkg/pull/121),
  [localization #67](https://github.com/Thornbots/sentry_localization/pull/67)).
- **RECOVERY-kill — sentry_localization — pending:** Parked, `sudo pkill -KILL -x` each of `rf2o_laser_odom`,
  `passthrough_odo`, `ekf_input_publi`, `map_pose_publis`, `ekf_node` and `localization_ba`. Each should restart in about
  2 s, with `/localization/map_odom` valid again within about 10 s and unchanged. Drive 2 m and repeat the last two;
  note the age in `AMCL restarted: resuming at` (10 s limit; up to 8.2 s off-robot)
  ([localization #70](https://github.com/Thornbots/sentry_localization/pull/70), [#71](https://github.com/Thornbots/sentry_localization/pull/71)).
- **DISPLACED-restart — sentry_localization — pending:** Assign a team, let it start, drive 2 m and restart
  `thornbots`. CV must stay up with `NAVIGATION UNAVAILABLE` logged; back at the start, navigation should resume
  ([localization #65](https://github.com/Thornbots/sentry_localization/pull/65)).
- **LATE-scan — sentry_localization — unmeasured:** Bag straight 2 m legs both ways at 2 m/s or more, head still.
  `ros2 run sentry_localization scan_timing_test` guides the drive and gives `scan_pose_time_offset_s`. Average four
  headings a quarter turn apart before using it ([steps](../sentry_localization/README.md#scan-timing-test)).
- **T39 — rf2o / sentry_localization — open; references enabled by default, robot run confirms:** Bound parked rf2o drift. Parked, rf2o
  integrated scan-to-scan match noise (about 0.55 mm/s, head still or slewing) and the EKF follows its x/y; wheels held
  still. `reference_scans` is now on by default in `sentry_localization`'s `rf2o.yaml` (enabled before this robot run by user
  decision 2026-11-15, validated in sim; [sentry_localization #18](https://github.com/Thornbots/sentry_localization/pull/18)).
  Once `/odom` has held still for 2 s, rf2o keeps one anchor scan per park (7.5 s lifetime) and prewarps the stamped head
  offset, not "the same head angle" (`CLaserOdometry2DNode.cpp` `findReference`). Sim `mcb_parked` p95 was 0.002-0.009 m in every cell
  in earlier Renode runs (was up to 0.090 m) and 0.005-0.025 m on 2026-11-16 hosted runs, and a 4 cm shove with the
  wheels held still shows up (`parked_push`). AMCL can still update while parked:
  `map_pose_publisher` sends no-motion update requests when the backend pose is older than 0.5 s. Next: the robot run confirms
  this parked with the head idle and turning for idle looks, and a hand shove; follow the
  [parked acceptance procedure](../sentry_localization/README.md#robot-parked-acceptance). `mcb_parked` keeps its 0.15 m p95 gate.
  [reference scans](../rf2o_laser_odometry/README.md), [parked gate](../sim/README.md#floors-and-limits).
- **T41 — thornbots_pkg / firmware — unmeasured:** Confirm absolute RELOCALIZE on the robot: after boot
  and after driving, the MCB's navigation position should match the AMCL field pose within the sim result
  (0.087 m RMS), with no rejected-jump lockout. [Relay gates](../thornbots_pkg/README.md#mcb_relay).

## Lidar and camera

- **SEED-retry — sentry_localization — pending:** Start with the lidar unplugged, run
  `pkill -KILL -f 'localization_backend amcl'` in the container, then plug it in: AMCL should localize from the team
  start. Then drive and kill `ekf_node`: expect `Navigation continues after the EKF restart`
  ([sentry_localization #74](https://github.com/Thornbots/sentry_localization/pull/74)).
- **ENGINE-hang — isaac-ros-startup — pending:** With a saved plan, reboot, set `ENGINE_LOAD_TIMEOUT_S=1` and start:
  expect one restart, then `running without detections, no further restart`, then detections once the load finishes.
  The plan and its `.sha256` stay unchanged. Clear the setting afterwards
  ([startup #46](https://github.com/Thornbots/isaac-ros-startup/pull/46)).
- **ENGINE-plan — isaac-ros-startup — pending:** With the ONNX present, re-run `install.sh` and start: the log
  should show `engine plan loaded and marked complete` with no rebuild. Then stop, delete the plan's `.sha256`,
  run `truncate -s 1M` on the plan and start: expect one restart, a rebuild, then detections
  ([startup #43](https://github.com/Thornbots/isaac-ros-startup/pull/43)).
- **EXTRINSICS-slow — Realsense_ROI_Depth_Rectifier — pending:** Remove the TensorRT plan so the engine rebuilds
  at boot. The log must show `Extrinsics accepted by /roi_depth_node.` and no `NOT forwarded`, then
  `/cv/panel_detections` with a plate in view ([ROI depth #29](https://github.com/Thornbots/Realsense_ROI_Depth_Rectifier/pull/29)).
- **YOLO-exit — realsense-yolov8-nitros-bridge — pending:** Start with the camera unplugged and kill
  `component_container_mt`: the stack should restart after about 5 s. `systemctl stop thornbots` must stay stopped
  with no failure ([YOLO bridge #28](https://github.com/Thornbots/realsense-yolov8-nitros-bridge/pull/28)).
- **LIDAR-unplug — sllidar_ros2 — pending:** Unplug the lidar for 10 s while running, then replug it: expect
  `Lidar scans lost`, then `/scan` and `/scan_odom` again ([sllidar #22](https://github.com/Thornbots/sllidar_ros2/pull/22)).
- **ROI-range — Realsense_ROI_Depth_Rectifier — unmeasured:** Compare `depth_m` with a tape measure at 1, 3 and
  5 m with a wall behind the plate, and confirm 60 Hz on the Orin
  ([ROI depth #30](https://github.com/Thornbots/Realsense_ROI_Depth_Rectifier/pull/30)).
- **LIDAR-start — sllidar_ros2 / thornbots_pkg — pending:** Start with the lidar unplugged, then plug it in;
  `/scan` and `/scan_odom` should recover without restarting the stack ([sllidar #19](https://github.com/Thornbots/sllidar_ros2/pull/19)).
- **LIDAR-stamp — sllidar_ros2 — unmeasured:** With the chassis still, pan the head both ways at three or more
  speeds, with `stamp_from_first_sample` off and then on (`lidar_stamp_from_first_sample` in `auto.launch.py`). Record `/scan_raw`, `/scan`, `/tf` and `/tf_static`, and
  fit heading error against pan speed. Turn it on only if its offset is about half of `scan_time` (44 ms), agrees
  within about 10 ms between directions and runs, and scatters no more than with it off
  ([steps](https://github.com/Thornbots/sllidar_ros2/pull/24), [#279](https://github.com/Thornbots/thornbots_workspace/issues/279)).
- **T23 — sentry_localization / thornbots_pkg — hardware pending:** After merged stage 1 idle looks,
  measure robot rf2o steps with the head idle. Before turning on `enable_lidar_tracker` or `lidar_looks`, check ray order
  and scan stamps while the head turns, drift during looks, false tracks, detection range and CPU load
  ([thornbots_pkg #135](https://github.com/Thornbots/thornbots_pkg/pull/135)).
  [Moving lidar](../sentry_localization/README.md#contract-with-thornbots_pkg),
  [idle looks](../thornbots_pkg/README.md#point_to_cv_target).
- **T45 — v6 model for old and LED panels — unmeasured, each robot:** One model, `yolo26s_26_midseason` v6, reads both
  the old sticker panels and the 2027 LED panels, and puts its corners 0.131 × 0.055 m apart on both. So every robot runs
  the same model and the same `armor_geometry.yaml`, whatever it faces. `OPEN_V6_NAME`, `OPEN_V6_SHA256` and
  `OPEN_V6_CONFIDENCE` are filled in after v6's final check; don't start before then. `<COMMIT>` is the `nightly`
  workspace commit that merged [#364](https://github.com/Thornbots/thornbots_workspace/pull/364). **Copy the current
  model off the sentry first, and don't wipe the sentry: it has the only copy.** Run everything on the robot, in
  `~/workspaces/isaac_ros-dev`, unless a step says otherwise. If a command fails, stop there and ask.
  1. **Save the current model** (once, not per robot). On archlinux, in a
     [trained-models](https://github.com/Thornbots/trained-models) checkout, run `tools/archive_from_robot.sh`. It
     copies the sentry's `yolo26s_26_midseason_v4.onnx`, checks it and opens a PR. Go on only when that PR holds
     SHA-256 `f2f80c1c19ad8b209508551eb88240d64dd84b6336e545930dd8a985b390d6a6`. Leave the old `.onnx`, `.plan` and
     `.sha256` on every robot.
  2. **Record what the robot runs now.** The `git status` must print nothing, and `.robot-image` must exist.

     ```sh
     git -C src status --short
     git -C src rev-parse HEAD | tee ~/t45-commit
     cp .robot-image ~/t45-robot-image && cat ~/t45-robot-image
     sudo cp /etc/thornbots/launch.env /etc/thornbots/launch.env.before-t45
     ```
  3. **Turn the service off.** The overlay links to the checkout, so a power cycle halfway would start a half-updated
     stack.

     ```sh
     sudo systemctl disable --now thornbots
     ```
  4. **Copy the model.** Download v6's 960×544 ONNX from its
     [trained-models release](https://github.com/Thornbots/trained-models/releases) and copy it to the robot as the file
     below. This must print `OPEN_V6_SHA256`:

     ```sh
     sha256sum isaac_ros_assets/models/yolo26/OPEN_V6_NAME.onnx
     ```
  5. **Update and rebuild.** `rev-parse` must print `<COMMIT>`. If `--check` reports a mismatch, run
     `src/isaac_ros_common/scripts/pull_robot_image.sh sha-<COMMIT>-arm64-jetpack` (needs internet), then go on.

     ```sh
     git -C src fetch origin
     git -C src switch nightly
     git -C src merge --ff-only <COMMIT>
     git -C src submodule update --init --recursive
     git -C src rev-parse HEAD
     src/isaac_ros_common/scripts/build_robot_overlay.sh --check
     src/isaac_ros_common/scripts/build_robot_overlay.sh
     ```
  6. **Edit the settings:** `sudo nano /etc/thornbots/launch.env`. `install.sh` keeps this file, so nothing else updates
     it. Add any line that's missing:

     | Setting | Value |
     | --- | --- |
     | `ENGINE_REL_PATH` | `isaac_ros_assets/models/yolo26/OPEN_V6_NAME_fp16.plan` |
     | `ONNX_REL_PATH` | `isaac_ros_assets/models/yolo26/OPEN_V6_NAME.onnx` |
     | `NETWORK_IMAGE_WIDTH` | `960` |
     | `NETWORK_IMAGE_HEIGHT` | `544`; any other size stops the start |
     | `CONFIDENCE_THRESHOLD` | `OPEN_V6_CONFIDENCE` |
     | `USE_WS_OVERLAY` | `true`; older files say `false`, which ignores the overlay you just built |
     | `THORNBOTS_IMAGE` | blank, or it overrides `.robot-image` |
     | `YOLO_DECODER` | `yolo26` |
     | `NUM_KEYPOINTS` | `4` |
     | `NUM_CLASSES` | `8` |
     | `DUPLICATE_IOU_THRESHOLD` | `0.6` |
     | `YOLO_LAUNCH_ARGS` | nothing that sets one of the values above |
  7. **Install and start.** `install.sh` turns the service back on for later boots. The first start builds the engine,
     which takes minutes.

     ```sh
     sudo src/isaac-ros-startup/install.sh
     sudo systemctl start thornbots
     journalctl -u thornbots -f
     ```
  8. **Check what loaded.** In the log, `engine plan:` must name `OPEN_V6_NAME_fp16.plan` (with `.building` on the first
     start), and the `vision:` line must show the same file, `input=960x544`, `confidence=OPEN_V6_CONFIDENCE` and
     `spacing=0.131 length=0.055`. Once the log says `Loaded node '/roi_depth_node'`, ask the running nodes. This must
     print the same confidence, 0.131 and 0.055:

     ```sh
     docker exec -u admin thornbots-runtime bash -c '
       source /opt/ros/jazzy/setup.bash
       cd /workspaces/isaac_ros-dev && source install/local_setup.bash
       export FASTRTPS_DEFAULT_PROFILES_FILE=$PWD/src/thornbots_pkg/config/fastdds_local.xml
       get() { ros2 param get --no-daemon --spin-time 10 "$@"; }
       get /yolo26_decoder confidence_threshold
       get /roi_depth_node plate.light_bar_spacing_m
       get /roi_depth_node plate.light_bar_length_m'
     ```
  9. **Check range before firing.** Do this with an old panel and a lit LED panel. Face each head-on, at about 2 m and
     then 4 m from the colour camera by tape measure. Read `depth_m` with the same command, replacing the `get` lines
     with `ros2 topic echo /cv/panel_detections`. It should be within about 5%; write down all four readings. If only the
     LED panel reads about a third short (1.4 m at 2 m, 2.7 m at 4 m), the robot is running v5: check `launch.env`.
  10. **Check detection.** Team colours and numbers are right on both kinds (an old 2 reads as 4, and an old sentry
      panel as 7), and inference keeps up with the 960×540, 60 fps colour stream under load.
  11. **Look for false detections before the first aiming test.** With firing disabled and no panels in view, let the
      camera look around the room for a minute while `/cv/panel_detections` is echoing. Write down what it was
      looking at for every detection. Signs with letters fooled v5.

  **To go back to the old model only**, restore its settings. The geometry stays; this works for v4, not v5:

  ```sh
  sudo cp /etc/thornbots/launch.env.before-t45 /etc/thornbots/launch.env
  sudo systemctl restart thornbots
  ```

  **To undo the software update too**, run all of this. It keeps the new model file, which does no harm:

  ```sh
  sudo systemctl disable --now thornbots
  git -C src checkout --detach "$(cat ~/t45-commit)"
  git -C src submodule update --init --recursive
  cp ~/t45-robot-image .robot-image
  src/isaac_ros_common/scripts/build_robot_overlay.sh
  sudo cp /etc/thornbots/launch.env.before-t45 /etc/thornbots/launch.env
  sudo src/isaac-ros-startup/install.sh
  sudo systemctl start thornbots
  ```

  The log's `engine plan:` line must name the old model again.
- **SENTRY-drift — robot run — open:** Angle compensation ([thornbots_pkg #18](https://github.com/Thornbots/thornbots_pkg/pull/18))
  and the RF2O scan-size guard ([rf2o #10](https://github.com/Thornbots/rf2o_laser_odometry/pull/10)) are merged; measure
  stationary drift (was 1–2 m) and moving scan acceptance under AMCL on the robot.
- **T37 — camera/CV packages — unmeasured:** Measure camera copy latency and CPU/GPU cost on Orin before choosing
  zero-copy. [Copy boundary](../realsense-yolov8-nitros-bridge/README.md#copy-boundary).
- **CHAIN-bench — thornbots_pkg / MCBV3 — bench measured, robot pending:** On a bench Orin Nano at 960×544 (v5 model,
  recording on, stand-in camera, lidar and MCB), no picture dropped. The slowest 1% reached the tracker in
  14.7–15.2 ms with MCB firmware that sends POSE in every slot, 24.6–24.7 ms with firmware that skips one for
  REF_SYS. On the sentry, flash the new firmware, check `ros2 topic hz /dji_serial_bridge/pose` reads about 100 Hz,
  then record a real 60 Hz bag with a target in view and run `chain_benchmark --bag` three times: no `WARNING` line
  and no dropped frames. [Full-stack frame time](../thornbots_pkg/README.md#full-stack-frame-time),
  [benchmark](../thornbots_pkg/README.md#chain-benchmark).
- **T42 — realsense-yolov8-nitros-bridge — unmeasured:** Confirm the colour sensor takes manual exposure
  (`ros2 param get` `rgb_camera.enable_auto_exposure`, `exposure`, `gain` on the camera node), check that
  exposure 30 is 3 ms and not 30 µs, then tune exposure/gain under field lighting for blur, brightness and
  flicker. [Camera profile](../realsense-yolov8-nitros-bridge/README.md#camera-profile).
- **T43 — CV keypoint pipeline — unmeasured:** With T45's model running (`decoder:=yolo26`, the boot
  default), confirm TensorRT's output reaches `Yolo26DecoderNode` as `[1,300,18]` and
  `/cv/armor_keypoints` tracks frames 1:1; measure keypoint pixel noise, published-normal fraction and
  normal yaw error against a plate at known pose, and check `armor_geometry.yaml` (0.131 × 0.055 m from
  CAD) as in PLATE-yaw step 1. [Keypoint plate pose](../Realsense_ROI_Depth_Rectifier/README.md#keypoint-plate-pose).
  Also dump one frame's 960x544 encoder tensor from Isaac's DnnImageEncoder and compare it with
  sim's CPU letterbox (`onnx_armor_inference.py`, bilinear): the image bench's encoder parity is
  unverified on the Mac.
- **PLATE-yaw — roi_depth_query / target_tracker — unmeasured, after T43:** Checks the plate angles that
  `target_tracker` fuses by default (`use_measured_normal`, on) on this robot's panels, and turns them off
  if they don't help. Two people: one holds the sentry's remote, one records in the robot's container
  terminal. [Yaw std](../Realsense_ROI_Depth_Rectifier/README.md#keypoint-plate-pose),
  [switch](../thornbots_pkg/README.md#measured-plate-normals).

  **Safety, before power and before every start:** no projectiles anywhere on either robot (hoppers and
  feed paths empty); the sentry remote's right switch in the middle and left switch not up; e-stop in the
  remote holder's hand; safety glasses on everyone; 3 m of clear floor around both robots. Nobody steps
  inside it while a recording runs. The opponent stays unpowered, or powered with its drive off, except in
  the spinning case. The sentry stays in its normal boot (`thornbots` service) and doesn't move.

  1. **Panel size.** Use old sticker panels: on LED panels the keypoints mark where the old strips would end, not
     lit LEDs, so there is nothing to measure. With a ruler, measure on two of the opponent's panels the
     distance between the middle lines of the two lit strips (across) and the length of one lit strip
     (along). On a T43 keypoint overlay, check the keypoints sit on those points. Both must be within 2 mm of
     `plate.light_bar_spacing_m` (0.131) and `plate.light_bar_length_m` (0.055) in `armor_geometry.yaml`.
     If not, stop: write the numbers here and fix the file first. A wrong size reads as a turn, and the
     node can't notice it.
  2. **Floor marks.** Tape a line on the floor straight ahead of the sentry's camera, with crosses at 2, 3
     and 4 m. At 3 m, tape the opponent's chassis outline square to the line (0°), and turned 20° and 45°
     to the left, set with a protractor against the line. The outlines are the real headings, good to
     about ±2°.
  3. **Corner noise.** Opponent on the 2 m cross, then the 4 m cross, square to the camera. For 20 s each,
     run `ros2 topic echo --csv /cv/armor_keypoints > corners_<range>.csv`. In a spreadsheet, take the
     standard deviation of each corner's x and y column, and write the largest down here (px).
  4. **Head-on readings.** Opponent on its 3 m, 0° outline. For 20 s run
     `ros2 topic echo /cv/panel_detections | grep normal_yaw_std > headon.txt`, then
     `awk '{n++; if ($2 > 2.0) k++} END {print k / n}' headon.txt`. It must print 0.95 or more: at least
     95% of head-on readings must say their yaw is unknown (σ above 2 rad).
  5. **Targets, normals on and off.** For each case, record 20 s with normals on, then 20 s off
     (`ros2 param set /target_tracker use_measured_normal true`, then `false`):
     `ros2 topic echo /cv/tracker/target_state --field yaw | grep -v -- --- > <case>_<on|off>.txt`, and
     the same with `--field yaw_rate` in the spinning case. Cases: still on the 0°, 20° and 45° outlines;
     still at 20° with every panel but the facing one covered with card; still at 20° with the facing
     panel half covered; spinning in place at 3 m (its driver spins it at about 1 turn/s; everyone else
     stays outside the clear floor). Set the switch back to `true` at the end.
     - While normals are on, the tracker log shows a "measured normals: N accepted, ..." line every 5 s,
       counting only those 5 s. In the 20° and 45° cases, N must be above 0 in every line.
     - `yaw` follows whichever panel is tracked, so it can jump by whole quarter turns (1.571 rad) and two
       recordings can differ by them. That isn't an error: remove them with
       `=x-ROUND(x/(PI()/2),0)*PI()/2`, which leaves a value within ±0.785.
     - Still cases: the reference is the mean of `0deg_off.txt`, quarter turns removed. A row's yaw error is
       yaw − reference − the outline's turn (in rad, 20° = 0.349, 45° = 0.785), quarter turns removed. Take the
       95th percentile of its absolute value over the 20 s (spreadsheet `PERCENTILE(…, 0.95)`). **Not worse**
       means on ≤ off + 0.05 rad (3°): the bench's seed-to-seed spread is about 0.02 rad and the tape's
       about 0.035.
     - Spinning: count turns with a stopwatch over the 20 s. The mean `yaw_rate` must be within 10% of
       2π × turns / 20 in both settings. With normals on, the change in `yaw` from one row to the next,
       quarter turns removed, must stay within ±0.5 rad (1 turn/s is about 0.2 rad per row at 30 Hz).
  6. **Off switch.** With normals on, a "measured normals" line appears every 5 s while a panel is in view.
     Run `ros2 param set /target_tracker use_measured_normal false`: no new line may appear for 15 s. Set
     it back to `true` and the lines must come back within 10 s. After step 7, restart with
     `sudo systemctl restart thornbots` and check `ros2 param get /target_tracker use_measured_normal`
     reads the decided value.
  7. **Decide.** Keep normals on (no `launch.env` change) only if step 1 matches, the largest corner std
     from step 3 is at most 2 px, step 4 prints 0.95 or more, and step 5 is not worse in every still case
     and passes spinning. Otherwise turn them off: add `use_measured_normal:=false` to `AUTO_LAUNCH_ARGS`
     in `/etc/thornbots/launch.env`, keeping any arguments already there. Corner noise of 2-3 px is the
     known weak spot: in sim at 3 px, normals still beat off on turned still targets but make moving
     targets' yaw p95 about 0.035 rad worse. Write every number here either way; the bench can rerun at
     the measured size and noise (`plate_bar_spacing_m:=`, `plate_bar_length_m:=`,
     `normal_keypoint_px_std:=`).
- **D435 noise — camera / sim — unmeasured:** Measure depth and bearing noise, detection dropout, publish latency and
  yaw bearing damping, to replace sim's estimates.

## Robot acceptance

- **DDS-startup — isaac-ros-startup — pending, each robot:** Pull, run `sudo bash install.sh` and restart
  `thornbots` with `THORNBOTS_REMOTE_DDS=false`. `journalctl -b -u thornbots | grep '\[boot\]'` must show
  `DDS profile …/config/fastdds_local.xml, range unset`, with no `WARNING: no …fastdds_local.xml`. With the full
  stack running, Foxglove must show live `/detections_output`, `/cv/panel_detections` and
  `/color/image_raw/compressed`, and the run's bag must hold messages on those and `/color/camera_info`
  (bag and video recording on, the defaults). Then set `THORNBOTS_REMOTE_DDS=true`, restart, and confirm that
  `ros2 node list` on a laptop with the same `ROS_DOMAIN_ID` still lists the robot's nodes; restore the setting.
  On the new image, `docker exec thornbots-runtime dpkg -l ros-jazzy-fastrtps` must show 2.14.8 or newer
  ([Remote DDS](../isaac-ros-startup/README.md), [startup #47](https://github.com/Thornbots/isaac-ros-startup/pull/47),
  [common #41](https://github.com/Thornbots/isaac_ros_common/pull/41)).
- **RULES-S2 power — MCBV3 sentry — pending:** With the referee system connected, drive and spin in a 3v3 countdown
  and in game. The buffer must never reach 0 J and the chassis must never be cut. Unplug the referee UART: it must
  still drive, capped at 80 W. When a Sentry Tournament mode is available, record its game type and confirm a 120 W
  limit ([MCBV3 #182](https://github.com/Thornbots/MCBV3/pull/182)).
- **YAW-play — firmware — pending:** Motors off, hold the chassis still and rock the sentry head by hand. Record how
  far it turns freely. The control sim assumes 0.7–3°; outside that, refit it ([MCBV3 #177](https://github.com/Thornbots/MCBV3/pull/177)).
- **YAW-shake — firmware — pending:** After flashing, record 60 s of patrol with a full and a light hopper: 5–15 Hz
  yaw RMS in POSE must be under 0.3°. Watch a 90° slew and a spin start for overshoot or new buzzing
  ([MCBV3 #178](https://github.com/Thornbots/MCBV3/pull/178)).
- **ROUTE-doorway — nav_pkg / MCBV3 sentry — pending:** Run the `pipes` route three times as each team on the
  real field. No wall contact, no goal spin before the chassis is through the doorway, and at least 37 mm on each
  side; record the minimum ([MCBV3 #132](https://github.com/Thornbots/MCBV3/pull/132), [#148](https://github.com/Thornbots/MCBV3/pull/148),
  [nav_pkg #9](https://github.com/Thornbots/nav_pkg/pull/9)).
- **ROUTE-restart — nav_pkg / thornbots_pkg — pending:** Kill `waypoint_nav` on the doorway leg. It should return in
  about 2 s and its next target should be 2, not 0 ([nav_pkg #15](https://github.com/Thornbots/nav_pkg/pull/15),
  [thornbots_pkg #123](https://github.com/Thornbots/thornbots_pkg/pull/123)).
- **NODE-respawn — thornbots_pkg — pending:** Parked, run `sudo pkill -KILL -x dji_serial_brid`: POSE should
  return in about 2 s. Repeat with `mcb_relay` and `target_tracker`. Kill one again and run
  `systemctl stop thornbots` within 2 s: it must stay stopped with no failure ([thornbots_pkg #119](https://github.com/Thornbots/thornbots_pkg/pull/119)).
- **ROUTE-second-game — nav_pkg — pending:** Run two games without restarting; the second should leave through the
  doorway ([nav_pkg #13](https://github.com/Thornbots/nav_pkg/pull/13)).
- **ROUTE-no-referee — nav_pkg — pending:** Boot with no referee: `/dji_serial_bridge/nav_goal` must stay silent
  for 60 s (proposed). Connect it: goals start on the correct team's side. Unplug it again: the team must not change
  ([nav_pkg #12](https://github.com/Thornbots/nav_pkg/pull/12)).
- **IDLE-boot — thornbots_pkg — pending:** Restart the Jetson stack away from the boot spot; the head must not turn
  back toward it or pitch at the floor ([thornbots_pkg #108](https://github.com/Thornbots/thornbots_pkg/pull/108)).
- **Muzzle speed — MCBV3 — pending:** Nightly sentry firmware shoots at 23 m/s, starting at 5310 RPM
  ([MCBV3 #195](https://github.com/Thornbots/MCBV3/pull/195)). Pass this before any match on it: fire 10 sentry shots
  and read each speed the barrel reports on the MCB (`bulletSpeed`). The first, untrimmed shot should be about
  23 m/s and every shot below 25 m/s. Then check impacts at 2, 4 and 6 m
  ([MCBV3 #173](https://github.com/Thornbots/MCBV3/pull/173)).
- **Shot height — sentry — pending:** Measure the angle between the camera and the barrel, and how high shots land at
  1, 2 and 4 m. Shots should land on center at all three ([shots land high](BLOCKED.md#shots-land-high)).
- **UART-cold-boot — bridge — pending:** Cold-boot the sentry at least three times with the MCB connected. If the
  fault appears, the log shows `UART TX dead on`, then `UART TX is accepting and draining bytes again`, and the
  MCB receives without a restart ([bridge #59](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/59)).
- **UART-replug — bridge — pending:** With the stack running, unplug and replug the MCB's serial link: POSE should
  resume without a restart, within 30 s ([bridge #63](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/63)).
- **Sentry match Wi-Fi acceptance:** eduroam (priority 20, ClearPass-registered)
  autoconnects on sentry, standard and dev; sentry rejoined after a reboot
  2026-10-30. Hero still needs it. Install the
  [opt-in](../isaac-ros-startup/README.md#match-wi-fi-disconnect-opt-in), reject
  isolated battle frames, confirm three consecutive battle messages disconnect
  every Wi-Fi device with no reconnect after match/container restart, and that
  the next reboot restores autoconnect. Check journal, SSH/Foxglove loss and no
  clock step.

- **T38 — robots — open:** All four Orins run JetPack 7.2.1/Jazzy; none has passed robot acceptance. On each: check
  `ttyTHS1` (stop `thornbots` and disconnect the MCB before a UART loopback), the RPLIDAR (`/host-dev/rplidar`, the udev symlink) and the RealSense at USB 3;
  [rebuild the engine](../realsense-yolov8-nitros-bridge/README.md#full-robot-pipeline) that `ENGINE_REL_PATH` in
  `/etc/thornbots/launch.env` names. Then stop the service, run the manual
  [full pipeline](../realsense-yolov8-nitros-bridge/README.md#full-robot-pipeline) with that file's model, size and
  decoder, check the launch log's `network:` line against it, and measure camera FPS (60), YOLO FPS and
  camera-to-`TargetState` latency with a tracked
  panel in view, using
  [`room_check -p camera:=true`](../thornbots_pkg/README.md#parked-room-health-check); re-measure the Fast DDS invariants
  (Fast DDS 2.14). Standard's reflash launch hold was
  removed 2026-10-26; `thornbots` starts at boot there too.
- **T21 — localization / startup — pending:** Collect maps/logs/bags from five-minute real-floor runs, including T27
  clock-validation artifacts. [Run artifacts](../isaac-ros-startup/README.md#use),
  [map persistence](../sentry_localization/README.md#launchlocalizationlaunchpy).
- **MCB-I2C — MCBV3 sentry — unverified on hardware:** Flash the sentry with the I2C startup-stall fix
  ([MCBV3 #152](https://github.com/Thornbots/MCBV3/pull/152)) and the I2C2 IRQ-starvation / stuck-bus recovery fix
  ([MCBV3 #158](https://github.com/Thornbots/MCBV3/pull/158)). Cold-boot repeatedly and confirm POSE `odom_status`
  reaches 0 (pods) within 1 s every time. Run separate SDA-low and SCL-low fault-and-release tests while streaming
  continuous UART traffic; verify an `USART1` ISR-entry `ORE` counter or SWD trace (since the ISR clears `SR.ORE`)
  records zero overruns and reconcile sent `PING` frames with their echoes across each fault window (since entire
  dropped frames leave CRC error counters unchanged) while `odom_status` returns to 0 (`ODOM_PODS`).
  Include the read-deadline fix ([MCBV3 #181](https://github.com/Thornbots/MCBV3/pull/181)): power-cycle the MCB after
  flashing. On each cold boot `odom_status` must stay 0 for 60 s and POSE x/y must follow when the robot is pushed.
  If it stays 2, make the robot safe, halt twice over SWD about 1 s apart and compare `drivers.i2c.odom.lastSuccessMs`;
  if it does not advance, scope SDA/SCL.
  Sim and hosted tests do not model real bus hangs or I2C2 interrupt timing.
  [Odometry](../firmware/MCBV3/README.md#aim-and-navigation-odometry).
- **CAM-hub — startup / hero — hero confirmed, others unmeasured:** The camera hub power-cycle
  ([startup #19](https://github.com/Thornbots/isaac-ros-startup/pull/19)) is off unless `CAMERA_POWER_HUBS` is set in
  `launch.env`. Hero (`"2-1 1-2"`) enumerated its D435i after a warm reboot with the cable untouched on 2026-10-30
  (RealSense node up at 30.2 s; about 7 s added to boot). Still open: a cold boot on hero, and on each other robot
  find the hub IDs with `lsusb -t`, set `CAMERA_POWER_HUBS`, then confirm the camera enumerates after a cold and a warm
  boot and that a present camera is not power-cycled. [Design notes](../isaac-ros-startup/README.md#design-notes).
- **T21 shots — bridge / MCBV3 — pending:** Deploy matching firmware/ROS using the current wire format, then:
  - Validate lit-panel depth, bridge `pose>0`, field-aligned raw POSE and held aim across RELOCALIZE. Send a navigation
    correction only when the offset changes; driving alone must not trigger repeated fixes every 0.3 s.
    [Firmware coordination](../ros2_dji_serial_bridge/README.md#where-the-firmware-stands).
  - Check that idle looks never fire and that the MCB's TARGET_STATE ages, replan period and indexer latency hold on
    hardware; measure UART/USB transit, which the ages leave uncorrected.
    [TARGET_STATE contract](../ros2_dji_serial_bridge/UART_PROTOCOL.md#target_state-id7--tracked-enemy-armor-model).
  - Verify muzzle speed below 25 m/s on a stand, with eye protection and accessible e-stop.
- **T27 — startup — mitigation unvalidated:** Test an air-gapped sentry boot with Wi-Fi enabled mid-run.
  [Clock-step mitigation](../isaac-ros-startup/README.md#design-notes).
- **T34 — startup — unmeasured:** Measure power-on to useful CV/localization on sentry, hero and standard, including
  UEFI/GPU recovery; target under one minute. [Boot instrumentation](../isaac-ros-startup/README.md#boot-time).

### Sentry sawtooth spin

- **Sentry chassis — pending:** With the
  [sawtooth profile enabled](../firmware/MCBV3/README.md#sentry-sawtooth-spin),
  record chassis yaw rate through several cycles and a stop and restart.
  Check the measured speed range and period, the reset at minimum speed,
  and tracking through the speed drop under the chassis power limit.

## Consolidated hardware checks

- **Base tilt — firmware / aim:** With gimbal motors off, tip the sentry chassis a few degrees toward the barrel and
  back. POSE `head_pitch` must change by about the barrel's world tilt (down positive) and return to the encoder
  value within a few seconds; tipping sideways must not change it. Otherwise `IMU_BARREL_FORWARD`/`PITCH_UP_SIGN`
  do not match the board mount: set `PITCH_HOLDS_WORLD` to `false` before running the sentry.
  Chicken mode is on ([MCBV3 #179](https://github.com/Thornbots/MCBV3/pull/179)) but untested on a robot; the old loop shook the head at about 9 Hz on 2026-12-13. Next:
  (1) motors off, turn the head 90° and back three times: from the third turn, `head_pitch` moves under 1°.
  (2) Motors on, rock the chassis by hand: the barrel holds within 1–2° and stops moving within 1 s of letting go.
  (3) 60 s of patrol, full and light hopper: 5–15 Hz `head_pitch` RMS under 0.28°.
  (4) Shoot at 2, 4 and 6 m and re-check aim; the barrel sits about 1° higher than before.
  On infantry and hero, POSE `head_pitch` is now encoder plus IMU
  roll: with the head level it must read about 0, and tipping the chassis must not move the camera TF off a static
  target. [Base tilt](../firmware/MCBV3/README.md#base-tilt).
- **PITCH-world — MCBV3 infantry / hero — pending:** Motors on, stick idle, rock the chassis by hand toward and
  away from the barrel within the pitch travel: the barrel must hold within 1–2° and stop moving within 1 s of
  letting go. With the chassis tipped, switch between autoaim and manual: the head must not jump
  ([MCBV3 #155](https://github.com/Thornbots/MCBV3/pull/155), [base tilt](../firmware/MCBV3/README.md#base-tilt)).
- **IMU-recal — MCBV3 sentry / infantry / hero — pending:** With the left switch down, the right stick must pitch
  the head and not yaw it. Hold the stick fully down for 3 s: drive stops, the IMU
  recalibrates after about 6 s, and control resumes with no yaw or pitch jump. Releasing before 3 s must do
  nothing. Then check that controller drive and offset look both work again on hero and standard. Moving the left switch out
  of offset look early must cancel the hold, so holding again takes the full 3 s
  ([MCBV3 #185](https://github.com/Thornbots/MCBV3/pull/185), [7c524a9](https://github.com/Thornbots/MCBV3/commit/7c524a9)).
- **YAW-zero — MCBV3 infantry / hero — pending:** Power on with the head straight, then turn the head about 90° from
  the chassis and switch the remote off and on. Stick directions and peek headings must still follow the original
  forward, and the head must not move. Keep hands clear of the head when gimbal power returns
  ([MCBV3 #194](https://github.com/Thornbots/MCBV3/issues/194)).
  [Yaw zero](../firmware/MCBV3/README.md#yaw-zero-on-hero-and-standard), [MCBV3 #192](https://github.com/Thornbots/MCBV3/pull/192).
- **NAV-timeout — MCBV3 sentry / nav_pkg — pending, required before setting `NAV_GOAL_TIMEOUT_MS`:** Record the gaps
  between received NAV_GOALs over a full route; they must stay well under 1000 ms. Then build with 1000, stop
  `waypoint_nav` mid-drive in a cleared area, and check that the sentry brakes, holds, and drives on when goals return.
  [NAV_GOAL timeout](../firmware/MCBV3/README.md#nav_goal-timeout), [MCBV3 #191](https://github.com/Thornbots/MCBV3/pull/191).
- **HIT-ring — MCBV3 sentry / infantry / hero — pending:** Turn the head about 90° from the chassis and trigger each
  armor panel by hand. The ring on the driver's screen must show the side that was hit, and follow the head as it
  turns ([MCBV3 #186](https://github.com/Thornbots/MCBV3/pull/186)).
- **CAN-health — MCBV3 sentry — unmeasured:** Flash with `can-bus-health=true`, record 60 s of drive, spin and
  patrol, and run `tools/decode_can_health.py --bag`. Each fitted motor ID must report about 1000 feedback/s, with
  no not-ready cycles and TEC, REC and LEC all 0. Reflash the normal build afterwards
  ([MCBV3 #134](https://github.com/Thornbots/MCBV3/pull/134),
  [telemetry](../firmware/MCBV3/README.md#optional-can-bus-health-layout-v1)).
- **LIDAR-mount — bringup / localization:** Revalidate the restored upright mount translation and yaw with a head-turn fit, nose-up/down self-filter
  sectors and floor-to-scan height; update the map slice only from the measurement. Inspect `/scan_raw` between
  0.05–0.15 m before lowering the retained 0.15 m filtering margin. Validate fixed-heading rf2o against real chassis
  yaw drift, head still/slewing and moving scans. Depends on T38 and surveyed field registration.
  [Range rationale](../sentry_localization/README.md#configslamyaml).
- **T23 (continued):** Observe a real referee-triggered hit turn and verify head-idle rf2o steps near the measured
  0.7 mm still-head baseline. Measure detection range and time-to-first-detection; do not enable stage 4 from sim
  alone. Depends on software stages 2–4. [Lidar tracker](../thornbots_pkg/README.md#lidar_tracker).
- **FIELD-map — bringup / localization / startup:** Run the
  [operator workflow](../thornbots_pkg/README.md#field-day-and-room-workflow). Validate away-and-back AMCL convergence, live wall/scan agreement, real referee match boot/reboot, release image identity,
  persistence/reload and physical field coverage. Exercise both team starts after survey; verify raw-x displacement
  loss/slip on measured distances. Depends on T38/T40/T27.
- **T38 (continued):** Isolate source/pipeline loss from subscriber loss at 60 fps; verify calibrated depth, camera-to-
  odom TF at capture stamps and lit-panel depth. Measure real PING RTT and capture-to-CV latency; inspect interrupted
  MCAP integrity/replay after power loss. Rebuild per-Orin TensorRT assets before performance acceptance.
- **T34 / T27 (continued):** Exercise actual GPU failure/recovery, real disk-pressure bag pruning (it runs only at service
  start, never mid-run) and mid-run Wi-Fi without a clock step/restart. Host pruning tests (T20 merged) do not establish hardware acceptance.
  [Startup design](../isaac-ros-startup/README.md#design-notes).
- **E-discovery — common — pending:** On an image with [isaac_ros_common #38](https://github.com/Thornbots/isaac_ros_common/pull/38),
  run `ros2 node list --no-daemon --spin-time 10` five times from `docker exec -it -u admin thornbots-runtime bash`,
  then again with `-u root`. Every run must list every node the launches started; compare the topics with the bag.
  [Shell discovery](../isaac_ros_common/docker/README.md#shell-discovery).
- **T21 shots (continued):** Verify firing receipt/indexer timing and HP/heat/power gates with matching ROS/firmware
  and the current referee spec before firing. Record disconnect/reconnect controller interlocks and measured muzzle
  speed under the existing <25 m/s stand/e-stop/eye-protection requirement. [Wire](../ros2_dji_serial_bridge/UART_PROTOCOL.md).
- **MCB-engineer — firmware — calibration pending:** Calibrate engineer homing offset and power-limiter torque scaling
  before admitting engineer to CI; do not enable it from hosted fake-hardware tests.
  For arm commissioning, confirm the driven axes, coupling, tool frame, motor buses and IDs,
  encoder signs, ratios and zeros, usable strokes and homing sensors. Measure scheduler timing
  under load and verify the response to stale commands, lost feedback and faults on gravity-loaded axes.
  [Owner](../firmware/MCBV3/AGENTS.md) · [Arm control design](investigations/engineer-arm-ik-2026-12-05.md).
- **Armor stagger — sentry build — pending:** Bring the plates within the 100 mm stagger limit, then restore
  `UrdfConstants.ArmorRules` from its temporary 0.104 m.
- **SIM-plant-calibration — sim / firmware:** Measure tire/braking/suspension and board gimbal/indexer response before
  treating simulated gains, feed geometry or timing as physical calibration. Subsequent model implementation and Mini
  regressions remain [SIM-plant-model](ROADMAP.md#r-real-robot-against-sim); keep current limits while unmeasured.
  Also measure where the ball leaves: firmware assumes the bore front, 0.173 m ahead of the pitch axis, and sim's E2E
  scoring uses the axis. Don't change either before measuring. [Plant limits](../sim/README.md#mcb-emulator).
