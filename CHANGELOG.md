# Changelog

Changes integrated on `nightly` and awaiting promotion to `main`. Add entries
under Unreleased as changes land, in one of three levels, most important first
(ties newest first): **High** changes what a robot does or how you deploy/operate it, **Medium**
is a notable opt-in feature, operator tool or fix that keeps defaults, and **Low**
is internal (sim harness, CI, tests, docs, tooling). High entries must state the
real-robot impact. Link the corresponding package changes, and move entries into
a dated release section when promoting the workspace to main.

## Unreleased

### Medium — opt-in features, operator tools and fixes that keep defaults

- With remote DDS off, ROS discovery no longer reaches the next `ROS_DOMAIN_ID` on
  the same machine: the stack and container shells look for 120 participants, not
  128, which is every one a domain has ports for. Robots run one stack each, so
  nothing changes in normal use. Not run on a robot. The stack needs a rebuild and
  restart, and shells need a new image
  ([thornbots_pkg #139](https://github.com/Thornbots/thornbots_pkg/pull/139),
  [isaac_ros_common #43](https://github.com/Thornbots/isaac_ros_common/pull/43),
  [#353](https://github.com/Thornbots/thornbots_workspace/issues/353)).

## 2026-12-30

Promoted from `nightly` bdc33037. All 12 release jobs passed on the same files:
builds, package and firmware tests, and the sim suites
([results](https://github.com/Thornbots/thornbots_workspace/issues/344)). Most of
these changes haven't run on a robot. Robot acceptance stays open in
[ROBOT_TESTS](docs/ROBOT_TESTS.md).

### High — changes what a robot does or how you deploy/operate it

- **Deploy: build the new robot image before rebuilding a robot's workspace,**
  even with Nav2 off. `nav_pkg` now needs `nav2_planner`, `nav2_map_server`,
  `nav2_lifecycle_manager` and `nav2_msgs` to build, and only an image built from
  its new manifest has them ([robot image](isaac_ros_common/docker/README.md#building-the-robots-image),
  [nav_pkg #17](https://github.com/Thornbots/nav_pkg/pull/17)).

- **Real-robot behavior (sentry), reflash the MCB:** the sentry shoots at a
  constant 23 m/s instead of 22, starting at 5310 RPM, and aims about 1° lower
  (`SHOT_PITCH_DOWN_BIAS` 0.042 to 0.024 rad) now that the head no longer sags.
  Not yet run on a robot: needs [muzzle speed](docs/ROBOT_TESTS.md) at 23 m/s,
  every shot under 25 m/s, and [shot height](docs/ROBOT_TESTS.md)
  ([status](docs/BLOCKED.md), [MCBV3 #195](https://github.com/Thornbots/MCBV3/pull/195),
  [sim #216](https://github.com/Thornbots/sim/pull/216)).

- **Real-robot behavior, restart the stack:** launches ignore
  `ROS_LOCALHOST_ONLY`. With `remote_dds` on, setting it no longer keeps traffic on
  the robot; turn `remote_dds` off instead
  ([thornbots_pkg #137](https://github.com/Thornbots/thornbots_pkg/pull/137),
  [sim #205](https://github.com/Thornbots/sim/pull/205)).

- **Real-robot behavior, restart the stack:** localization keeps following when
  the robot is shoved hard. rf2o used to reject any scan match over 6 m/s and
  follow the wheels, which can't see a shove; it now keeps matches up to 12 m/s
  that pass every other check. In sim, `jerk_with_motion` passed 30 of 30 runs
  instead of 25, with little margin on the largest shoves. To undo it, set
  `max_good_speed: 0` in `sentry_localization`'s `rf2o.yaml`. Not yet run on a
  robot: needs the [SHOVE-match check](docs/ROBOT_TESTS.md#parked-localization)
  ([rf2o #39](https://github.com/Thornbots/rf2o_laser_odometry/pull/39),
  [localization #78](https://github.com/Thornbots/sentry_localization/pull/78)).

- **Real-robot behavior, restart the stack:** when the MCB reboots, rf2o no
  longer takes `/odom` restarting at zero as motion, which could move its position
  by metres. Restarts after less than 0.5 s of silence can still be missed. Not yet
  run on a robot ([Odometry restarts](rf2o_laser_odometry/README.md#odometry-restarts),
  [rf2o #38](https://github.com/Thornbots/rf2o_laser_odometry/pull/38)).

- **Real-robot behavior (hero and standard), reflash the MCB:** the yaw zero
  survives a remote or yaw motor dropout, so stick directions and peek headings
  no longer reset to wherever the head points. Tell drivers: turning the remote
  off and on no longer resets forward. To do that, restart the MCB with the head
  straight. Not yet run on a robot: needs the
  [YAW-zero check](docs/ROBOT_TESTS.md)
  ([Yaw zero](firmware/MCBV3/README.md#yaw-zero-on-hero-and-standard),
  [MCBV3 #192](https://github.com/Thornbots/MCBV3/pull/192)).

- **Real-robot behavior, reflash the MCB:** firmware `nightly` now contains
  `main`'s odometry and referee rework. The sentry's flywheel stop buttons are
  locked during any refereed game, not only 3v3. Hero and standard keep their
  rule. Standard also computes a drivetrain odometry that nothing uses
  ([experimental](firmware/MCBV3/README.md#infantry-drivetrain-odometry-experimental)).
  Sentry odometry still comes from the pods. Not yet run on a robot: needs the
  [robot tests in MCBV3 #183](https://github.com/Thornbots/MCBV3/pull/183).

- **Real-robot behavior, reflash the MCB:** hero and standard keep controller
  drive after an IMU recalibration instead of ending up in keyboard drive, and
  leaving offset look cancels an unfinished recalibration or mapping hold
  ([MCBV3 #185](https://github.com/Thornbots/MCBV3/pull/185)). The driver's hit
  ring shows the side that was hit
  ([MCBV3 #186](https://github.com/Thornbots/MCBV3/pull/186)). Not yet run on a
  robot: needs the [IMU-recal and HIT-ring checks](docs/ROBOT_TESTS.md).

- **Real-robot behavior, re-run `install.sh` and restart the stack:** with
  remote DDS off (the default), the YOLO launch, video republisher, bag
  recorder and Foxglove use the same loopback Fast DDS profile as
  `auto.launch.py`, so processes past participant id 31 can find each other.
  Not yet run on a robot: needs the
  [DDS-startup check](docs/ROBOT_TESTS.md#robot-acceptance)
  ([startup #47](https://github.com/Thornbots/isaac-ros-startup/pull/47)).

- The robot and `ros-ci` images ship Fast DDS 2.14.8 instead of 2.14.7, which
  fixes crashes and resource exhaustion from malformed network packets. Builds
  fail below 2.14.8. Robots need a new image and a stack restart; the Isaac ROS
  nodes have not run on it yet
  ([isaac_ros_common #41](https://github.com/Thornbots/isaac_ros_common/pull/41),
  [#339](https://github.com/Thornbots/thornbots_workspace/pull/339)).

- **Real-robot behavior (sentry), reflash the MCB:** the chassis is capped at
  80 W during 3v3 initialization and countdown (was 100 W), and at 80 W when the
  referee's limit is missing, zero or over 1 s old. The Sentry Tournament follows
  the referee's live limit. Not yet run on a robot
  ([Chassis power limit](firmware/MCBV3/README.md#chassis-power-limit),
  [MCBV3 #182](https://github.com/Thornbots/MCBV3/pull/182)).

- **Robot setup:** `isaac-ros activate` on a robot no longer mounts `~/.ssh`,
  `~/.aws`, `~/.cache`, `~/.config`, `~/.gitconfig` or `~/.bash_history`, so run
  Git on the host. The boot service never mounted them. Existing robots need the
  [README commands](isaac_ros_common/docker/README.md#host-mounts-on-a-robot) or
  a setup re-run ([common #35](https://github.com/Thornbots/isaac_ros_common/pull/35)).

- **Real-robot behavior (sentry), reflash and power-cycle the MCB:** odometry pod
  reads get 400 ms to finish before `I2C2` is reset, instead of 10 ms. Healthy
  sentry reads take about 260 ms, so the old limit likely aborted every one and
  left `odom_status` at 2 after boot. Infantry and hero keep 10 ms. Not yet run
  on a robot: needs the [MCB-I2C check](docs/ROBOT_TESTS.md#robot-acceptance)
  ([Odometry](firmware/MCBV3/README.md#aim-and-navigation-odometry), [MCBV3 #181](https://github.com/Thornbots/MCBV3/pull/181)).

- **Real-robot behavior (sentry), check the tilt axes before you reflash the
  MCB:** chicken mode is on. The barrel holds its world pitch while the chassis
  tilts, by up to 5°, and sits about 1° higher for the same command, so re-check
  aim. Not yet run on a robot: do the
  [base tilt checks](docs/ROBOT_TESTS.md#consolidated-hardware-checks) first. To
  turn it off, set `PITCH_HOLDS_WORLD` to `false` and reflash
  ([Base tilt](firmware/MCBV3/README.md#base-tilt), [MCBV3 #179](https://github.com/Thornbots/MCBV3/pull/179)).

- **Real-robot behavior (sentry), reflash the MCB:** new yaw gains and motor-side
  damping should stop the 7–11 Hz head shake. In the control sim the worst shake
  drops from 1.11° to 0.19°, and a sawtooth spin reset moves yaw about 1° more.
  Not yet run on a robot: needs the [YAW-shake check](docs/ROBOT_TESTS.md#robot-acceptance)
  ([Control sim](firmware/MCBV3/README.md#control-sim), [MCBV3 #178](https://github.com/Thornbots/MCBV3/pull/178)).

- **Real-robot behavior:** a crashed `waypoint_nav` restarts after 2 s on the
  `pipes` route and rejoins it. The `square` route still stays dead
  ([Node failures](thornbots_pkg/README.md#node-failures), [thornbots_pkg #123](https://github.com/Thornbots/thornbots_pkg/pull/123)).

- **Real-robot behavior:** a crashed EKF, AMCL or odometry node restarts in
  place and continues from the current position, or navigation is reported
  unavailable. An EKF exit no longer ends the launch, and a late POSE or `/odom`
  delays navigation instead of stopping the stack. At every start, scan position
  now continues from the running navigation pose instead of the team start. Needs
  the [restart checks](docs/ROBOT_TESTS.md#parked-localization)
  ([Node failures](sentry_localization/README.md#node-failures),
  [localization #69](https://github.com/Thornbots/sentry_localization/pull/69), [localization #70](https://github.com/Thornbots/sentry_localization/pull/70),
  [localization #71](https://github.com/Thornbots/sentry_localization/pull/71)).

- **Rebuild robot USB sticks and check robot passwords:** a stick built with
  macOS's system `openssl` created a sudo user with an empty password. On each
  robot, `sudo passwd -S "$USER"` must show `P`, not `NP`. The builder and the
  installer now stop without a SHA-512 password hash and an SSH key
  ([common #29](https://github.com/Thornbots/isaac_ros_common/pull/29)).

- **USB installs:** first boot pulls the robot image and builds the overlay,
  and restarts an interrupted workspace clone. Until the detection model is
  copied in, `robot-firstboot` fails and says what is missing
  ([First boot](isaac_ros_common/scripts/usb_installer/README.md#first-boot),
  [common #30](https://github.com/Thornbots/isaac_ros_common/pull/30), [common #31](https://github.com/Thornbots/isaac_ros_common/pull/31)).

- **Real-robot behavior:** a crashed serial bridge, relay, targeting or TF
  node restarts by itself after 2 s, at most 100 times, while the rest keeps
  running. `mmm` stays dead on purpose
  ([Node failures](thornbots_pkg/README.md#node-failures),
  [thornbots_pkg #119](https://github.com/Thornbots/thornbots_pkg/pull/119)).

- **Real-robot behavior:** in mapping and odometry-only modes the MCB gets its
  field start with rf2o enabled. AMCL mode is unchanged ([thornbots_pkg #121](https://github.com/Thornbots/thornbots_pkg/pull/121)).

- **Real-robot behavior (sentry):** the route restarts from home for each new
  game instead of driving straight from home to the last waypoint
  ([nav_pkg #13](https://github.com/Thornbots/nav_pkg/pull/13)).

- **Real-robot behavior:** restarting the Jetson stack more than 0.3 m from
  where the MCB booted no longer shuts everything down in a loop. CV and aiming
  stay up, navigation stays off and `NAVIGATION UNAVAILABLE` is logged. Return
  the robot to that spot, or reboot the MCB at the team start
  ([localization #65](https://github.com/Thornbots/sentry_localization/pull/65)).

- **Real-robot behavior (sentry mapping):** an incomplete save taken from
  Ready no longer leaves drive disabled until an MCB restart; the Jetson sends
  [PING 4](ros2_dji_serial_bridge/UART_PROTOCOL.md#ping-id5--mcb-mapping-machine-and-link-check) once the
  save finishes ([thornbots_pkg #113](https://github.com/Thornbots/thornbots_pkg/pull/113),
  [bridge #61](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/61)).

- **Real-robot behavior:** at boot, or after a team change without muzzle TF,
  no idle `CV_TARGET` is sent until the muzzle pose is known. The head used to
  aim at the boot origin ([thornbots_pkg #108](https://github.com/Thornbots/thornbots_pkg/pull/108)).

- **Real-robot behavior:** `sllidar_node` exits after three failed reads in a
  row (about 6 s) and is restarted, so `/scan` returns after the lidar
  reconnects. Needs the [unplug check](docs/ROBOT_TESTS.md#lidar-and-camera)
  ([sllidar #22](https://github.com/Thornbots/sllidar_ros2/pull/22)).

- **Real-robot behavior:** the YOLO launch exits when its perception container
  dies, so systemd restarts the stack instead of leaving the robot without
  vision ([YOLO bridge #28](https://github.com/Thornbots/realsense-yolov8-nitros-bridge/pull/28)).

- **Re-run `install.sh` on each robot:** a power cut while the TensorRT engine
  is being saved no longer disables detection on later boots. A new engine is
  used only once it has loaded and its size matches; an empty, changed or
  unloadable one is rebuilt from the ONNX. A TensorRT load failure now restarts
  the whole stack, navigation included. After copying in an engine by hand,
  delete its `.sha256`
  ([Engine plan](isaac-ros-startup/README.md#design-notes),
  [startup #43](https://github.com/Thornbots/isaac-ros-startup/pull/43)).

- **Real-robot behavior:** `real_hardware` means the same thing everywhere in
  `auto.launch.py` for `true`/`false`/`1`/`0` in any case. `1` used to start the
  drivers but not `waypoint_nav`. Other values stop the launch
  ([thornbots_pkg #103](https://github.com/Thornbots/thornbots_pkg/pull/103)).

- **Real-robot behavior:** an empty first lidar sweep no longer makes rf2o
  reject every later scan ([sllidar #18](https://github.com/Thornbots/sllidar_ros2/pull/18),
  [rf2o #36](https://github.com/Thornbots/rf2o_laser_odometry/pull/36)).

- **Real-robot behavior:** `sllidar_node` tries a failed scan start three
  times, then exits instead of running without scans; `auto.launch.py` restarts
  it every 2 s. Needs the [unplugged-start check](docs/ROBOT_TESTS.md#lidar-and-camera)
  ([sllidar #19](https://github.com/Thornbots/sllidar_ros2/pull/19), [thornbots_pkg #106](https://github.com/Thornbots/thornbots_pkg/pull/106)).

- **Real-robot behavior (sentry):** `waypoint_nav` ignores referee packets
  with robot ID 0 and holds the first assigned team for the run. Without a
  referee, `pipes` publishes no goals; `square` is unchanged
  ([nav_pkg #12](https://github.com/Thornbots/nav_pkg/pull/12)).

- **Real-robot behavior:** malformed YOLO26 boxes and classes are dropped
  before the detection cap, so they can't displace real plates. A model with
  more than 8 classes must set `num_classes`
  ([YOLO bridge #26](https://github.com/Thornbots/realsense-yolov8-nitros-bridge/pull/26)).

- **Real-robot behavior:** panel depth no longer picks up the wall behind a
  small or distant plate. Depth pixels are matched to the colour box at their
  own range instead of an assumed 1 m, and the camera transform is read in the
  right order. A rendered plate at 5 m with a wall at 6.5 m read 5.73 m on the
  keypoint path and now reads 5 m. Orin cost is
  [unmeasured](docs/ROBOT_TESTS.md#lidar-and-camera)
  ([ROI depth #30](https://github.com/Thornbots/Realsense_ROI_Depth_Rectifier/pull/30)).

- **Real-robot behavior:** a slow boot no longer leaves the run without panel
  detections. The extrinsics relay retries until the ROI node accepts the
  calibration, and exits with an error after 300 s (`forward_timeout_s`)
  ([ROI depth #29](https://github.com/Thornbots/Realsense_ROI_Depth_Rectifier/pull/29)).

- **Check before deploying:** `USE_WS_OVERLAY` in `/etc/thornbots/launch.env`
  accepts only `true`/`false` (any case) or `1`/`0`; anything else stops the
  start. `True` and `1` used to run the baked image and now need a matching
  overlay. Startup also restarts for a clock step at any time in the run,
  recognises only real RealSense devices, warns when the snapshot directory is
  not writable, and skips dotfiles without `ISAAC_ROS_WS`
  ([startup #40](https://github.com/Thornbots/isaac-ros-startup/pull/40)).

- **Real-robot behavior:** the serial bridge reopens its port when transmit
  data stops draining for 1 s, instead of needing a `thornbots` restart after a
  cold boot. `/diagnostics` gains `tx_reopens` and `tx_short_writes`. The
  boot-time cause is unknown; needs the
  [cold-boot check](docs/ROBOT_TESTS.md#robot-acceptance)
  ([bridge #59](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/59)).

- **Real-robot behavior (sentry):** the flywheels run at 5100 RPM instead of
  6000, which measured about 26 m/s against the 25 m/s limit. The first shot
  should leave at about 22 m/s. On every robot, RPM now also follows the
  referee's measured shot speeds (down by up to 30%, up by at most 5%), and the
  aim planner uses the predicted muzzle speed. Not yet
  [chronographed](docs/ROBOT_TESTS.md#robot-acceptance)
  ([MCBV3 #173](https://github.com/Thornbots/MCBV3/pull/173)).

- **Real-robot behavior:** a NAV_GOAL or CV_TARGET can no longer erase an
  unread RELOCALIZE on the MCB, or the reverse. Each message type has its own
  [mailbox](ros2_dji_serial_bridge/UART_PROTOCOL.md#mcb-receive); an unread
  NAV_GOAL expires after 500 ms and a CV_TARGET after 200 ms
  ([MCBV3 #174](https://github.com/Thornbots/MCBV3/pull/174)).

- **Real-robot behavior (sentry):** lower yaw velocity gain to calm the
  turret shake ([MCBV3 #167](https://github.com/Thornbots/MCBV3/pull/167)).

- **Real-robot behavior (sentry):** the pitch head no longer shakes at about
  9 Hz when auto aim is on. Chicken mode is off on the sentry: its pitch loop
  holds the joint again, while POSE `head_pitch` (the camera TF) and the fire
  gate still include base tilt. MCBV3 #179 (above) has since turned chicken mode
  back on. With auto aim on and no target, the 5–15 Hz pitch shake fell from
  0.53° to 0.28° RMS and the 8 Hz peak went away.
  Infantry and hero kept chicken mode. The head is still a little shaky, at
  about 5 Hz ([MCBV3 #164](https://github.com/Thornbots/MCBV3/issues/164))
  ([MCBV3 #163](https://github.com/Thornbots/MCBV3/pull/163),
  [sim #139](https://github.com/Thornbots/sim/pull/139)).
- **Real-robot behavior (sentry):** aim no longer shakes when a tracked target
  briefly drops. Run 301 (2026-12-06) assigned and cleared the target 60 times
  in 50 s, and each clear pitched the head down to the 0.15 m idle height.
  `target_selector` now sends confidence 1.0 to the tracker (raw scores still
  gate `min_score`), the tracker keeps the decayed peak, `confidence_decay_tau_s`
  defaults to 0.60 s (clear about 550 ms after the last accepted capture), and
  the last-enemy idle look keeps the enemy's height. Needs
  [B-shaky-aim](docs/ROBOT_TESTS.md#moving-aim) on the robot
  ([thornbots_pkg #90](https://github.com/Thornbots/thornbots_pkg/pull/90),
  [sim #138](https://github.com/Thornbots/sim/pull/138)).

- **Real-robot behavior (sentry, infantry, hero):** `I2C2` bus faults and slow
  slave responses no longer starve `USART1`/`3`/`6` RX interrupts or permanently
  wedge odometry/encoder reads: `I2C2` IRQs now run at NVIC priority 14 (below
  UART 12 and CAN 9/12), blocking STOP/BUSY waits are removed from `atomic::Lock`
  and ISRs, task-context GPIO recovery presets open-drain `ODR` high and verifies
  both lines release across 9 clocks + STOP with a 20 ms retry gate, and
  `MT6701` transactions abort into deferred recovery after a 10 ms stall
  (400 ms on the sentry since MCBV3 #181). Still
  needs on-robot `MCB-I2C` hardware fault-injection acceptance
  ([MCBV3 #158](https://github.com/Thornbots/MCBV3/pull/158),
  [investigation](docs/investigations/mcb-i2c-irq-starvation-2026-12-06.html),
  [ROBOT_TESTS MCB-I2C](docs/ROBOT_TESTS.md#robot-acceptance)).

- **Real-robot behavior (sentry):** the stale-pod double beep is off by default,
  and sentry buzzer output (MMM Ready tone and hit tone) now sounds only while the remote controller is
  connected, silencing bench alarms when the controller is off; `OdomFault`
  latching and red LEDs stay active across disconnects
  ([MCBV3 README](firmware/MCBV3/README.md#mcb-mapping-machine-sentry),
  [ROBOT_TESTS MCB-I2C](docs/ROBOT_TESTS.md#robot-acceptance)).

- **Real-robot behavior:** chicken mode now runs on every gimbal path. All pitch
  setpoints and `getPrevTargetPitch()` are world pitch, so leaving the aim
  planner (manual autoaim, then the mouse) no longer jumps the head by the base
  tilt. Pitch feedback is the joint rate instead of rotor rate plus tilt rate,
  which changes hero's pitch loop (velocity integrator). The planner's rate
  feed-forward stops at a pitch limit. Infantry and hero POSE `head_pitch` now
  includes IMU roll, so their camera TF matches the aim. Sentry aim in sim is
  unchanged. Needs the [base tilt](docs/ROBOT_TESTS.md#consolidated-hardware-checks)
  robot checks ([MCBV3 #155](https://github.com/Thornbots/MCBV3/pull/155),
  [bridge #57](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/57)).
- **Real-robot behavior:** boot the 960 px v4 armor model with a 960×540,
  60 fps colour stream. Its synthetic gate recall is 0.909 (v3: 0.871),
  precision 0.976 (0.971), and class accuracy 0.800 (0.795). Copy the ONNX
  and update existing robot configuration before startup; engine build, 60 fps
  inference and detection quality still need [T45](docs/ROBOT_TESTS.md#lidar-and-camera).

- **Real-robot behavior:** `roi_depth_node` now publishes an empty
  `PanelDetectionArray` for every detection frame it cannot deproject (depth
  LUT not built yet or depth stale), so the tracker drops a target after its
  gap instead of holding the last panels, and it drops detections whose class
  label is not an integer 0-7 instead of reading them as class 0. Tracker tests
  cover empty frames and missing transforms
  ([roi #19](https://github.com/Thornbots/Realsense_ROI_Depth_Rectifier/pull/19),
  [roi #20](https://github.com/Thornbots/Realsense_ROI_Depth_Rectifier/pull/20),
  [thornbots_pkg #86](https://github.com/Thornbots/thornbots_pkg/pull/86)).
- **Real-robot behavior:** after a new TARGET_STATE moves a non-spinning aim point by
  more than 10 mm, sentry firmware sends no fire request for 60 ms. This is mostly just
  after acquisition while both robots drive. The sentry fires less often while
  moving, and more accurately. In 15 tuning and 15 held-out hosted `mcb_match`
  encounters, drive valid contacts rose from 64.1% / 62.0% to 88.7% / 90.8%, parked
  from 95.3% / 95.0% to 98.0% / 97.8% and spin from 89.8% / 84.4% to 96.0% / 88.7%.
  Drive hits/s fell 44% / 37% and time to defeat both opponents rose 8.8% / 2.6%.
  Infantry and hero are unchanged. The 60 ms window needs the robot's gimbal settling
  ([ROBOT_TESTS B-jump-hold](docs/ROBOT_TESTS.md#moving-aim),
  [investigation](docs/investigations/drive-hits-2026-12-03.html),
  [MCBV3 #153](https://github.com/Thornbots/MCBV3/pull/153)).

- **Real-robot behavior:** when a `target_manager` 5 Hz refresh tick falls
  at a tracker estimate's own stamp, it now forwards the previous model
  before the estimate is judged, whichever callback runs first. Before, the
  outcome followed callback order and changed same-seed TARGET_STATE bytes
  under CPU load. On the robot such coincidences are rare; refresh cadence
  is unchanged ([thornbots_pkg #88](https://github.com/Thornbots/thornbots_pkg/pull/88)).

- **Real-robot behavior:** `target_manager` resends TARGET_STATE when the
  MCB's held model drifts 20 mm, not 100 mm, so the Jetson now sends on most
  detector frames (~60 Hz, about half the UART link). At 100 mm the held model
  could sit off the plate, and the gimbal chased ~7 cm aim-point steps every
  ~50 ms while driving. In 15 paired hosted `mcb_match` encounters with
  detector noise, drive hits rose from 55.6% to 64.9% (3.66 → 4.49 hits/s,
  median miss 5.5 → 4.9 cm), parked from 92.7% to 93.5% and spin from 84.1% to
  89.0% (2.59 → 3.91 hits/s). Robot check: B-target-state-rate
  ([thornbots_pkg #88](https://github.com/Thornbots/thornbots_pkg/pull/88),
  [bridge #56](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/56),
  [investigation](docs/investigations/drive-gimbal-tracking-2026-11-28.html)).
- **Real-robot behavior:** `target_manager` decides its 5 ms confidence-decay
  ticks on a fixed clock grid, each at its grid time, and decides an estimate
  no earlier than its stamp. A late timer callback, or a clock trailing the
  tracker's, no longer changes whether or when it clears. On the robot a clear
  is stamped up to 5 ms earlier; nothing else changes. Sim holds lockstep on
  each tick and its MCB plugin waits 60 s, not 1.5 s, for a stuck peer, so
  same-seed hosted `mcb_match` runs give identical UART frames and shots at 5
  and at 2 CPUs. Before, pairs split in the drive leg
  ([thornbots_pkg #87](https://github.com/Thornbots/thornbots_pkg/pull/87),
  [sim #130](https://github.com/Thornbots/sim/pull/130)).
- **Real-robot behavior:** The sentry aims pitch against chassis tilt. Firmware
  propagates world up through the yaw-link gyro, high-passes it over 2 s and
  adds it to the aim pitch, the pitch controller and POSE `head_pitch`.
  Previously the encoder-only pitch left the camera TF off by the
  suspension's tilt (up to 4°), and the tracker read that as 1–3 m/s of target
  velocity. In 9 paired hosted `mcb_match` runs (one encounter: `amcl_seed`
  did not reach the stack until sim #131), drive valid contacts rose
  from 36.6% to 44.4%, parked stayed at 100% and spin went from 97.0% to 99.3%.
  The board IMU axes are unverified on the robot; run the
  [base tilt check](docs/ROBOT_TESTS.md#consolidated-hardware-checks) first
  ([investigation](docs/investigations/drive-tracker-2026-11-27.html),
  [MCBV3 #151](https://github.com/Thornbots/MCBV3/pull/151),
  [bridge #55](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/55)).
- **Real-robot behavior (sentry):** a stalled STM32 I2C bus recovery no longer leaves the Pico odometry read
  running forever at startup, and an active mapping (MMM) session latches into OdomFault and stops drive and saves
  whenever pod reads are stale
  ([MCBV3 #152](https://github.com/Thornbots/MCBV3/pull/152),
  [MCBV3 #116](https://github.com/Thornbots/MCBV3/pull/116); robot proof:
  [ROBOT_TESTS](docs/ROBOT_TESTS.md#robot-acceptance) MCB-I2C).
- **Real-robot behavior (opt-in):** with `CAMERA_POWER_HUBS` set in `launch.env`, startup power-cycles the camera's
  USB hub ports when no RealSense is enumerated, which recovered hero's D435i after boots where it never appeared.
  Off by default ([isaac-ros-startup #19](https://github.com/Thornbots/isaac-ros-startup/pull/19); robot proof:
  [ROBOT_TESTS](docs/ROBOT_TESTS.md#robot-acceptance) CAM-hub).

- **Real-robot behavior:** the service now forwards `YOLO_DECODER`, `NUM_KEYPOINTS` and
  `NETWORK_IMAGE_SIZE` into the container; before, launch.env values for the
  decoder were ignored. Robots keep their existing `/etc/thornbots/launch.env`
  until it is updated. The 832 px v3 model this change booted is superseded
  by v4 (above) ([isaac-ros-startup #31](https://github.com/Thornbots/isaac-ros-startup/pull/31),
  [trained-models #2](https://github.com/Thornbots/trained-models/pull/2),
  [model-training #5](https://github.com/Thornbots/model-training/pull/5),
  [T44](docs/ROBOT_TESTS.md#lidar-and-camera)).
- **Real-robot behavior:** switch the robot boot stack default from YOLO11s
  boxes to a sim-only `yolo26s-pose` corner-keypoint model (`decoder:=yolo26`,
  `num_keypoints:=4`; now v4, above); first boot without the `.plan` builds the
  TensorRT engine from the ONNX
  ([isaac-ros-startup #30](https://github.com/Thornbots/isaac-ros-startup/pull/30),
  [trained-models #1](https://github.com/Thornbots/trained-models/pull/1),
  [model-training #4](https://github.com/Thornbots/model-training/pull/4)).
- **Real-robot behavior:** Sharpen sentry auto-aim timing. Firmware adds
  TARGET_STATE's 7.7 ms airtime to the model's age and sends POSE yaw advanced
  over the IMU's 8 ms latency. The target tracker raises its spin-rate process
  noise from 5 to 10 rad/s^2 to follow spin-ups. Sim now launches sentry shots
  at the robot-fitted 0.042 rad pitch bias and keeps ghost hulls clear of their
  armor (E27 R42). In five hosted `mcb_match` runs per build, valid contacts per
  attempt rose from 54% to 69% while driving, 87% to 97% parked and 88% to 97%
  in the spin phase, with more hits per second in each phase
  ([investigation](docs/investigations/sentry-shot-accuracy-2026-11-26.html),
  [MCBV3 #150](https://github.com/Thornbots/MCBV3/pull/150),
  [sim #122](https://github.com/Thornbots/sim/pull/122),
  [thornbots_pkg #83](https://github.com/Thornbots/thornbots_pkg/pull/83),
  [bridge #52](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/52)).
- **Real-robot behavior:** lock RealSense colour exposure at 3 ms / gain 64
  so spinning armor stays sharp; values are untuned starting points
  ([bridge #14](https://github.com/Thornbots/realsense-yolov8-nitros-bridge/pull/14),
  [T42](docs/ROBOT_TESTS.md#lidar-and-camera)). Add the YOLO26 corner-keypoint
  pipeline: `decoder:=yolo26` publishes light-bar keypoints at any square
  network size (960 on robots), `roi_depth_node` solves plate pose and normal,
  and `target_tracker` uses the normal's yaw. The robot boot stack already
  passes `decoder:=yolo26`, which nightly's camera bridge ignored: it ran its
  YOLOv8 box decoder on the pose model's output, so robots on nightly had no
  usable detections until this lands; with it they aim from keypoint plate
  poses. The launch file's own default stays YOLO11 boxes.
  A lone panel's normal looser than the 0.3 rad facing prior (near head-on,
  where `roi_depth_node` reports up to pi) no longer replaces the facing
  update, so a still head-on plate keeps its yaw constraint. The estimation
  bench's emulated normals now use `roi_depth_node`'s pixel-noise model
  (`normal_keypoint_px_std`, replacing `normal_yaw_noise_rad`)
  ([thornbots_pkg #85](https://github.com/Thornbots/thornbots_pkg/pull/85),
  [sim #126](https://github.com/Thornbots/sim/pull/126)).
  Plate geometry is still the old small-armor placeholder until the new
  panels' CAD exists, so PnP range and normals are unvalidated on a robot
  ([messages #53](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/53),
  [roi #17](https://github.com/Thornbots/Realsense_ROI_Depth_Rectifier/pull/17),
  [thornbots_pkg #84](https://github.com/Thornbots/thornbots_pkg/pull/84),
  [sim #124](https://github.com/Thornbots/sim/pull/124),
  [model-training #1](https://github.com/Thornbots/model-training/pull/1),
  [T43](docs/ROBOT_TESTS.md#lidar-and-camera)).
- **Real-robot behavior:** cap sentry firmware at one launcher request per
  100 ms to match the robot's 10 Hz launcher. The sim referee enforces barrel
  heat and the CV aim bench scores against the sentry limits
  ([MCBV3 #149](https://github.com/Thornbots/MCBV3/pull/149),
  [sim #114](https://github.com/Thornbots/sim/pull/114)).
- Sentry auto-drive follows the next leg's centreline as it turns and keeps
  moving through small yaw corrections. The route follows the wider part of
  the Starting Zone doorway, and the chassis squares up after a spin before
  driving. This reduces stops during the sentry's transit
  ([MCBV3 #148](https://github.com/Thornbots/MCBV3/pull/148),
  [nav #9](https://github.com/Thornbots/nav_pkg/pull/9)).
- **Real-robot behavior:** Keep scan position corrections responsive when
  the wheel encoders read zero, so localization can follow a shove while
  parked ([localization #53](https://github.com/Thornbots/sentry_localization/pull/53)).

### Medium — opt-in features, operator tools and fixes that keep defaults

- Nav2 can plan the match route (`nav_planner:=nav2`, off by default). In sim it
  runs closer to the wall on blue than the fixed route, 3.7 cm at the closest. Not
  yet run on a robot ([Nav2 planner](nav_pkg/README.md#nav2-planner),
  [nav_pkg #17](https://github.com/Thornbots/nav_pkg/pull/17),
  [thornbots_pkg #128](https://github.com/Thornbots/thornbots_pkg/pull/128),
  [sim #196](https://github.com/Thornbots/sim/pull/196)).

- The lidar can track other robots (`enable_lidar_tracker`), and an idle head can
  look at them (`lidar_looks`). Both are off by default. In sim, looks found 40 of
  48 opponents that appeared around a parked robot, against 10 without. Keep them
  off until the [T23 check](docs/ROBOT_TESTS.md#lidar-and-camera)
  ([lidar_tracker](thornbots_pkg/README.md#lidar_tracker),
  [thornbots_pkg #134](https://github.com/Thornbots/thornbots_pkg/pull/134),
  [#135](https://github.com/Thornbots/thornbots_pkg/pull/135)).

- `auto.launch.py` takes `lidar_stamp_from_first_sample` (off by default) for the
  lidar timing check ([thornbots_pkg #138](https://github.com/Thornbots/thornbots_pkg/pull/138)).

- The EKF can use late rf2o positions at the time they were true
  (`scan_pose_time_offset_s`, off by default). `ros2 run sentry_localization
  scan_timing_test` measures the value on a robot; leave it off until then
  ([Scan timing test](sentry_localization/README.md#scan-timing-test),
  [localization #68](https://github.com/Thornbots/sentry_localization/pull/68),
  [#77](https://github.com/Thornbots/sentry_localization/pull/77)).

- `/scan`'s `time_increment` is negative by default, because the driver
  publishes rays in the reverse of the order it measured them. None of our nodes
  read the field; RViz can draw a moving scan slightly differently. Not yet run on
  a robot ([sllidar #25](https://github.com/Thornbots/sllidar_ros2/pull/25)).

- The sentry can hold position when navigation goals stop arriving
  (`NAV_GOAL_TIMEOUT_MS`, off by default). Not yet run on a robot: needs the
  [NAV-timeout check](docs/ROBOT_TESTS.md) before anyone turns it on
  ([NAV_GOAL timeout](firmware/MCBV3/README.md#nav_goal-timeout),
  [MCBV3 #191](https://github.com/Thornbots/MCBV3/pull/191)).

- `sysid=odo` builds the sentry's odometry measurement firmware again instead of
  normal firmware, and an unknown `sysid` mode stops the build
  ([MCBV3 #193](https://github.com/Thornbots/MCBV3/pull/193)).

- The MCB relay can resume position corrections after an MCB reboot
  (`recover_after_mcb_reboot`, off by default). Keep it off: a rebooted MCB also
  loses its heading, so the robot could drive the wrong way. `dead_odom_std`, also
  off, loosens `/odom` while the pods are dead, and `seed_explicit_team` now opens
  the relay's start gate for practice without a referee
  ([thornbots_pkg #130](https://github.com/Thornbots/thornbots_pkg/pull/130)).

- The operator preflight's rejected lidar scan stamp error now reports the
  scan's age and allowed range, step, stamp, clock and accepted count
  ([thornbots_pkg #129](https://github.com/Thornbots/thornbots_pkg/pull/129)).

- The serial bridge reopens its port after a read error or hangup, skips false
  frame heads that could block reception for about 20 s, and stamps each frame
  by its own last byte
  ([ros2_dji_serial_bridge #63](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/63)).

- Lockstep `mcb_*` stages run with either Gazebo lidar timing. With
  `gz-sensors-vendor` 0.0.8 they stalled at 0.408 s, which would have blocked
  nightly robot images once the Mac image was rebuilt
  ([scan schedule](sim/README.md#lidar-scan-schedule), [sim #190](https://github.com/Thornbots/sim/pull/190)).

- Sim: the referee sends the sentry an 80 W chassis power limit (ARCC Season 2
  3v3) instead of 240 W; `chassis_power_limit` sets 120 W for the Sentry
  Tournament ([sim #189](https://github.com/Thornbots/sim/pull/189)).

- A TensorRT load that hangs for 300 s restarts the stack, at most once per
  boot; a second hang leaves the rest running without detections. Engine builds
  have no limit unless configured. Robots need `install.sh` re-run
  ([Engine plan](isaac-ros-startup/README.md),
  [isaac-ros-startup #46](https://github.com/Thornbots/isaac-ros-startup/pull/46)).

- A first EKF or AMCL start that crashes before giving a position starts over,
  instead of waiting for a position that never existed. A robot moved before
  that first position is still placed at its team start
  ([restart behavior](sentry_localization/README.md),
  [sentry_localization #74](https://github.com/Thornbots/sentry_localization/pull/74)).

- `ros2 run thornbots_pkg chain_benchmark` replays a bag, or a synthetic stream,
  through the targeting nodes and prints callback times, latency, drops and CPU.
  A real-bag run on the Orin is still needed
  ([Chain benchmark](thornbots_pkg/README.md#chain-benchmark),
  [thornbots_pkg #124](https://github.com/Thornbots/thornbots_pkg/pull/124)).

- Container shells find every node of a running stack. Loopback discovery reaches
  128 participants, shells of another user skip shared memory, and the
  container's `ROS_DOMAIN_ID` is kept. Robots need a new image for plain
  `docker exec` shells; `dexec.sh` works on old ones
  ([Shell discovery](isaac_ros_common/docker/README.md#shell-discovery),
  [isaac_ros_common #38](https://github.com/Thornbots/isaac_ros_common/pull/38)).

- `build_robot_image.sh` stops the shipping registry it started, so the Mac's
  Colima VM can stop again after a ship. A registry that was already running
  stays up ([isaac_ros_common #36](https://github.com/Thornbots/isaac_ros_common/pull/36)).

- `agent_container.sh` runs Linux images that lack the robot entrypoint, such as
  the public amd64 `ros-ci` image, as root. The robot image still starts as
  `admin` ([isaac_ros_common #37](https://github.com/Thornbots/isaac_ros_common/pull/37)).

- `sllidar_node` can stamp scans with the SDK's estimate of when the sweep's
  first sample was measured (`stamp_from_first_sample`, default off, so robots
  are unchanged). Turning it on needs the
  [LIDAR-stamp check](docs/ROBOT_TESTS.md#lidar-and-camera)
  ([Scan stamp](sllidar_ros2/README.md#scan-stamp), [sllidar #24](https://github.com/Thornbots/sllidar_ros2/pull/24)).

- `waypoint_nav` started mid-game joins the route where the robot is, and sends
  no NAV_GOAL while it is off the route
  ([Restarting mid-game](nav_pkg/README.md#restarting-mid-game),
  [nav_pkg #15](https://github.com/Thornbots/nav_pkg/pull/15)).

- Whole-number `CENTER_WEIGHT` and `PRIORITY_CLASS_BONUS` no longer crash
  `target_selector` ([thornbots_pkg #118](https://github.com/Thornbots/thornbots_pkg/pull/118)).

- Saved-map SLAM and mapping send the MCB the robot's position instead of
  the lidar's ([localization #67](https://github.com/Thornbots/sentry_localization/pull/67)).

- A power cut during a map autosave no longer destroys the previous pose
  graph. `map.posegraph` and `map.data` are now links: copy the whole directory
  ([localization #66](https://github.com/Thornbots/sentry_localization/pull/66)).

- `ENABLE_BAG`, `ENABLE_VIDEO` and `ENABLE_SNAPSHOT` accept `true`/`false` in
  any case and `1`/`0`. `ENABLE_BAG=True` used to record nothing. A typo warns
  and keeps recording, with snapshots off; re-run `install.sh`
  ([startup #45](https://github.com/Thornbots/isaac-ros-startup/pull/45)).

- A rejected Ready save no longer invalidates or moves an earlier save
  directory ([thornbots_pkg #114](https://github.com/Thornbots/thornbots_pkg/pull/114)).

- `room_check` no longer counts manager refreshes and clears as tracker
  updates. Its latency now ends at the tracker output, so it can't be compared
  with older runs ([thornbots_pkg #116](https://github.com/Thornbots/thornbots_pkg/pull/116)).

- Room-mode `localize` seeds AMCL at the room boot pose and defaults to
  `idle_direction:=hold` ([thornbots_pkg #117](https://github.com/Thornbots/thornbots_pkg/pull/117)).

- `decoder:=yolov8` is refused at network sizes other than 640×640, where it
  published false detections. The default YOLO26 decoder is unaffected
  ([YOLO bridge #29](https://github.com/Thornbots/realsense-yolov8-nitros-bridge/pull/29),
  [startup #44](https://github.com/Thornbots/isaac-ros-startup/pull/44)).

- `target_selector` counts its switch delay per challenger, so alternating
  challengers can't add up to a switch. Detection dropouts can delay a switch
  ([thornbots_pkg #104](https://github.com/Thornbots/thornbots_pkg/pull/104)).

- `room_check` reads YOLO26 keypoint frames as well as YOLOv8 boxes
  ([thornbots_pkg #102](https://github.com/Thornbots/thornbots_pkg/pull/102)).

- rf2o stamps the grade of a skipped scan with that scan's time
  ([rf2o #34](https://github.com/Thornbots/rf2o_laser_odometry/pull/34)).

- Lidar `scan_time` and `time_increment` come from the sample count, not
  the time spent waiting for the read. The header stamp is unchanged
  ([sllidar #20](https://github.com/Thornbots/sllidar_ros2/pull/20)).

- `map_pose_publisher` ignores nonfinite backend poses, keeps a backend pose
  that arrives before the first odometry tick, and rotates the whole pose
  covariance into `map`. In lockstep sim it also holds ticks until the backend's
  first answer ([localization #64](https://github.com/Thornbots/sentry_localization/pull/64)).

- All camera launch flags accept `true`/`false`/`1`/`0` in any case; any
  other value stops the launch and names the argument ([YOLO bridge #24](https://github.com/Thornbots/realsense-yolov8-nitros-bridge/pull/24)).

- Snapshot encode, write and disk-check errors stay inside the snapshot node
  instead of stopping the camera and detector
  ([YOLO bridge #27](https://github.com/Thornbots/realsense-yolov8-nitros-bridge/pull/27)).

- `roi_depth_node` never pairs a depth frame with a mismatched
  `camera_info`, rejects malformed extrinsics and noise settings, and waits for
  both extrinsics parameters ([ROI depth #32](https://github.com/Thornbots/Realsense_ROI_Depth_Rectifier/pull/32)).

- Robot bags record `/cv/armor_keypoints`, the default YOLO26 detector's
  output ([startup #39](https://github.com/Thornbots/isaac-ros-startup/pull/39)).

- Add opt-in sawtooth chassis spin for the sentry. Configure the cycle time
  and minimum and maximum angular speeds for manual, countdown and
  waypoint spin ([firmware settings](firmware/MCBV3/README.md#sentry-sawtooth-spin),
  [MCBV3 #156](https://github.com/Thornbots/MCBV3/pull/156)).

### Low — internal: sim harness, CI, tests, docs, tooling

- Fix two startup stalls in lockstep sim runs. The world stays at time
  zero until the lidar's first scan has arrived and DDS discovery has gone 4.5 s
  without dropping a packet, so a start takes about 3 s longer. The first stall
  failed a release check; the second hit about 1 start in 100
  ([sim #219](https://github.com/Thornbots/sim/pull/219),
  [sim #221](https://github.com/Thornbots/sim/pull/221)).

- The simulated lidar sees other robots, so earlier localization results for
  `mcb_parked`, `mcb_drive` and `mcb_match` aren't comparable. `e2e.launch.py` takes
  the lidar tracker and looks flags ([sim #197](https://github.com/Thornbots/sim/pull/197)).

- `shot_hit_suite` uses one scorer for the whole run and waits for it, so a slow
  machine no longer loses samples. Shots no longer launch along an aim up to 25 ms old
  ([sim #203](https://github.com/Thornbots/sim/pull/203)).

- The tracking bench starts the staggered target where it should, which fixes the
  moving-shooter and spinning-chassis cells. `normal_model:=none|analytic|node`
  replaces `emit_normal` ([sim #207](https://github.com/Thornbots/sim/pull/207)).

- Lockstep `mcb_*` stages run 14-16% faster
  ([sim #198](https://github.com/Thornbots/sim/pull/198)).

- The drift suite caps the sim at 2x real time (`real_time_factor:=0` removes it),
  so results depend less on the machine ([sim #213](https://github.com/Thornbots/sim/pull/213)). An opt-in
  `scenario:=reboot_while_driving` tests an MCB reboot at 2 m/s
  ([sim #206](https://github.com/Thornbots/sim/pull/206)).

- `shot_hit_suite` adds moving-shooter cells (strafe at 0.5, 1, and 2 m/s, moving
  target while strafing, radial at 1 m/s, spinning chassis at 1.5 Hz, and
  `shooter_vel_lead` on vs off), and `point_shooter` rotates its `RobotPose`
  velocity from `root` to `odom`
  ([sim #209](https://github.com/Thornbots/sim/pull/209)).
- Sim stage `mcb_route` drives the current field route over two games and fails
  within 10 mm of the field, or on a skipped waypoint
  ([sim #193](https://github.com/Thornbots/sim/pull/193)). The estimation bench
  works at real time and stops cleanly when interrupted at start
  ([sim #202](https://github.com/Thornbots/sim/pull/202)). The EKF timestamp test
  waits for its connections, so it no longer fails on a busy machine
  ([robot_localization #4](https://github.com/Thornbots/robot_localization/pull/4)).

- `operator_workflow --sim-time` receives over UDP, so a stalled `/clock` no
  longer rejects a good scan when saving a map. Saves can still fail on a busy
  machine, where the sim's clock runs late
  ([thornbots_pkg #136](https://github.com/Thornbots/thornbots_pkg/pull/136),
  [investigation](docs/investigations/mapping-diagnostics-2026-12-27.html)).

- Per-team planning maps built from the sim's collision mesh, for the coming
  opt-in Nav2 route planner; nothing loads them yet
  ([localization #75](https://github.com/Thornbots/sentry_localization/pull/75)).
  The native Mac environment includes the Nav2 planner
  ([common #40](https://github.com/Thornbots/isaac_ros_common/pull/40)).

- Sim tests check that tracking-bench filters only select cells and don't change
  how a cell runs ([sim #194](https://github.com/Thornbots/sim/pull/194)).

- MCBV3's dev container gets a host udev rule so its non-root user can open the
  CMSIS-DAP probe for flashing ([MCBV3 #126](https://github.com/Thornbots/MCBV3/pull/126)).

- The hosted firmware build checks for `jinja2` before it starts and names the
  package to install ([sim #192](https://github.com/Thornbots/sim/pull/192)).

- Live dated investigations are now HTML pages with a shared stylesheet, cut
  to claims linked to their evidence. The 21 historical or superseded
  investigations and audits are deleted, with every pointer removed ([sim #105](https://github.com/Thornbots/sim/pull/105),
  [thornbots_pkg #77](https://github.com/Thornbots/thornbots_pkg/pull/77),
  [sentry_localization #50](https://github.com/Thornbots/sentry_localization/pull/50),
  [serial bridge #47](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/47)). Charts
  and diagrams use yellow and green series colors; red and blue are reserved
  for the ARCC red/blue teams ([AGENTS](AGENTS.md#documentation)).

- `mcb.launch.py` passes its camera latency to the tracker as well as the
  simulated detector ([sim #191](https://github.com/Thornbots/sim/pull/191)).

- Remote DDS over Tailscale has a documented limit of 8,000 bytes per message,
  with the cause of late large messages
  ([payload limit](isaac_ros_common/docker/README.md#remote-dds-payload-limit),
  [isaac_ros_common #39](https://github.com/Thornbots/isaac_ros_common/pull/39)).

- Add offline travel checks for the engineer arm's three bounded CAD joints
  and document the proposed ROS 2 IK / MCB joint-control split
  ([MCBV3 #184](https://github.com/Thornbots/MCBV3/pull/184),
  [investigation](docs/investigations/engineer-arm-ik-2026-12-05.md)).

- New T3 Code threads default to isolated worktrees with the workspace's
  pinned packages. Nested firmware dependencies are deferred; the MCB firmware
  action initializes its build tools on demand.

- **Nightly tests:** `summary.txt` no longer records the previous day's CI run
  URL when GitHub is slow to list a newly dispatched run; it says `dispatched`
  if the run never appears.

- Target status messages now carry the latency-corrected capture time on empty and
  expired frames, and tests check the capture stamp from the selector to the UART.
  No change at the default `camera_latency_s` of 0
  ([thornbots_pkg #126](https://github.com/Thornbots/thornbots_pkg/pull/126)).

- `auto.launch.py` takes `camera_latency_s`, to compensate a measured camera stamp
  delay without editing code. The default stays 0
  ([target_tracker](thornbots_pkg/README.md#target_tracker),
  [thornbots_pkg #127](https://github.com/Thornbots/thornbots_pkg/pull/127)).

- `auto.launch.py` takes `detection_producer:=external|camera`; `camera` also
  starts the RealSense/YOLO pipeline for hand-run hardware launches. The default
  is unchanged ([thornbots_pkg #125](https://github.com/Thornbots/thornbots_pkg/pull/125)).

- The workspace [AGENTS](AGENTS.md#isaac_ros-dev-workspace) opens by saying what the
  project is and what its aiming and firing terms mean.

- Remote DDS is verified between two real machines over Tailscale for messages up
  to 8 kB. Reliable messages of 60 kB and more can flood the link.
  `scripts/dds_link_probe.py` repeats the check
  ([Cross-machine ROS 2](.claude/skills/isaac-ros-docker/reference.md#cross-machine-ros-2-over-tailscale)).
- MCBV3 aim planner tests check the size of the moving-shooter lead against an
  independent projectile model ([MCBV3 #180](https://github.com/Thornbots/MCBV3/pull/180)).

- `mcb_chicken_suite` requires chicken mode to hold the barrel within 1.2° on a
  ±4° chassis tilt ([sim #188](https://github.com/Thornbots/sim/pull/188)).

- MCBV3 CI checks sentry gimbal stability and tracking in a control sim that
  runs the real controllers ([MCBV3 #177](https://github.com/Thornbots/MCBV3/pull/177)).

- Sim suites score the firmware you ask for, and refuse arguments they cannot
  honour, such as `target_speed` ([sim #175](https://github.com/Thornbots/sim/pull/175), [sim #176](https://github.com/Thornbots/sim/pull/176)).

- The drift suites score map pose against ground truth and fail when AMCL
  stalls. `jerk_with_motion` used to pass any correction of at most 0.4 m and now
  fails in most AMCL runs. `backend:=none` compares poses in one frame
  ([sim #177](https://github.com/Thornbots/sim/pull/177), [sim #178](https://github.com/Thornbots/sim/pull/178)).

- `mcb_parked` fails when the robot keeps firing after its target disappears,
  and low-hit reports name a cause from measured fields ([sim #180](https://github.com/Thornbots/sim/pull/180), [sim #181](https://github.com/Thornbots/sim/pull/181)).

- Drift runs with `restart_sim:=true` keep every stack's log, so an unclean
  shutdown in an early scenario fails the run ([sim #182](https://github.com/Thornbots/sim/pull/182)).

- Fix target spin with a partial `speeds:=`, the Spooky Scrim spawn, a Gazebo
  shutdown crash and five README errors ([sim #179](https://github.com/Thornbots/sim/pull/179), [sim #183](https://github.com/Thornbots/sim/pull/183), [sim #185](https://github.com/Thornbots/sim/pull/185),
  [sim #184](https://github.com/Thornbots/sim/pull/184)).

- `test_cv_target_emulator` no longer fails at random, which could block the
  nightly image. The simulated camera placed its first target sample with a
  chassis pose from a later moment ([sim #186](https://github.com/Thornbots/sim/pull/186)).

- The simulation clock starts only once the EKF's tick timer exists, which
  fixes a rarer `lockstep timeout: ekf at 0.035 s` startup stall
  ([sim #174](https://github.com/Thornbots/sim/pull/174)).

- Hosted `mcb_drive` no longer stalls at startup on a loaded host when AMCL
  answers the first scan before its reader has connected, which could block the
  nightly robot image. Simulation only ([sentry_localization #73](https://github.com/Thornbots/sentry_localization/pull/73)).

- The `map_pose_publisher` test no longer fails at random when ROS discovery is
  slow, which could block the nightly image
  ([sentry_localization #72](https://github.com/Thornbots/sentry_localization/pull/72)).

- The Starting Zone doorway is documented as 0.915 m, not 0.745 m; the route
  is unchanged ([nav_pkg #16](https://github.com/Thornbots/nav_pkg/pull/16),
  [MCBV3 #176](https://github.com/Thornbots/MCBV3/pull/176)).

- The Mac container's build command includes everything the sim launches need
  ([common #34](https://github.com/Thornbots/isaac_ros_common/pull/34)).

- The `room_check` test no longer fails when another package's test publishes
  detector frames at the same time, which failed several CI runs
  ([thornbots_pkg #122](https://github.com/Thornbots/thornbots_pkg/pull/122)).

- The image estimation bench works again. It stopped at its first frame after
  `roi_depth_node` began requiring both extrinsics ([sim #164](https://github.com/Thornbots/sim/pull/164)).

- Lockstep runs whose path, truth or odometry never arrives fail after 60 s
  instead of scoring substitute data ([sim #170](https://github.com/Thornbots/sim/pull/170)).

- Gazebo keeps running when the UART bridge stops reading or a referee
  parameter is out of range, and reports a firmware exit instead of dying
  silently ([sim #166](https://github.com/Thornbots/sim/pull/166), [sim #167](https://github.com/Thornbots/sim/pull/167), [sim #168](https://github.com/Thornbots/sim/pull/168)).

- The no-MCB aim bench uses the sentry's 10 mm / 60 ms chase jump hold
  ([sim #173](https://github.com/Thornbots/sim/pull/173)).

- `estimation_limits --keep` keeps every existing cell, and fails if it finds
  none ([sim #165](https://github.com/Thornbots/sim/pull/165)).

- Fix `trigger_jerk` odometry after a failed teleport, `cv_target_emulator`
  heading while spinning, and an `OpponentMover` teardown crash ([sim #171](https://github.com/Thornbots/sim/pull/171),
  [sim #172](https://github.com/Thornbots/sim/pull/172), [sim #169](https://github.com/Thornbots/sim/pull/169)).

- The agent container lock is a kernel lock, so two tasks can't both hold it and
  a killed owner can't block others. Checkouts with the old script don't share
  it. `agent_container.sh clean` also removes stopped agent containers and their
  volumes ([#291](https://github.com/Thornbots/thornbots_workspace/issues/291),
  [#292](https://github.com/Thornbots/thornbots_workspace/issues/292),
  [common #33](https://github.com/Thornbots/isaac_ros_common/pull/33)).

- The lint gate fails when cpplint crashes, is missing or prints anything that
  is not a diagnostic, and lints suffixless Python and shell scripts by their
  shebang ([#295](https://github.com/Thornbots/thornbots_workspace/issues/295),
  [#296](https://github.com/Thornbots/thornbots_workspace/issues/296)).

- CI no longer cancels push or dispatch runs, so a quick second push can't
  leave the first push's gitlink moves unchecked
  ([#289](https://github.com/Thornbots/thornbots_workspace/issues/289)).

- The manual GPU package build starts from an empty workspace instead of
  reusing its runner's earlier build, install and test results
  ([#294](https://github.com/Thornbots/thornbots_workspace/issues/294)).

- `agent_job.sh wait -m` no longer reports failure when the job prints the match
  just before it exits
  ([#298](https://github.com/Thornbots/thornbots_workspace/issues/298)).

- The policy hook installer uses the main worktree's `.githooks`, so removing
  a linked worktree no longer disables hooks, and repairs a path left in one
  ([#290](https://github.com/Thornbots/thornbots_workspace/issues/290)).

- The opt-in branch-protection policy requires the workspace ROS build on
  `nightly` and covers `nav_pkg`; nothing was applied to GitHub
  ([#297](https://github.com/Thornbots/thornbots_workspace/issues/297)).

- `smoke.sh --sim` exits 1, showing the launch log, when the sim never
  publishes `/clock` or its launch exits
  ([#293](https://github.com/Thornbots/thornbots_workspace/issues/293)).

- `install-sim.sh` no longer installs stock librealsense2 on the Isaac ROS
  image; the baked copy needs a new image ([common #32](https://github.com/Thornbots/isaac_ros_common/pull/32)).

- The `publish robot image` workflow no longer overwrites a shared base layer
  when a pull fails: like the nightly publisher, it
  [pushes a base only when the registry reports it absent](docs/CI.md#robot-registry)
  ([#303](https://github.com/Thornbots/thornbots_workspace/issues/303)).

- Practice with `seed_explicit_team:=blue` and no referee aims the idle look
  at red's start ([thornbots_pkg #120](https://github.com/Thornbots/thornbots_pkg/pull/120)).

- A target estimate stamped exactly at the manager's clock no longer clears
  the target ([thornbots_pkg #107](https://github.com/Thornbots/thornbots_pkg/pull/107)).

- Overriding `target_state_topic` or `aim_frame` reaches every node that uses
  it ([thornbots_pkg #115](https://github.com/Thornbots/thornbots_pkg/pull/115)).

- `exact_stamp_sync` recovers after a missing depth frame or late
  calibration ([ROI depth #35](https://github.com/Thornbots/Realsense_ROI_Depth_Rectifier/pull/35)).

- Sentry firmware low-passes the base tilt that chicken mode holds against ([MCBV3 #175](https://github.com/Thornbots/MCBV3/pull/175)).

- `mcb_drive` retries shots it cannot score yet and fails if scored shots
  do not equal launcher exits ([sim #159](https://github.com/Thornbots/sim/pull/159)).

- rf2o refuses scan grids that are not centred on zero
  ([rf2o #35](https://github.com/Thornbots/rf2o_laser_odometry/pull/35)).

- The headless A2M8 launcher passes `scan_mode` to the driver
  ([sllidar #21](https://github.com/Thornbots/sllidar_ros2/pull/21)).

- The launch warns that the bench overlay has no input with
  `decoder:=yolo26` ([YOLO bridge #25](https://github.com/Thornbots/realsense-yolov8-nitros-bridge/pull/25)).

- The detection overlay never picks an invalid label, and uses
  `is_blue_fallback` while the referee has assigned no team
  ([ROI depth #33](https://github.com/Thornbots/Realsense_ROI_Depth_Rectifier/pull/33)).

- The [nightly tests](docs/CI.md#nightly-tests) no longer fail at checkout when
  a submodule's old default branch is deleted. MCBV3's `newMain` removal had
  blocked every run since 2026-12-17.
- `agent_container.sh` leaves Colima running when `docker ps` fails, instead of
  reading the error as "no containers" and stopping other agents' work
  ([isaac_ros_common #28](https://github.com/Thornbots/isaac_ros_common/pull/28)).
- The `sim` unit suite takes about 77 s instead of 116 s. `ros2 run` behind an
  `env` prefix now stops on SIGINT instead of waiting out a 15 s timeout, and
  two tests wait less before they start measuring
  ([sim #161](https://github.com/Thornbots/sim/pull/161)).
- `nightly_tests.sh install` keeps a non-default `NIGHTLY_URL` in the
  [LaunchAgent](docs/CI.md#nightly-tests) and refuses one with embedded
  credentials ([#275](https://github.com/Thornbots/thornbots_workspace/issues/275)).

- Two [nightly runs](docs/CI.md#nightly-tests) can no longer both take the lock
  and clean the same checkout; the kernel releases it when its owner exits
  ([#274](https://github.com/Thornbots/thornbots_workspace/issues/274)).

- The Mac mini's [nightly publisher](docs/CI.md#robot-registry) pushes a shared
  base tag only when ghcr reports it unknown. A timeout or registry error used
  to count as absence and could overwrite the tag
  ([#276](https://github.com/Thornbots/thornbots_workspace/issues/276)).

- Keep the firmware launcher and replace T3 maintenance shortcuts with one
  [video action](sim/README.md#record-a-suite-video) per sim suite. Each uses
  a disposable container and saves its take under `~/Movies/Thornbots`.

- Add `LoopTimingTest` to `firmware/MCBV3` hosted C++ regression tests so CI
  verifies every 1 kHz `SentryControl` cycle completes in under 1 ms (`1000 us`
  thread CPU time) under active auto-drive, auto-aim/fire, serial polling, and
  10-motor CAN feedback ([MCBV3 #157](https://github.com/Thornbots/MCBV3/pull/157)).

- Run the image estimation bench at the robot’s 960×540 colour resolution
  using the deployed 960 px v4 armor model; derive letterboxing from the selected
  ONNX input and synchronize same-seed runs under load
  ([thornbots_pkg #89](https://github.com/Thornbots/thornbots_pkg/pull/89),
  [sim #133](https://github.com/Thornbots/sim/pull/133)).

- Add `mcb_chicken_suite`, a colcon gtest that pitches the hosted-firmware
  sentry's chassis ±4° in gz while it aims through CV_TARGET and TARGET_STATE.
  It checks that the barrel holds world pitch (peak 0.93° when added; bound now 1.2°),
  that `desired_head_pitch` stays in the world frame, and that POSE
  `head_pitch` matches the barrel. It fails without tilt compensation (4.0°)
  and on pre-#155 firmware (setpoint jumps 7.9°)
  ([sim #136](https://github.com/Thornbots/sim/pull/136)).
- Show fluorescent projectile balls in the MCB Gazebo suites and briefly dim
  the armor panel on each credited hit
  ([sim #135](https://github.com/Thornbots/sim/pull/135)).
- Give all four `mcb_match` robots team-colour sentry models with role stickers,
  chassis-mounted Light Indicators, and Gazebo role badges with live referee
  HP ([sim #134](https://github.com/Thornbots/sim/pull/134)).
- Add an image-in-the-loop CV estimation bench: `estimation.launch.py
  cv_source:=images model_onnx:=<path>` renders armor panels, runs a YOLO26-pose
  ONNX model on the CPU and feeds the real `roi_depth_node` keypoint chain;
  same-seed runs are byte-identical. The emulator stays the default. Results and
  gaps: [image bench](docs/investigations/cv-image-bench-2026-11-28.md)
  ([sim #128](https://github.com/Thornbots/sim/pull/128),
  [roi #19](https://github.com/Thornbots/Realsense_ROI_Depth_Rectifier/pull/19),
  [bridge #16](https://github.com/Thornbots/realsense-yolov8-nitros-bridge/pull/16)).
- Record sim suite videos with a Gazebo follow camera that frames our sentry
  and the nearest opponent at native resolution, so MCB and localization
  takes need no digital zoom (`record_e2e.py --camera preset` keeps the fixed
  view). Localization RViz trails use colour-blind-safe colours: truth white
  with a robot disc, raw odometry orange, EKF sky blue, map pose magenta
  ([sim #129](https://github.com/Thornbots/sim/pull/129)).
- Lockstep sim delivers every scan and the clock sample at a hold to readers
  that discovery matched late or that a CPU stall delayed: producer-chain
  stages latch `/scan` and read it reliably in rf2o, AMCL and
  `map_pose_publisher`, and clock readers are transient-local. A dropped scan
  had held `mcb_match` at an EKF acknowledgement. 21 hosted runs at 2 CPUs
  under load and 3 at 5 CPUs give byte-identical UART and shots per seed;
  3 needed a teardown SIGKILL from an upstream Fast DDS deadlock
  ([sim #132](https://github.com/Thornbots/sim/pull/132),
  [sentry_localization #55](https://github.com/Thornbots/sentry_localization/pull/55),
  [rf2o_laser_odometry #33](https://github.com/Thornbots/rf2o_laser_odometry/pull/33)).
- Coordinated sim E2E waits for UART discovery and EKF readiness at fixed
  simulation times. Headless runs and GUI captures score by simulation ticks
  and report a reaped shutdown escalation separately from the scored result
  ([sim #132](https://github.com/Thornbots/sim/pull/132)).
- `run_suite.sh mcb_match` now forwards `amcl_seed`, `red_delay_s`,
  `detector_seed` and `detector_noise` to the stack it starts. Before, every
  seeded run used seed 1. Each Sentry shot records a tracker / prediction /
  aim `miss_breakdown`. Over 15 distinct encounters with detector noise,
  drive misses are 8.7 cm RMS sideways (aim 6.1, tracker 3.9, prediction
  2.7). The head trails the plan and the full-outline gate fires near the
  plate edge, while tracker and prediction bias the same way
  ([investigation](docs/investigations/drive-aim-2026-11-27.html),
  [sim #131](https://github.com/Thornbots/sim/pull/131)).
- Hold AMCL to lockstep sim time in producer-chain E2E stages, so the
  `mcb_match` route and drive-phase hit rate no longer depend on host CPU.
  The same `amcl_seed` now gives the same drive at 5 and 10 container CPUs
  (drive start 18.35 s in all 23 accepted runs; drive 41.6% and 38.9%). Robot
  defaults are unchanged; its AMCL timing still follows Jetson load
  ([investigation](docs/investigations/drive-wallclock-2026-11-27.html),
  [sentry_localization #54](https://github.com/Thornbots/sentry_localization/pull/54),
  [sim #127](https://github.com/Thornbots/sim/pull/127)).
- Make sim's `compare_runs` reject comparisons that establish nothing: no
  shared records, a missing counterpart, malformed or non-object trace records
  and invalid tolerances now fail, absent optional outputs are reported as not
  compared, and booleans no longer compare equal to numbers
  ([sim #70](https://github.com/Thornbots/sim/pull/70)).
- Stop tracking sim's committed colcon `build/`, `install/` and `log/`
  output and ignore those directories
  ([sim #125](https://github.com/Thornbots/sim/pull/125)).
- Show fading hit and miss traces in the aim bench's RViz view and fail parked
  bench cells with unscored launcher exits ([sim #123](https://github.com/Thornbots/sim/pull/123)).
- Show localization drift and EKF recordings with the RViz map, lidar and
  pose trails beside a closer overhead Gazebo view of the drive route
  ([sim #121](https://github.com/Thornbots/sim/pull/121)).
- Write an authoritative JSON verdict for each guarded sim suite run and use
  it for the suite exit status and recording banner. The gz server now runs
  as sim's `gz_server`, which no longer deadlocks on SIGINT at teardown; the
  sim stack checks and nightly cleanup also match it
  ([sim #120](https://github.com/Thornbots/sim/pull/120)).
- Add `scripts/agent_job.sh`: agents start long jobs detached with a log
  and an exit-code file, then block once on `agent_job.sh wait`, instead of
  `until grep …; sleep` poll loops
  ([Docker skill](.claude/skills/isaac-ros-docker/SKILL.md#long-jobs-start-detached-wait-once)).
- Define "full stop" for this workspace: PRs target `nightly`, proof includes
  sim suites but never physical robots, and a multi-repo change is ready once
  its package PRs and gitlink-bump PR are ready with a stated merge order
  ([AGENTS](AGENTS.md#full-stop)).
- Make defeated robots disappear from simulated armor detections, prevent
  friendly damage, and report referee credits separately from geometric
  accuracy in `mcb_match`. Stage the fight to exercise drive, parked and spin,
  and fail the scenario when any segment has zero attempts
  ([sim #119](https://github.com/Thornbots/sim/pull/119)).
- Record any sim suite as a 1× simulation-time MP4 with its checker verdict and
  an optional PR-sized clip ([sim #118](https://github.com/Thornbots/sim/pull/118)).
- Start the paced aim bench clock after the target manager and aim stand-in
  match their DDS links ([sim #114](https://github.com/Thornbots/sim/pull/114)).
- Scale the tracking bench truth watchdog for slower simulation runs ([sim #117](https://github.com/Thornbots/sim/pull/117)).
- Mark E2E stack shutdown before signaling producers so recordings can finish
  without a false lockstep timeout ([sim #115](https://github.com/Thornbots/sim/pull/115)).
- Frame the arena in E2E RViz and Foxglove views, avoid redundant map uploads,
  keep recent TF moving through the viewer, and release RViz display resources
  before shutdown ([sim #116](https://github.com/Thornbots/sim/pull/116)).
- Run workspace CI on pushes and PRs into `nightly`. Portable ROS CI keys each
  package by content and dependencies, skips passing keys and builds/tests the
  rest in a content-tagged GHCR image
  ([warm portable ROS CI](docs/CI.md#warm-portable-ros-ci)).
- Update robot image CI to uv 0.13.8 and docker/login-action 4.8.0.
- Build the pinned `robot_localization` fork in portable ROS CI so its install
  contains the EKF required by simulation; its own test suite remains skipped.
- Refresh firmware CI action and pyelftools pins
  ([MCBV3 #147](https://github.com/Thornbots/MCBV3/pull/147)).

- Refresh package ROS CI workspace pins to current nightly
  ([ROI #16](https://github.com/Thornbots/Realsense_ROI_Depth_Rectifier/pull/16),
  [rf2o #32](https://github.com/Thornbots/rf2o_laser_odometry/pull/32),
  [bridge #51](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/51),
  [localization #52](https://github.com/Thornbots/sentry_localization/pull/52),
  [lidar #17](https://github.com/Thornbots/sllidar_ros2/pull/17),
  [nav #8](https://github.com/Thornbots/nav_pkg/pull/8)).
- Update the quality-check Python dependencies; all workspace repositories
  retain their existing lint baselines.
- Robot acceptance T38 now rebuilds and measures the engine `launch.env` boots,
  not the retired yolo11s model, and the bridge's manual command matches it
  ([workspace #305](https://github.com/Thornbots/thornbots_workspace/issues/305)).

## 2026-11-20

Promoted from `nightly` 073cbb7a. Validated by workspace and package CI and the
Mac mini nightly tests; no physical robot tests ran for this release (robot
unavailable). Robot acceptance stays open in
[ROBOT_TESTS](docs/ROBOT_TESTS.md).

### High — changes what a robot does or how you deploy/operate it

- **Real-robot behavior:** after applying a RELOCALIZE, the MCB sends PING 7 and
  `mcb_relay` stops that fix's remaining retries; the 1 s refresh is unchanged.
  PING carries no sequence, so a late acknowledgement can end a newer fix's
  retries. Reflash the MCB with matching Jetson packages before robot tests
  ([MCBV3 #145](https://github.com/Thornbots/MCBV3/pull/145),
  [thornbots_pkg #79](https://github.com/Thornbots/thornbots_pkg/pull/79),
  [bridge #49](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/49),
  [sim #110](https://github.com/Thornbots/sim/pull/110)).

- **Real-robot behavior:** rf2o parked reference scans are on by default for
  the sentry. Once `/odom` holds still for 2 s, rf2o matches against one anchor
  scan per park, expiring after 7.5 s, so scan-match noise stops integrating
  into parked drift; a shove past 2 cm drops the anchor. Enabled before the
  physical parked test by decision on 2026-11-15, validated in sim only: the
  T39 robot run (head idle and panning, hand shove) now confirms it
  ([ROBOT_TESTS T39](docs/ROBOT_TESTS.md#parked-localization),
  [sentry_localization #18](https://github.com/Thornbots/sentry_localization/pull/18)).

- **Real-robot behavior:** The target manager assigns and clears tracked targets,
  and the MCB replans aim continuously with a full-panel impact gate. Above
  |yaw_rate| = π/2 rad/s it switches from panel chase to fixed crossing-line
  shot-gating, retaining measured-impact and crossing-window checks. The wire
  contract changed: reflash the MCB with matching Jetson packages. Type C cycle
  cost remains to be measured on the board; robot validation is pending
  ([MCBV3 #141](https://github.com/Thornbots/MCBV3/pull/141),
  [thornbots_pkg #76](https://github.com/Thornbots/thornbots_pkg/pull/76),
  [bridge #46](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/46),
  [sim #107](https://github.com/Thornbots/sim/pull/107),
  [sim #106](https://github.com/Thornbots/sim/pull/106)).

- **Real-robot behavior:** the sentry boot pitch reads correctly with the new
  pitch encoder zero (`PITCH_OFFSET` -0.26): firmware now wraps the boot
  encoder reading by one pitch-motor turn for every robot, so a level head no
  longer reads ~2.094 rad. Reflash the MCB to apply
  ([MCBV3 #142](https://github.com/Thornbots/MCBV3/pull/142)).

- **Real-robot behavior:** rf2o recovers when the robot clock jumps backward
  by more than 1 s: it resets its scan, odometry and head-TF history and keeps
  its last pose instead of failing. Wheel fallback also recovers once buffered
  odometry covers a scan. Parked reference scans are enabled on the robot by
  the entry above. In sim with references on, they hold one anchor per parked head sweep,
  expire it after 7.5 s and drop degraded matches; long parked patrols drift
  8–13 mm instead of 56–77 mm with references off. Not yet run on a robot
  ([rf2o #18](https://github.com/Thornbots/rf2o_laser_odometry/pull/18),
  [sim #44](https://github.com/Thornbots/sim/pull/44)).

- **Real-robot behavior:** Sentry aim follows and leads facing armor panels on
  spinning targets. Reflash the MCB firmware to apply; physical robot validation
  is pending. The sim aiming bench follows firmware defaults and retains an
  explicit shotgating comparison mode
  ([MCBV3 #140](https://github.com/Thornbots/MCBV3/pull/140),
  [sim #103](https://github.com/Thornbots/sim/pull/103)).

- **Real-robot behavior:** Sentry must run the restored upright lidar defaults
  to localize with its remounted sensor. The translation, yaw, blind sector
  and floor-to-scan height have not been remeasured on the robot since the
  remount; validate them before relying on localization
  ([thornbots_pkg #75](https://github.com/Thornbots/thornbots_pkg/pull/75),
  [sim #102](https://github.com/Thornbots/sim/pull/102),
  [sentry_localization #49](https://github.com/Thornbots/sentry_localization/pull/49)).

- **Real-robot behavior:** The Season 2 side wall moves to its rule-book
  position and the shipped `clean_map`, the robot's default AMCL map, is
  regenerated to match. AMCL drives RELOCALIZE, so field positions near that
  wall change. Not yet run on a robot
  ([sim #99](https://github.com/Thornbots/sim/pull/99),
  [sentry_localization #47](https://github.com/Thornbots/sentry_localization/pull/47)).

- **Real-robot behavior:** The armor tracker keeps the second armor-pair radius
  in its filter state, so both radii retain their uncertainty across panel
  handoffs instead of being reset. Not yet run on a robot
  ([thornbots_pkg #72](https://github.com/Thornbots/thornbots_pkg/pull/72)).

- **Real-robot behavior:** Firmware skips non-finite odometry pod readings
  instead of integrating them, marks navigation not localized and refuses
  RELOCALIZE until readings are valid again, so AutoDrive stops until the next
  accepted RELOCALIZE (about 1 s with the current relay). Not yet run on a
  robot; deploy firmware
  ([MCBV3 #137](https://github.com/Thornbots/MCBV3/pull/137)).

- **Real-robot behavior:** UART RELOCALIZE now sends the absolute AMCL field
  position instead of the drifting EKF `nav_odom` estimate, behind gates sized
  for AMCL (std ≤ 0.35 m, age ≤ 0.20 s, 1 m jump / 0.30 m step limits, 1 s
  refresh). Blank mapping keeps team-start odometry, and waypoint arrival uses
  the relay's held-position estimate. In sim, firmware-held position RMS fell
  from 0.31/0.28 m to 0.087 m (red/blue). Not yet run on a robot. Deploy
  firmware and ROS packages together
  ([MCBV3 #139](https://github.com/Thornbots/MCBV3/pull/139),
  [sentry_localization #48](https://github.com/Thornbots/sentry_localization/pull/48),
  [thornbots_pkg #74](https://github.com/Thornbots/thornbots_pkg/pull/74),
  [nav_pkg #5](https://github.com/Thornbots/nav_pkg/pull/5),
  [sim #101](https://github.com/Thornbots/sim/pull/101),
  [bridge #45](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/45);
  [measurements](docs/investigations/absolute-relocalize-2026-11-11.html)).

- Deploy matching firmware and ROS packages together: this batch separates
  raw aiming odometry from navigation corrections, changes hit-turn/reporting
  behavior, and rejects stale CV decisions at UART transmission. Head-TF/rf2o
  fixes and lidar angle compensation also affect robot localization. The
  default drivetrain stop cuts wheel current; centred manual drive holds
  zero wheel velocity.
- No physical-robot validation has been performed for this batch. Historical
  hosted/Renode results above and package test runs do not establish final
  release, camera/GPU, physical drivetrain, firing or combat acceptance. Final
  candidate CI/image checks remain release checks; see [CI limits](docs/CI.md#validation-boundaries).
- Slow parked scan-odometry drift remains open under
  [robot validation T39](docs/ROBOT_TESTS.md#parked-localization). The sim parked gate
  requires p95 ≤ 0.15 m, max ≤ 0.20 m and at least 95% stamped coverage;
  passing it does not establish long-duration stationary accuracy on hardware.
- Move aim planning to the MCB. The Jetson now sends the tracked enemy armor
  model as a new 80-byte `TARGET_STATE` UART frame on every tracker update, and
  the MCB does lead, panel choice, spin shot windows, fire lock, confidence and
  detection-age gates, and shot timing every 25 ms. `CV_TARGET` shrinks to a
  13-byte idle look point and can no longer request fire. This breaks wire
  compatibility: deploy firmware and Jetson packages together. Planner tuning
  is now in firmware constants. `auto.launch.py` drops `lead_enabled`,
  `firmware_latency_s`, `chase_settle_s`, `chase_margin_s`, `v_muzzle`,
  `fire_lock_s` and `gimbal_lag_s`, and robot startup drops `EXIT_VELOCITY`
  ([contract](ros2_dji_serial_bridge/UART_PROTOCOL.md#target_state-id7--tracked-enemy-armor-model);
  [MCBV3 #133](https://github.com/Thornbots/MCBV3/pull/133),
  [bridge #40](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/40),
  [thornbots_pkg #61](https://github.com/Thornbots/thornbots_pkg/pull/61),
  [sim #77](https://github.com/Thornbots/sim/pull/77),
  [isaac-ros-startup #26](https://github.com/Thornbots/isaac-ros-startup/pull/26)).
  The aiming bench now models the MCB holding aim while a shot is pending, so
  its moving-target floors drop to about 0.62 with per-shot hit rates
  unchanged. Hosted E2E parked hit rates regressed (speed 4: 2/28 against
  9/15-15/19), most likely because the fixture's zero-lag chase tuning is now
  board-default firmware constants; this is unverified and open
  ([measurement](sim/docs/mcb-aim-planner-2026-11-04.md)).
- **Real-robot behavior:** the sentry's waypoints move from the MCB to the Jetson. `thornbots_nav`'s
  `waypoint_nav`, started by `auto.launch.py` with `real_hardware:=true`, publishes NAV_GOALs. Its route
  runs from the Starting Zone centre, north to the doorway, east through it, and on to a pipes point +y
  of the bucket at (0, −2.4). The robot returns at HP ≤ 55% and heads out again above 99%. Outbound
  steps wait for IN_GAME. The remote's right switch up now schedules the firmware's `AutoDriveCommand`.
  `SimpleAutoDriveCommand` and its onboard routes are removed. The robot holds a field quarter turn
  while travelling, because the 0.745 m doorway is narrower than its spin sweep, and spins only at a
  goal. Flash the matching firmware with this workspace. Older firmware ignores the goals and runs its own route.
  ([nav_pkg](nav_pkg/README.md), [MCBV3 #132](https://github.com/Thornbots/MCBV3/pull/132)).
  Arrival is judged on `/localization/odom`. Not yet run on the robot.
- Aim and tracking use raw, never-relocalized MCB `odom`; EKF and RELOCALIZE
  correct only navigation `nav_odom` through a translation-only
  `nav_odom->odom`. The EKF no longer feeds its own heading back, the relay
  sends RELOCALIZE only when the navigation offset changes, and a team-start
  reanchor or sim clock reset is never interpolated across. POSE and CV_TARGET
  retain their current UART layouts but require matching firmware and Jetson
  updates. `mcb_drive` rejects zero native hits. The
  [controlled comparison, repeats and review-fix rerun](sim/docs/aim-localization-coupling-2026-10-11.md)
  predate the current firmware auto-drive route and are not controlled
  comparisons against it. See [MCBV3 #89](https://github.com/Thornbots/MCBV3/pull/89),
  [bridge #8](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/8),
  [thornbots_pkg #13](https://github.com/Thornbots/thornbots_pkg/pull/13),
  [sentry_localization #6](https://github.com/Thornbots/sentry_localization/pull/6), and
  [sim #16](https://github.com/Thornbots/sim/pull/16).
- The sentry now localizes with AMCL on the saved map by default instead of
  mapping from a blank graph: `auto.launch.py`, `localization.launch.py` and
  the service's `LOCALIZATION_MODE` default to `amcl`. MMM sessions still need
  `LOCALIZATION_MODE=mapping`; existing `/etc/thornbots/launch.env` files keep
  their value ([thornbots_pkg #40](https://github.com/Thornbots/thornbots_pkg/pull/40),
  [sentry_localization #29](https://github.com/Thornbots/sentry_localization/pull/29),
  [isaac-ros-startup #17](https://github.com/Thornbots/isaac-ros-startup/pull/17),
  [sim #57](https://github.com/Thornbots/sim/pull/57)).
- **Behavior change, robots:** off-machine DDS is now off by default and Foxglove on. The robot service sets
  `THORNBOTS_REMOTE_DDS=false` (no Fast DDS profile with Tailscale peers, `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`;
  `thornbots_pkg`'s pinned UDP-only nodes and `sentry_localization`'s two use loopback-only profile twins), so
  `ros2 topic`/`node` from a laptop sees nothing; `THORNBOTS_FOXGLOVE` (default `true`) keeps the read-only Foxglove
  bridge on port 8765. Cross-machine `ros2` returns with `THORNBOTS_REMOTE_DDS=true` in `/etc/thornbots/launch.env`
  (and a service restart); manual launches take `remote_dds:=true`. Sim, test launches and agent containers have both
  off (`foxglove:=true`, `remote_dds:=true`, `agent_container.sh up -F/-T` turn them on). The image's bashrc applies
  the switch after the next image build; `dexec.sh` applies it to agent containers now. Cause: bridged agent
  containers' SPDP to the robots' Tailscale IPs (~125 packets/s per `ros2` process) hung Colima twice on 2026-11-06;
  the Colima VM also drops bridged traffic to `100.64.0.0/10` unless a task opts out with `-T`.
- **Behavior change, robots and sim:** with remote DDS off (the default since #185), `auto.launch.py` and the sim launches
  now give every node `thornbots_pkg/config/fastdds_local.xml` (shared memory and loopback UDP, initial peer `127.0.0.1`,
  `maxInitialPeersRange` 128) and no `ROS_AUTOMATIC_DISCOVERY_RANGE`, instead of the `LOCALHOST` range with no profile.
  Under `LOCALHOST` the 37-participant sim stack did not find itself (a hosted `mcb_parked` cell timed out its first
  lockstep hold in a fresh container), and a 32-id range lost a hold in about 2% of runs. Still no packet to
  `100.64.0.0/10` (a defaults-off cell showed none on `docker0`; only gz-transport multicast left the container).
  Not yet run on a robot ([thornbots_pkg #68](https://github.com/Thornbots/thornbots_pkg/pull/68),
  [#69](https://github.com/Thornbots/thornbots_pkg/pull/69), [sim #91](https://github.com/Thornbots/sim/pull/91)).
- CV firing now waits for one second of confident tracking of the
  same robot (`fire_lock_s`), with an immediate bypass for nonspinning targets
  below `fire_stationary_speed_mps` (0.1 m/s). Brief stale, unconverged or
  low-confidence gaps on the same track preserve the timer for
  `fire_lock_grace_s` (0.3 s); gap time counts, but firing remains blocked.
  Longer gaps, target timeout or switched tracks restart the wait. The minimum fire exit
  delay increases from 25 to 40 ms to give the gimbal time to acquire each aim
  ([thornbots_pkg #43](https://github.com/Thornbots/thornbots_pkg/pull/43)).
- Robots now use an explicitly pulled registry image as their dependency base and build current source as an offline overlay. Startup pins the prepared image and rejects missing or shadowed overlay packages; image publication also checks the offline build. Ordinary source changes no longer require image builds or pulls. Local image building/shipping is an emergency fallback; equipped-robot startup acceptance remains open ([common #21](https://github.com/Thornbots/isaac_ros_common/pull/21), [startup #24](https://github.com/Thornbots/isaac-ros-startup/pull/24), [workflow](isaac_ros_common/docker/README.md#building-the-robots-image)).
- Include `thornbots_nav` in the robot image, offline overlay and startup checks,
  and use the ROS apt `robot_localization` package for robot images
  ([common #25](https://github.com/Thornbots/isaac_ros_common/pull/25),
  [startup #28](https://github.com/Thornbots/isaac-ros-startup/pull/28)).
  See the [investigation](docs/investigations/robot-publication-2026-11-11.html).
- CV targeting now requests fire on every eligible 40 Hz publish tick instead
  of throttling requests to 2 Hz; the MCB filters pending requests. Confidence,
  detection freshness, planner shot windows and the 25 ms default delay floor
  remain in force ([thornbots_pkg #37](https://github.com/Thornbots/thornbots_pkg/pull/37)).
  The sim aiming bench uses the same policy without a fire-rate override
  ([sim #55](https://github.com/Thornbots/sim/pull/55)).
- The UART bridge drops CV decisions aged 200 ms or more, invalid/future
  stamps and frames behind a busy TX queue at the final nonblocking write
  boundary. Fresh aim/fire payloads and ROS/simulation decision stamps stay
  intact. See [bridge #19](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/19)
  and the [freshness contract](ros2_dji_serial_bridge/UART_PROTOCOL.md#jetson--mcb-freshness).
  The real-bridge PTY fixtures stamp each newly created decision to follow this
  contract ([sim #38](https://github.com/Thornbots/sim/pull/38)).
- Serial bridge checks decision freshness after acquiring the transmit lock,
  preventing stale aim data from being sent after contention
  ([serial bridge #43](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/43)).
- The sentry MCB's raw odometry and aim now boot at `(0, 0)` for either team, both facing the field's +y (`pi/2`), and the Jetson relocalizes navigation from the referee team's start. EKF seeding, passthrough navigation and AMCL wait for a valid REF_SYS team, then start at red `(-4.625, 0)` or blue `(4.625, 0)`; `mcb_relay` sends each confident absolute fix four times at least 0.3 s apart, so a lost first frame recovers. Firmware routes, position commands and NAV_GOAL driving stay off until the first RELOCALIZE. On the robot, navigation does not start without referee team data; the `initial_x/y` and `amcl_initial_*` launch arguments are deprecated and ignored. MMM parking checks measure from that raw zero. Sim fixtures model the zero raw boot, and the drift and parked E2E suites drive from the team start to center before scoring ([MCBV3 #119](https://github.com/Thornbots/MCBV3/pull/119), [thornbots_pkg #42](https://github.com/Thornbots/thornbots_pkg/pull/42), [sentry_localization #30](https://github.com/Thornbots/sentry_localization/pull/30), [ros2_dji_serial_bridge #30](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/30), [sim #58](https://github.com/Thornbots/sim/pull/58), [startup relocalization](ros2_dji_serial_bridge/UART_PROTOCOL.md#message-types)).
- The sentry drivetrain matches `main` again: the default stop command cuts
  wheel current and centred manual drive holds a zero wheel-velocity setpoint;
  the earlier nightly latched pod-position hold was removed. The sim
  parked-hold checks pin that behaviour. Nightly's chassis-power and peek gates moved to
  `feat/drivetrain-power-and-peek-gates`. See
  [MCBV3 #98](https://github.com/Thornbots/MCBV3/pull/98) and
  [sim #28](https://github.com/Thornbots/sim/pull/28).
- Aim now defaults to spin alignment gating: hold a steady center-to-shooter
  line and schedule fire for the predicted facing panel. The yaw rate filter,
  zero residual hosted lead and 94 ms indexing calibration remain unchanged.
  At the linked investigation revision, three Mac hosted repeats cleared
  every spinning cell, with pooled hits of 97.1% versus the then-nightly
  baseline's 17.3%; parked, drive, match and moving reached 85.5%, 93.5%,
  54.5% and 79.6%. Failed baseline accuracy checks remained diagnostic
  observations; clock-invalid attempts were excluded.
  Nonspinning prediction retains panel lead and hysteresis. Board lockstep learns one 5 ms batch ahead while retaining wall
  deadlines and timeout rejection. Renode installation now avoids the
  temporary-directory cleanup prefix that deleted writable fixtures. Firmware
  sleeps between SysTick interrupts during the three-second power-on guard;
  three complete Mac board boots take 102–116 wall seconds under the unchanged
  600-second startup limit. Three native-accepted Renode board repeats in that
  investigation improved drive hits from 30.5% to 85.1% and match from 23.7% to 54.1%, with zero
  lockstep timeouts in the selected runs. These are historical simulation
  measurements, not physical-board or final-release acceptance. See the
  [spinning and board investigation](sim/docs/aim-accuracy-2026-10-12.md#spinning-correction-and-board-comparison).
- Non-spinning aiming holds the most face-on physical panel until another
  faces the shooter more squarely. The measured 0.3 rad margin suppresses
  noise-driven panel flips; track changes, invalid states, spinning and timeout
  clear the hold. See [thornbots_pkg #9](https://github.com/Thornbots/thornbots_pkg/pull/9),
  [sim #11](https://github.com/Thornbots/sim/pull/11) and the
  [panel-choice measurements and compiled-firmware timing checks](sim/docs/panel-choice-2026-10-11.md).
- Complete T31 reporting: firmware retains the latest hit through control cycles
  until a complete REF_SYS write reports it. The report uses radians relative
  to the current chassis heading, positive CCW; the next report uses 123 until
  another hit. One-cycle control/UI reactions remain independent of this latch.
  See [firmware latch](https://github.com/Thornbots/MCBV3/pull/94),
  [emulator tests](https://github.com/Thornbots/sim/pull/22),
  [wire contract](ros2_dji_serial_bridge/UART_PROTOCOL.md#ref_sys-id3--referee-system-status)
  and [T31 validation](sim/docs/t31-hit-contract-2026-10-14.md).
- Pair the chassis-relative firmware hit-angle correction with per-frame Jetson
  hit-turn permission. Any held target estimate, including coasting/predicted
  tracks, clears `turn_to_hit`; no estimate, including patrol, permits it without
  a cooldown. Remove the incorrect gun-relative Jetson hit reaction. See
  [thornbots_pkg #14](https://github.com/Thornbots/thornbots_pkg/pull/14) and its
  [three-run hosted comparison](thornbots_pkg/docs/hit-permission-2026-10-15.md).
- REF_SYS hit angles now use radians relative to the current chassis heading,
  positive CCW, with firmware and hosted UART tests at nonzero head and chassis
  yaw. The wire payload is unchanged.
  See [firmware correction](https://github.com/Thornbots/MCBV3/pull/93) and
  [hit-angle contract](ros2_dji_serial_bridge/UART_PROTOCOL.md#ref_sys-id3--referee-system-status).
- The sentry's shot speed is 22 m/s everywhere: the MCB's pitch solve (was
  24), Jetson `v_muzzle` (was 25) and the robot service's `launch.env`
  `EXIT_VELOCITY=22.0`, plus sim ballistics and the aiming bench. Real robot:
  pitch rises slightly for the slower shot.
  [startup #14](https://github.com/Thornbots/isaac-ros-startup/pull/14),
  [MCBV3 #110](https://github.com/Thornbots/MCBV3/pull/110),
  [thornbots_pkg #36](https://github.com/Thornbots/thornbots_pkg/pull/36),
  [sim #53](https://github.com/Thornbots/sim/pull/53).
- Sentry firing uses the 20 ms indexer request-to-exit timed on the robot
  (was the sim's 94 ms): the MCB subtracts 20 ms and Jetson never sends a
  fire delay under 25 ms (`min_fire_delay_s`). The MCB now holds a pending
  shot instead of letting the next non-fire frame cancel it, and the sim
  indexer exits balls 20 ms into a feed. Hosted parked sim: hits 368/411 ->
  403/421. Real robot: verify shot timing and that no shots drop.
  [MCBV3 #110](https://github.com/Thornbots/MCBV3/pull/110),
  [thornbots_pkg #36](https://github.com/Thornbots/thornbots_pkg/pull/36),
  [bridge #27](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/27),
  [sim #53](https://github.com/Thornbots/sim/pull/53).
- Sentry auto-aim now turns the barrel's line through the CV aim point: the
  firmware adds the barrel's 12.8 mm left-of-yaw-axis offset (sentry_v2 CAD)
  to its yaw solve. In the hosted-MCB parked stage this cut the leftward hit
  bias from 19 to 8.5 mm; shots still land about 15 mm low and 8 mm left from
  gimbal settling error, which stays with the hardware-tuned gains for
  real-robot testing. Sim `shots.jsonl` now records each shot's position on
  its panel. Changes real-robot aim by about 0.6 deg at 1.2 m; verify on the
  robot. [MCBV3 #110](https://github.com/Thornbots/MCBV3/pull/110),
  [sim #53](https://github.com/Thornbots/sim/pull/53).
- The sentry and infantry MCB pitch solver (same gimbal) no longer shoots high close and low far: it uses the CAD pivot height and bore length (0.4035 m, 0.173 m) instead of the 0.28 m height retune, adds horizontal drag, and corrects a 0.042 rad shot launch bias fit to robot misses at 1 m and 3 m; confirmed on the sentry. Refit the bias, not the pivot height, if a range-dependent miss remains ([MCBV3 #127](https://github.com/Thornbots/MCBV3/pull/127), [aiming](firmware/MCBV3/README.md#aim-and-navigation-odometry)).
- Firmware tuning from the robots: every robot's flywheel PID returns to the earlier `{30, 0.1}`; hero flywheel max 4600 RPM (about 11.5 m/s); hero and standard drive without spin-follow and with a zero yaw offset (no yaw encoder; only the sentry reads one); sentry and standard pitch-down limit 5° (was 21°), sentry pitch offset 0.18 (was 0.52); hero bottom indexer on motor 7; sentry and standard aim projection offsets adjusted (sentry still aims high up close and low far away). Not covered by tests ([MCBV3 nightly](https://github.com/Thornbots/MCBV3/compare/e708e50...533642d)).
- Restore the firmware's automatic RMUL match-stage fire gate and report
  sampled IMU yaw in POSE telemetry. Correct sentry pitch wrapping at boot and
  align the simulation's encoder offset with its current calibration; firmware CI uses the matching
  UART fixture ([MCBV3 #138](https://github.com/Thornbots/MCBV3/pull/138),
  [sim #100](https://github.com/Thornbots/sim/pull/100)).
- `CVTarget.patrol` identifies every Jetson sweep and hit-turn patrol point
  on UART bit 3. The 15-byte payload and current firmware behavior stay
  unchanged; compiled-firmware tests verify all flag combinations and gates.
  Bridge diagnostic interval zero now disables its timer; negatives are
  rejected during startup.
  See [bridge #5](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/5),
  [thornbots_pkg #10](https://github.com/Thornbots/thornbots_pkg/pull/10),
  [MCBV3 #86](https://github.com/Thornbots/MCBV3/pull/86),
  [sim #12](https://github.com/Thornbots/sim/pull/12) and the
  [firmware verification](sim/docs/patrol-flag-2026-10-11.md).
- Automatic firmware aiming now releases the indexer's stop flag when shooting
  becomes allowed after calibration/SETUP. Existing shot-eligibility gates and
  manual aiming are retained. Sim models a loaded-cartridge reverse homing
  stop and checks CAN output as well as issued requests. The Renode board parked
  cell passed at that revision; physical-robot validation and repeatability
  remain open. See
  [MCBV3 #91](https://github.com/Thornbots/MCBV3/pull/91),
  [sim #18](https://github.com/Thornbots/sim/pull/18),
  [bridge #10](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/10), and
  [the recovery verification](sim/docs/mcb-indexer-recovery-2026-10-12.md).
- Sentry firmware now reports POSE `odom_status` 2 before the first successful
  Pico I2C read or when its age reaches 500 ms; healthy reads report 0. The
  threshold accommodates the measured 260 ms Pico cadence without changing
  odometry values ([MCBV3 #105](https://github.com/Thornbots/MCBV3/pull/105),
  [bridge #24](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/24)).
- Hero and standard MCBs now send POSE with x/y/velocity 0 and `odom_status` 2, so the Jetson gets gimbal angles and an `odom` frame for CV aiming; before, they sent only REF_SYS and standard's tracker had no frame ([MCBV3 #117](https://github.com/Thornbots/MCBV3/pull/117), [UART protocol](ros2_dji_serial_bridge/UART_PROTOCOL.md#pose-id2--chassis-pose-and-gimbal-angles), [ros2_dji_serial_bridge #29](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/29)). The same MCBV3 pin re-enables standard's auto-fire on left switch up (right mouse aims manually), lets a new CV target that wants to fire replace a pending one that doesn't, and corrects standard's pitch offset (0.32 to 1.26 rad), which had tilted its camera TF about 60° off.
- Moving RELOCALIZE corrections now predict to their estimated apply stamp
  without counting the inbound UART leg twice. This removes a velocity-times-
  UART-latency position bias; stationary corrections are unchanged. See
  [thornbots_pkg #12](https://github.com/Thornbots/thornbots_pkg/pull/12) and
  [relay timing](thornbots_pkg/README.md#mcb_relay).
- The sentry's rough auto-drive route keeps the spinning chassis clear of the
  wall end beside its start. The wall leg moves from 2.236 m to 2.5 m to the
  side. Only the two wall-leg waypoints use a 0.2 m arrival tolerance; all
  other waypoints retain 0.5 m, preventing corner cutting near the wall without
  tightening other routes. The old route could strike the wall end and wedge
  until the 15 s stuck timer. Not yet driven on the real field. See
  [MCBV3 #101](https://github.com/Thornbots/MCBV3/pull/101).
- The sentry hardware launch enables lidar angle compensation, so RF2O and
  slam_toolbox receive a fixed angular grid (720 bins on the measured A2M8)
  rather than a varying beam count. Stationary drift after this change still
  needs a robot run. See [thornbots_pkg #18](https://github.com/Thornbots/thornbots_pkg/pull/18).
- Sentry's lidar is now mounted upside down. A new `lidar_inverted` launch arg (default `true`) sets the driver's `inverted` flag, and the defaults move to the Oct 31 CAD mount: yaw 2.579 rad, self-filter -1.927..-0.171 rad. The robot needs this to localize and map again. Nose-up/down sectors and a head-turn fit still need measuring ([thornbots_pkg #47](https://github.com/Thornbots/thornbots_pkg/pull/47), [sim #59](https://github.com/Thornbots/sim/pull/59)).
- Replace the Jetson head patrol with idle looks (stage 1 of the
  [lidar-guided aiming design](docs/lidar-guided-aiming-2026-10-25.html)). With no
  camera target the head holds the last enemy for 3 s, holds where a hit turn
  left it for 2 s, then faces the enemy starting zone (`auto.launch.py`
  `idle_direction:=zone|hold`). The patrol launch argument is gone. Every
  non-target frame is non-firing with `turn_to_hit` set. Firing now requires a
  detection at most 0.15 s old (new `TargetState.detection_stamp`), and
  `room_check` `stale_cv` is diagnostic only. The wire format and firmware are
  unchanged ([thornbots_pkg #28](https://github.com/Thornbots/thornbots_pkg/pull/28),
  [ros2_dji_serial_bridge #21](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/21),
  [sim #45](https://github.com/Thornbots/sim/pull/45)).
- The `camera` frame is now the D435's RGB lens, 32.5 mm to the camera's left
  of the CAD cover centre, in both URDFs. Detections are deprojected from
  that lens, so real-robot aim points had landed 32.5 mm right of the panel;
  the sim hid it because its detector shared the frame. Real robot: aim
  shifts 32.5 mm left at any range.
  [thornbots_pkg #36](https://github.com/Thornbots/thornbots_pkg/pull/36),
  [sim #53](https://github.com/Thornbots/sim/pull/53).
- Sim and robot description use the team's 2026-10-26 low-resolution CAD
  (from sim #48 / thornbots_pkg #30), with `camera` on its RGB FOV apex and
  the firmware barrel offset at its 1.9 mm bore. `sim`'s `simplify_urdf`
  generator, config and vendored decimator are removed; edit `urdf/sentry_v2`
  directly. The CAD map-slice height (sentry_localization #20) is pinned too.
  [sim #53](https://github.com/Thornbots/sim/pull/53),
  [thornbots_pkg #36](https://github.com/Thornbots/thornbots_pkg/pull/36),
  [MCBV3 #110](https://github.com/Thornbots/MCBV3/pull/110),
  [sentry_localization #20](https://github.com/Thornbots/sentry_localization/pull/20).
- Adopt the team's 2026-10-26 low-resolution sentry CAD for robot/sim head,
  lidar, IR camera, muzzle and armor geometry, with a matching self-filter and
  nominal map-slice height
  ([thornbots_pkg #30](https://github.com/Thornbots/thornbots_pkg/pull/30),
  [sim #48](https://github.com/Thornbots/sim/pull/48),
  [sentry_localization #20](https://github.com/Thornbots/sentry_localization/pull/20)).
  The lidar moves only 16.6 mm in XY. The Oct 26 five-pose robot fit replaces
  the authored FOV-marker yaw (-8.568°) with scan zero 0.5907 rad (33.84°)
  and the verified scan-frame blind sector -0.5585..1.0123 rad.
  Round 2 preserves the muzzle's pitch-axis aiming contract with the CAD
  lateral offset; the unchanged aiming acceptance tests now pass. Independent
  mesh checks establish a 103.885 mm armor lower-edge stagger in the supplied
  CAD, exceeding the 2027 manual's physical S124 limit of 100 mm. Accepted
  on 2026-10-26 as a mechanical deviation with no material CV impact; the
  sim test pins a temporary 104 mm bound until the plates are corrected.
  The earlier position-only fit's 10.6 cm discrepancy is retained as provenance;
  the joint fit supports the CAD radius and measured scan-zero orientation.
  The armor spread is no longer a merge blocker. Keep the integration draft;
  scan-plane height and estimator robustness remain separate acceptance work.
- Simulation and AMCL use the corrected field export, including the restored
  bar near y = +3 m. Localization ships one canonical `clean_map`, regenerated
  at 2 cm resolution with one-cell obstacle growth; the alternate map and old
  annotated image are removed. The map YAML and localization tuning stay
  unchanged. See [sim #37](https://github.com/Thornbots/sim/pull/37),
  [field geometry](sim/README.md#the-world-frame),
  [saved map](sentry_localization/README.md#saved-map) and
  [sentry_localization #14](https://github.com/Thornbots/sentry_localization/pull/14).
  At integration, host geometry and 16 map checks passed, the portable
  workspace built and all 267 sim/localization colcon tests passed. Subsequent
  runtime checks exposed head-slew localization errors, addressed by the
  parked-localization fixes below; the map itself was not the cause.
- Firmware: controller-driven IMU recalibration on hero, infantry and sentry;
  sentry left switch DOWN looks by joystick with an offset, and auto-aim takes
  newMain's CV tuning (pivot-space target offsets, 20 ms firing latency now also
  on infantry, unmeasured there). Shot speed stays 22 m/s and the RMUL 3v3
  pre-match referee gate stays active. Untested on a robot
  ([MCBV3 7c524a9](https://github.com/Thornbots/MCBV3/commit/7c524a9)).
- The robot service starts again on images with the in-stack MMM coordinator: `auto.launch.py` failed with `launch configuration 'real_hardware' does not exist` whenever `real_hardware` was not passed, and `thornbots-launch.sh` stopped YOLO with it, so the service restart-looped. Sim always passed the argument ([thornbots_pkg #41](https://github.com/Thornbots/thornbots_pkg/pull/41)).
- The C++ [`mmm` node](thornbots_pkg/README.md#mcb-mapping-machine) now starts
  inside `auto.launch.py` with the normal stack. It resets the live mapping graph,
  captures stationary boot evidence, sends setup-failure PING 6, and delegates
  asynchronous map writing to localization's new save-now service. Ready saves
  remain guarded until durable completion; failed saves return the MCB through
  4 then 2. The manual Python workflow is restored without MMM/snapshot commands.
  Transient bad lidar scans now restart fresh evidence instead of permanently
  blocking saves. Fresh start requests create another session; starts during
  a save send setup failure without interrupting the save. Startup forwards
  the shutdown opt-in into the mapping node.
  Host shutdown is explicitly opt-in through startup's fixed request-file watcher;
  incomplete saves never request shutdown.
  Revalidated after merging nightly `33d0ef8` on the Mac mini: ROS reports
  612 tests, zero errors/failures and 11 skips; the updated MMM integration
  flow passes. GCC 14 firmware unit/control tests and all 95 UART fixture
  cases pass, as do the eight Linux startup tests and host quality checks.
  [PING contract](ros2_dji_serial_bridge/UART_PROTOCOL.md#ping-id5--mcb-mapping-machine-and-link-check)
  specifies ACKs for every peer-originated 1/3 or 2/4/6 in any state, including
  retries and final legs; originators send a final leg only once while awaiting
  the matching echo, then ignore further echoes to terminate the exchange.
  Odd retries use intervals >=0.5 s; the sliding five-second same-number
  window gates work only, ACKing distinct requests within it without execution.
  Main-only reply 0 remains the exception; unknown numbers are never echoed.
  Sentry firmware retries unacknowledged 1/3 every 500 ms and ignores late odd
  echoes, including ACKs of its final leg. The sim fixture runs this firmware
  and checks Main-only 0, unknown-number rejection and unconditional 2/4/6 ACKs.
  PING 4 returns Done to Mapping after a failed final save, restoring restricted
  manual drive and cancelling pending/queued save work. PING 6 (fail) moves
  Setup to Done and stops start retries; Done keeps drive stopped and head forward.
  The UART payload is unchanged; save ACK permits
  independent MCB-side power-off before storage completes, so data loss remains possible.
  [thornbots_pkg #35](https://github.com/Thornbots/thornbots_pkg/pull/35),
  [bridge #26](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/26),
  [localization #26](https://github.com/Thornbots/sentry_localization/pull/26),
  [startup #15](https://github.com/Thornbots/isaac-ros-startup/pull/15),
  [MCBV3 #111](https://github.com/Thornbots/MCBV3/pull/111),
  [sim #54](https://github.com/Thornbots/sim/pull/54).
- Operator workflow now lives in `thornbots_pkg`: use
  `ros2 run thornbots_pkg operator_workflow` with the existing subcommands and
  flags. Mapping/localize also supervise the image-provided read-only Foxglove
  bridge on port 8765 and stop it with the workflow. The operator reference,
  tests, startup link and mirrored mapping card follow the new package;
  localization gates and robot movement are unchanged.
  [thornbots_pkg #33](https://github.com/Thornbots/thornbots_pkg/pull/33),
  [sentry_localization #24](https://github.com/Thornbots/sentry_localization/pull/24),
  [startup #12](https://github.com/Thornbots/isaac-ros-startup/pull/12).
- Each robot's stack now defaults to its own `ROS_DOMAIN_ID`: sentry 7, standard 3, hero 1, chosen by hostname when `launch.env` leaves it blank. Sharing domain 1 over the tailscale peers let the sentry's `ref_sys` and TF reach standard, flipping its team colour filter. Shells joining a robot export its domain; the image's shells still start on 1 ([isaac-ros-startup #18](https://github.com/Thornbots/isaac-ros-startup/pull/18), [domain per robot](isaac-ros-startup/README.md#design-notes)).
- The Jetson now owns independent `red_start_x/y` and `blue_start_x/y` launch configuration, overridable per robot through `/etc/thornbots/launch.env`. Navigation, EKF/AMCL/saved-map SLAM priors, idle enemy-zone looks and operator registration use the same values. Defaults remain the unmeasured scrim starts ([ROADMAP T40](docs/ROADMAP.md#short-todos)). Firmware routes use field-centred coordinates and return to the boot point the Jetson's RELOCALIZE places, even after a mid-match reschedule; PURDUE2V2 is removed. Hosted firmware no longer sends a start in its simulator handshake; sim keeps its ARCC spawn and passes matching launch arguments to bringup ([MCBV3 #128](https://github.com/Thornbots/MCBV3/pull/128), [#129](https://github.com/Thornbots/MCBV3/pull/129), [localization #33](https://github.com/Thornbots/sentry_localization/pull/33), [bringup #50](https://github.com/Thornbots/thornbots_pkg/pull/50), [sim #61](https://github.com/Thornbots/sim/pull/61), [UART docs #33](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/33), [startup #21](https://github.com/Thornbots/isaac-ros-startup/pull/21)).
- USB installs now hand boot control back to the installed NVMe after
  NVIDIA's boot-order rewrite, remove the temporary installer entry, and
  validate passwordless sudo ([package change](https://github.com/Thornbots/isaac_ros_common/commit/daddcde43b663f811de1e7d80c29894a25d4f182)).
  Rebuild existing installer ISOs to include the fix. Reflash guidance adds
  the serial-console route,
  reinstall-loop diagnosis, safe capsule-variable writes and corrected ISO paths.
- The installer's NVMe boot entry now uses a full hardware device path
  ([1ebf714](https://github.com/Thornbots/isaac_ros_common/commit/1ebf714),
  [bb8ba8a](https://github.com/Thornbots/isaac_ros_common/commit/bb8ba8a)):
  after the 39.2.1 firmware update, short `HD()` entries fail to boot. Firstboot
  marks host setup done only after it succeeds
  ([4f8616b](https://github.com/Thornbots/isaac_ros_common/commit/4f8616b)) and
  waits for tailscaled before logging in
  ([c95e286](https://github.com/Thornbots/isaac_ros_common/commit/c95e286)).
  Standard now runs JetPack 7.2.1 on firmware 39.2.1.
- Stop tracing installer and firstboot commands that load provisioning
  credentials into journals ([package change](https://github.com/Thornbots/isaac_ros_common/commit/f498503783de23e98e6e9ea9f9ea1dab5a698b4b)).
  Rebuild existing installer ISOs to include this change.
- `firmware/MCBV3` is now a default submodule: `clone --recurse-submodules`
  and `submodule update --init` fetch it (robot firstboot included). It stays
  out of colcon and the image; [skip it](README.md#mcb-firmware) per checkout.
- New [`nav_pkg`](https://github.com/Thornbots/nav_pkg) package submodule (tracks `nightly`); it now holds `thornbots_nav` (below), built and tested by workspace ROS CI.

### Medium — notable features and fixes

- The sentry's referee-UI aim debug overlay follows whichever aim command is
  running, autonomous or right-mouse; before, it showed only the manual one.
  Yaw error wraps on both sides of ±π, the error readouts hide unless that
  command is targeting, and the shot marker stays on screen for 500 ms.
  Reflash the MCB to apply
  ([MCBV3 #143](https://github.com/Thornbots/MCBV3/pull/143)).

- sim lockstep no longer fails slow runs. `lockstep_coordinator` waits on
  live producers however long their wall-clock work takes; it fails at once,
  naming the topic, when a producer exits, and only after a 60 s deadlock
  guard when one is stuck. The gate times out only on coordinator silence,
  `bench_world` uses the same guard, and `e2e_suite` fails as soon as its
  stack exits instead of hanging. Fixes `mcb_parked` timeouts at cell
  boundaries under host load
  ([sim #108](https://github.com/Thornbots/sim/pull/108)).

- rf2o no longer carries a permanent offset when the robot moves before its
  first scan, or when rf2o restarts while moving. It used to latch the first
  `/odom` pose and initialize from a later scan; it now seeds at that scan's
  own odometry stamp, waits in a bounded queue for scan-time TF and odom, and
  caps that wait at 1 s so a stalled `/odom` or joint stream degrades rather
  than stopping rf2o. Failed matches without wheel fallback retain the coherent
  scan/pose/head reference so recovery preserves the full displacement.
  Startup topic aliases and remaps use resolved subscription names.
  In sim, moving 1.5 m before the first scan left 1.0 m on
  the old pin and 0.004-0.010 m now. This affects the normal rf2o/EKF launch;
  the competition `localize` default (raw wheel odometry) does not use rf2o.
  [rf2o_laser_odometry #16](https://github.com/Thornbots/rf2o_laser_odometry/pull/16).
- SLAM and AMCL no longer treat head motion as robot motion. Both cached the
  head-mounted lidar's mount from the first scan; slam_toolbox now tracks the
  `lidar` frame (`slam.yaml`, also the default robot launch) and AMCL refreshes
  the mount position each scan. In sim, a flat head-sweep SLAM circuit went
  from 0.735 m to 0.012 m p95 error, and a head-sweeping AMCL drive from
  0.205 m to 0.10 m max. Start new mapping sessions; old serialized graphs used
  the `root` base. See
  [sentry_localization #16](https://github.com/Thornbots/sentry_localization/pull/16).
- Fix the head-TF timing and rf2o head-motion handling that caused 0.1-0.4 m
  parked-localization errors during simulated target-acquisition slews. The
  shared robot path receives the same fixes; hardware validation is pending.
  The head TF now publishes at the 90 Hz POSE rate, not the 20 Hz
  `robot_state_publisher` default
  ([thornbots_pkg #23](https://github.com/Thornbots/thornbots_pkg/pull/23)).
  rf2o seeds and dead-reckons through the head's swing between scans, and
  skips scans whose head TF is more than 50 ms stale
  ([rf2o #14](https://github.com/Thornbots/rf2o_laser_odometry/pull/14),
  [sentry_localization #15](https://github.com/Thornbots/sentry_localization/pull/15)).
  `mcb_parked` now fails any cell whose map localization has p95 above 0.15 m,
  max above 0.20 m or under 95% stamped coverage
  ([sim #41](https://github.com/Thornbots/sim/pull/41)). Slow scan-odometry
  drift while parked is still uncorrected below AMCL's update thresholds
  (0.1 m translation or 0.05 rad odometry rotation); see the
  [rf2o notes](sentry_localization/README.md#configrf2oyaml) and
  [robot validation T39](docs/ROBOT_TESTS.md#parked-localization). The merged-package
  tree passed three hosted parked runs (12/12 cells each) and 560 colcon
  tests; earlier fix validation also passed AMCL `drift_correction`. See
  [workspace #88](https://github.com/Thornbots/thornbots_workspace/pull/88)
  for revisions and measurements.
- RF2O skips scans whose range count or angular geometry differs from its
  initialized grid, with a throttled warning, instead of reading past the
  scan. Regression tests cover shorter/longer scans, angle changes and
  recovery. See [rf2o_laser_odometry #10](https://github.com/Thornbots/rf2o_laser_odometry/pull/10).
- rf2o's `reference_scans` is available but off by default; this workspace
  keeps sentry_localization at `nightly` without enabling it. When explicitly
  enabled, it matches parked scans against earlier scans from the same head
  angle once `/odom` has held still for 2 s; wheel motion returns it to
  consecutive-scan matching. Earlier sim runs with references enabled reduced
  `mcb_parked` p95 from up to 0.090 m to about 0.01 m and tracked a 4 cm shove
  with the wheels held still (`parked_push`). These results do not describe
  the default configuration and remain unverified on hardware.
  The combined matcher retains scan-time startup and transactional failure
  recovery, caps its reference bank, and grades speed independently of anchor
  age. `/scan_odom` twist reports robot-frame vx/vy from consecutive accepted
  poses, with no robot consumer. See
  [rf2o_laser_odometry #17](https://github.com/Thornbots/rf2o_laser_odometry/pull/17),
  [sim #43](https://github.com/Thornbots/sim/pull/43).
- `fire_lock_s` (same-track dwell before firing, default 1.0 s) is now an `auto.launch.py` argument, so a robot can set it in `launch.env`'s `AUTO_LAUNCH_ARGS` ([thornbots_pkg #48](https://github.com/Thornbots/thornbots_pkg/pull/48)).
- The robot service's Foxglove bridge takes a `FOXGLOVE_ADDRESS` listen IP (default `0.0.0.0`, unchanged); `192.168.55.1` exposes it only on the USB tether ([isaac-ros-startup #20](https://github.com/Thornbots/isaac-ros-startup/pull/20), [watch live](isaac-ros-startup/README.md#use)).
- Add an opt-in [match Wi-Fi guard](thornbots_pkg/README.md#match_wifi_guard)
  and [host disconnect watcher](isaac-ros-startup/README.md#match-wi-fi-disconnect-opt-in):
  three consecutive referee battle messages disconnect every Wi-Fi device
  until reboot. Default launches remain unaffected. A host eduroam helper
  reuses system profiles and prioritizes autoconnect without handling passwords
  ([thornbots_pkg #38](https://github.com/Thornbots/thornbots_pkg/pull/38),
  [isaac-ros-startup #16](https://github.com/Thornbots/isaac-ros-startup/pull/16)).
- Add an opt-in CAN bus health diagnostic to the MCB firmware. Building with
  `scons build robot=<robot> can-bus-health=true` sends one DEBUG message per
  second with each bus's not-ready command cycles, per-motor feedback rates
  and bxCAN error state. Normal builds don't change. `tools/decode_can_health.py`
  decodes bags or hex, and `--command-frames CAN1,CAN2` adds a lower-bound
  bus-load estimate
  ([usage](firmware/MCBV3/README.md#optional-can-bus-health-layout-v1);
  [MCBV3 #134](https://github.com/Thornbots/MCBV3/pull/134)). Not yet
  exercised on a physical robot.
- Firmware developers can send opaque 0–128 byte debug blobs with a nonblocking
  MCB API; the bridge stamps them at estimated UART send start and publishes
  `/dji_serial_bridge/debug`, recorded in normal and match per-run bags.
  Portable ROS CI dependency pins now use the merged T25 workspace revision.
  The bridge includes T20 throttled logs and `Serial link` diagnostics with a
  `debug_msgs_pub` counter ([bridge #34](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/34)).
  Debug uses available UART budget and may delay one telemetry frame by up to
  10 ms while preserving all 90 Hz POSE / 10 Hz REF_SYS slots;
  scheduler service gaps over 100 ms restart a fresh cycle instead of replaying
  paused deadlines; no production values or sender are enabled. Deploy matching firmware and
  bridge revisions together ([wire contract](ros2_dji_serial_bridge/UART_PROTOCOL.md#debug-id6--opaque-firmware-debug),
  [bridge #35](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/35),
  [startup #23](https://github.com/Thornbots/isaac-ros-startup/pull/23),
  [MCBV3 #130](https://github.com/Thornbots/MCBV3/pull/130),
  [sim #62](https://github.com/Thornbots/sim/pull/62),
  [hosted verification](sim/docs/mcb-debug-bag-2026-11-01.md)).
- Sentry MMM now owns indicators and restrictions in its command, keeps odometry pods pointing in every mapping state while the remote is connected, and services pings through Jetson UART refresh ([MCBV3 #111](https://github.com/Thornbots/MCBV3/pull/111)). Turning the remote off now stops every motor, gimbal and pods included, without leaving the mapping state ([MCBV3 #114](https://github.com/Thornbots/MCBV3/pull/114)).
- Sentry MMM starts from the controller: left switch down and the right stick held up for 5 s. Inside MMM, each later 5 s hold (after a release) tries to save; no input leaves MMM ([MCBV3 #113](https://github.com/Thornbots/MCBV3/pull/113), [firmware README](firmware/MCBV3/README.md#mcb-mapping-machine-sentry)).
- MMM validated saves now allow re-parking within 0.50 m and 15° of the
  SLAM boot pose, with 0.60 m/18° exit hysteresis and a 0.50 m raw-odometry
  spawn guard. Boot capture still requires raw odometry within 0.30 m of the
  team start; parked stability and chassis-yaw checks are unchanged
  ([thornbots_pkg #45](https://github.com/Thornbots/thornbots_pkg/pull/45),
  [MMM](thornbots_pkg/README.md#mcb-mapping-machine)).
- Mapping save-now now finishes staging cleanup before reporting completion,
  including collision and backend failures. Timeout failures still respond
  promptly and keep the saver busy until the backend replies and the abandoned
  staging directory is removed ([sentry_localization #27](https://github.com/Thornbots/sentry_localization/pull/27)).
- Low-space startup pruning explicitly protects the active run even with zero retained runs. Regression tests prove oldest-first bag/log deletion, stopping when space recovers, retention, and active-run/latest-link preservation ([startup #22](https://github.com/Thornbots/isaac-ros-startup/pull/22), [pruning](isaac-ros-startup/README.md#design-notes)).
- Repeated rf2o warnings now show the first event and sample repeats every five seconds, retaining totals in log samples and publishing counters under stable event IDs in match-quality diagnostics ([rf2o #21](https://github.com/Thornbots/rf2o_laser_odometry/pull/21), [warning logs](rf2o_laser_odometry/README.md#warning-logs)).
- Bridge referee and CRC logs now sample repeats every five seconds while retaining lifetime counters; rare RELOCALIZE corrections and operator PING checks log every event. Standard ROS `/diagnostics` reports interval-based serial health and every DIAG counter, including recovery and stalled links ([bridge #34](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/34), [levels](ros2_dji_serial_bridge/README.md#diagnostics)).
- `waypoint_nav` gains an off-field test route: `nav_route:=square` on `auto.launch.py` (or
  `route:=square` standalone) loops a 1 m square from the robot's first localized pose, +x then +y,
  for either team and without referee data. The match route stays the default
  ([nav_pkg #2](https://github.com/Thornbots/nav_pkg/pull/2),
  [bringup #62](https://github.com/Thornbots/thornbots_pkg/pull/62)).
- Launch-time lidar translation/yaw and scan-frame blind-sector overrides,
  including sectors across scan zero. Defaults use the Oct 26 CAD mount and
  robot-measured scan zero/self-filter; the spawned sim sensor matches the TF
  ([thornbots_pkg #32](https://github.com/Thornbots/thornbots_pkg/pull/32),
  [sim #50](https://github.com/Thornbots/sim/pull/50)).
- Passive parked room health checks with dated evidence and PASS/FAIL/SKIP for
  serial/head TF rates, scan geometry, rf2o output, stamps and stationary drift,
  plus optional camera and stale-CV blocks
  ([thornbots_pkg #26](https://github.com/Thornbots/thornbots_pkg/pull/26)).
  Run from the robot container using the
  [bring-up command reference](thornbots_pkg/README.md#parked-room-health-check);
  the observer issues no motion commands or MCB probes.
- Container-terminal room/field SLAM snapshot, occupancy registration and AMCL
  convergence workflow, with live raw-odometry EKF seeding and measured AMCL starts
  ([sentry_localization #16](https://github.com/Thornbots/sentry_localization/pull/16),
  [thornbots_pkg #24](https://github.com/Thornbots/thornbots_pkg/pull/24)).
  Full-field mapping uses level observation stations with `pause`/`resume`
  scan insertion; field mapping and localization default to raw wheel input
  (`--rf2o` opts in). A sim full-field map reached 97.55% `clean_map` coverage
  and passed raw-input AMCL parked/drive gates.
  The operator card now uses one session directory, derives the referee team,
  rejects wrong-side/heading registrations and stale boot captures, retains
  separate autosave backups, warns on unsaved stops, and runs parked gates
  automatically during localization. No firmware or movement changes.
  Both team-start rehearsals passed after nonzero registration and restart.
  Room sessions now capture and prepare without referee input (`robot_id: 0`);
  practice fields can explicitly select `--no-referee --team red|blue` while
  retaining the raw-odometry start check.
  Field startup now verifies team/start before the backend and gates EKF seeding
  on referee re-anchoring; field maps support either live team. Contract starts
  are the default, surveyed refinements are bounded to 0.3 m, automatic parked
  gates use 3 s freshness, and EKF/unsaved-launch exits are supervised explicitly.
  After save, the NEXT prompt selects `prepare-room` for room sessions and the
  yaw-only alignment step for fields.
- Construct localization backends and their lifecycle managers in one process
  to avoid startup service-response discovery races, and remove the drift suite's
  automatic robot restart. Startup errors identify the missing TF link.
  The sim clock bridge now uses UDP-only DDS so a stale shared-memory reader
  port cannot block global time publication; a focused clock-delivery test
  checks fresh contexts and the transport invariant.
  At the T30 revision, two final full drift confirmations passed 9/9 each
  without startup retries or relaxed limits; large simulator yaw excursions
  also reproduced. These results predate the field/map and parked-localization
  fixes below and do not validate the final release candidate.
  Portable CI dependency pins now follow the integrated current UART contract. See
  [localization #9](https://github.com/Thornbots/sentry_localization/pull/9),
  [sim #26](https://github.com/Thornbots/sim/pull/26).
- Firmware: setting the first UI container no longer dereferences a null
  container; sentry now schedules its draw command at startup like hero and
  infantry ([MCBV3 3a98bf0](https://github.com/Thornbots/MCBV3/commit/3a98bf0)).
- Launch stopping now lists and signals only verified container-owned ROS
  launch/run trees, including when the container shares the host PID namespace.
  PID 1, host processes and non-ROS roots are refused; the force bypass is gone.
  Stop matching trees directly with `kill_launch.sh --match <literal-substring>`
  ([isaac_ros_common #17](https://github.com/Thornbots/isaac_ros_common/pull/17)).
- Season 2 3v3 field: the sim default world, localization `clean_map` and team starts (±5.25, −3.0)
  ([sim #63](https://github.com/Thornbots/sim/pull/63),
  [localization #35](https://github.com/Thornbots/sentry_localization/pull/35),
  [bringup #52](https://github.com/Thornbots/thornbots_pkg/pull/52)). The bucket of pipes and the pipe
  arrangement are CAD estimates.
- Simulation: the Renode board backend runs again. sim `9360b27` (T17 "identical hosted runs") stalled every Renode stage
  at its first release (`lockstep timeout: gz not held at 0.020 s`): `OpponentMover` waited 5 s wall for a path sample no
  producer makes, because the first sample, stamped with the producer's first tick, reached it during the board boot
  before the clock had left zero ([sim #96](https://github.com/Thornbots/sim/pull/96)). Hosted runs are unchanged
  (identical `shots`/`states` again, 0 lockstep timeouts and latest-TF fallbacks). `lifecycle_check.sh --repeat 4` on
  the board backend then passed 80 of 80 ([sim #97](https://github.com/Thornbots/sim/pull/97),
  [record](sim/docs/lifecycle-2026-11-05.md)); roadmap track C is complete.
- Simulation: repeated hosted runs now write identical `shots.jsonl` and `states.jsonl` for every
  `mcb_parked` cell, `mcb_drive` and `mcb_match` (three unthrottled runs each; 0 lockstep timeouts, 0 latest-TF
  fallbacks). New package `robot_localization`, a fork of upstream 3.8.3 with two options that are off
  by default (`deterministic_measurement_order`, `publish_queued_stamps`), added as a submodule on `nightly`;
  only the simulation enables them (`sentry_localization`'s `ekf_deterministic_order`) and the E2E stack refuses to
  start on the stock package. The robot image and overlay do not build it, so robots keep the apt 3.8.3. `sim`
  gains exact-stamp coordinator acks, tick-keyed path, truth and parameter handling, a tick-counted scorer and
  `run_suite.sh` waits for the previous run's gz advertisements; `target_tracker` gains `tf_lookahead_s` and orders
  empty frames; `waypoint_nav` gains `epoch_zero_ready`. The RTF=1 and gz two-core runs of the T17 acceptance now pass (hosted; Renode bring-up regressed and was fixed, see
  [the T17 record](sim/docs/t17-consistent-runs-2026-11-05.md#cause-and-fix-2026-11-07),
  [robot_localization #1](https://github.com/Thornbots/robot_localization/pull/1),
  [sim #92](https://github.com/Thornbots/sim/pull/92),
  [sentry_localization #45](https://github.com/Thornbots/sentry_localization/pull/45),
  [thornbots_pkg #70](https://github.com/Thornbots/thornbots_pkg/pull/70),
  [nav_pkg #4](https://github.com/Thornbots/nav_pkg/pull/4)). No robot behavior changes.
- Simulation runs now stop with one SIGINT per process and leave nothing behind, on completion, Ctrl-C, SIGTERM,
  SIGHUP and a killed shell, for the hosted and Renode board backends: `run_suite.sh` forwards the signals and starts
  the launch behind a parent-death guard, gz sim starts without the `sh -c` wrapper that orphaned it, the `gz_bridge`
  executable replaces `parameter_bridge` (which crashed in Fast DDS teardown), the lockstep gate, firmware waits, board
  adapter and Renode honour a stop request, and `tools/lifecycle_check.sh` is the acceptance test. `seeded_ekf`
  exits 0 when interrupted during startup, absorbing a `robot_localization` startup abort. The early-interrupt bridge
  crash (about 1 of 20) came from `ros_gz_bridge`'s node never being destroyed, so Fast DDS's participant was torn down
  against rmw's listener thread at exit; `gz_bridge` now frees its context first and bounds its teardown with a
  logged 3 s watchdog, and the estimation and shot-hit suites drop their clock callback (it kept a node past `main`)
  on every exit. Hosted `lifecycle_check.sh --repeat 5`: 100 of 100; early-interrupt hunt: 0 bridge deaths in 1,200
  iterations (3 of 150 before). `tools/bridge_teardown_stress.py` repeats it
  ([sim #78](https://github.com/Thornbots/sim/pull/78), [sim #88](https://github.com/Thornbots/sim/pull/88),
  [sim #89](https://github.com/Thornbots/sim/pull/89),
  [sentry_localization #42](https://github.com/Thornbots/sentry_localization/pull/42)).
- Simulation: rf2o's scan odometry no longer varies between runs and its result reaches the
  EKF at a fixed lockstep hold. rf2o gains `extrinsic_lookahead_s` (default 0; the robot is
  unchanged) and `sentry_localization` gains the simulation launch arguments
  `rf2o_extrinsic_lookahead_s` and `scan_navigation_odom_topic`; `sim` adds `scan_odom_gate` and
  the `ekf_pre` chain. The Jetson-to-MCB stream now matches for 800+ lines (was 19) and `/odom`
  for about 26 s (was 14 s). T17 is still open: equal-stamp measurement order inside the stock EKF
  ([investigation](sim/docs/t17-consistent-runs-2026-11-05.md#2026-11-06-pass-2-rf2o-the-ekf-hand-off-and-what-is-left),
  [rf2o #28](https://github.com/Thornbots/rf2o_laser_odometry/pull/28),
  [sentry_localization #43](https://github.com/Thornbots/sentry_localization/pull/43),
  [sim #87](https://github.com/Thornbots/sim/pull/87)).
- Simulation: every Jetson-side producer of a UART frame is now a lockstep chain, so
  frames reach the firmware on a fixed 1 ms step instead of whenever a callback ran.
  `dji_serial_bridge` publishes a TX ack per frame and, in the simulator's
  `sim_tx_queue` mode, writes its frames when the coordinator flushes each hold, in a
  fixed order and gated on the hold time. The coordinator accepts any-of and counted
  ack groups and lagged holds; producers (`point_to_cv_target`, `target_selector`,
  `target_tracker`, `mcb_relay`, `waypoint_nav`) publish a none-mark when they send
  nothing; the MCB plugin holds physics at a delivered POSE until `/odom`, the EKF
  input, the relay and TF carry it. The E2E stack no longer launches `mmm` (its ping
  protocol runs on wall time), sets the stock EKF to a 34 ms period and the tracker to
  a fixed 25 ms processing delay (simulation only; robot defaults unchanged).
  T17 is still open: see the [investigation](sim/docs/t17-consistent-runs-2026-11-05.md)
  for what still differs between runs
  ([bridge #42](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/42),
  [thornbots_pkg #66](https://github.com/Thornbots/thornbots_pkg/pull/66),
  [nav_pkg #3](https://github.com/Thornbots/nav_pkg/pull/3),
  [sentry_localization #41](https://github.com/Thornbots/sentry_localization/pull/41),
  [sim #86](https://github.com/Thornbots/sim/pull/86)).
- The scored simulation harness is now a lockstep chain: it holds physics at a 50 ms
  tick until it has decided, bring-up ends at a fixed 10 s of sim time, cells start
  on whole simulated seconds, and the MCB plugin applies harness parameter changes
  on a known step. `point_to_cv_target` gains `nav_tf_lookup_lag_s` for its
  stamped-TF mode (robot default unchanged)
  ([sim #83](https://github.com/Thornbots/sim/pull/83),
  [thornbots_pkg #65](https://github.com/Thornbots/thornbots_pkg/pull/65)).
- Simulation detector and ghost-aim noise is drawn per (seed, robot, stamp) instead
  of from one shared stream, so it no longer depends on message arrival order
  ([sim #82](https://github.com/Thornbots/sim/pull/82)).
- Simulation E2E stages read `point_to_cv_target`'s TF at a stamp, not the
  newest to arrive, and fail on any miss (`allow_latest_tf:=false`,
  `tf_lookup_lag_s`; the robot keeps reading the newest TF)
  ([thornbots_pkg #64](https://github.com/Thornbots/thornbots_pkg/pull/64),
  [sim #81](https://github.com/Thornbots/sim/pull/81)).
- Simulation E2E stages now start from an epoch-zero barrier by default: gz
  starts paused and is released only once the detector, aim timer, opponents,
  MCB, robot spawn and every stack node are up, so no robot-start or spawn
  timer sets the simulated start time. The EKF starts at epoch zero from the
  spawn team's start (new simulation-only `seed_known_team`; robots unchanged),
  and Renode board runs are accepted by the same path
  ([sim #80](https://github.com/Thornbots/sim/pull/80),
  [sentry_localization #40](https://github.com/Thornbots/sentry_localization/pull/40),
  [thornbots_pkg #63](https://github.com/Thornbots/thornbots_pkg/pull/63)).
- Simulation E2E stages (`mcb_parked`, `mcb_drive`, `mcb_match`) now default to
  coordinated sim-time UART: frames are serialized at bytes x 10 / baud with
  per-frame bridge acknowledgments, and the bridge gates Jetson-to-MCB
  decisions on the same simulated wire. `uart_deterministic:=false` keeps the
  old PTY. Robot UART behavior is unchanged
  ([sim #79](https://github.com/Thornbots/sim/pull/79),
  [bridge #41](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/41);
  [T17 record](sim/docs/t17-consistent-runs-2026-11-05.md)).
- Sim's hosted MCB plant now round-trips sentry's real pitch encoder offset, counts successive
  physical chamber exits and models the indexer output shaft
  ([sim #76](https://github.com/Thornbots/sim/pull/76)). With it, `mcb_drive` scores hits again on the
  Season 2 field: it had scored 0 because the plant's pitch offset (1.62 rad) did not match the
  firmware's (0.18 rad). Sim only; no robot behavior change.
- Simulation uses the real field assembly (sim #29) for Gazebo geometry and
  match shot occlusion while preserving the field frame. This initial
  integration preceded the corrected export and regenerated map above; it
  does not establish clearance for every firmware route. See
  [the sim world frame](sim/README.md#the-world-frame) and
  [sim #30](https://github.com/Thornbots/sim/pull/30).
- Sim lidar uses the measured angle-compensated sentry A2M8 grid (720 bins),
  range limits and cadence, with scan timing and infinity return handling
  before the shared self-filter. Model approximations remain documented at the
  [sensor owner](sim/README.md#lidar-format-and-model-limits)
  ([sim #31](https://github.com/Thornbots/sim/pull/31)).
- The sim MCB emulator's PTY link is unique per stack
  (`/tmp/mcb_emulator_pty-<GZ_PARTITION>-<ROS_DOMAIN_ID>`), so concurrent sim
  stacks no longer steal each other's UART; a link owned by a live stack is
  refused, except when a stale link points to the new stack's own reused PTY
  (see the fix below). Sim only; no robot or wire change
  ([sim #32](https://github.com/Thornbots/sim/pull/32)).
- E2E GUI stages use a dedicated RViz view and scene-only gz layout. The
  sim recorder produces synchronized 1080p H.264 demos retimed from `/clock`,
  with stage/time/score captions and scored shot markers. See
  [recording workflow](sim/README.md#record-an-e2e-demo)
  ([sim #20](https://github.com/Thornbots/sim/pull/20)).
- Sim runs the Type C board ELF under pinned Renode through its own calibration
  and peripheral drivers, with separate CAN motor feedback and command capture
  for each bus. CAN2 software reset preserves CAN1 receive filters so wheel
  feedback reaches the board drivers. DBUS remains absent through calibration
  so firmware samples its yaw home. The bridge drops queued frames whose send
  start precedes clock zero. Startup sysid generators are constructed in place
  to avoid exhausting the board's startup stack; normal control gains and wire
  payloads are unchanged. See [sim #17](https://github.com/Thornbots/sim/pull/17),
  [MCBV3 #90](https://github.com/Thornbots/MCBV3/pull/90),
  [bridge #9](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/9), and
  [verification and model limits](sim/docs/mcb-type-c-2026-10-11.md).
- Sim runs one native MCB control tick per gz physics step, supplies DJI motor
  feedback and applies motor outputs as forces instead of gz setpoint
  controllers. The UART bridge waits for the PTY. This completed track I's
  motor path at that revision; the later Renode board and firmware auto-drive
  work above completed those simulation paths. See
  [sim #14](https://github.com/Thornbots/sim/pull/14),
  [MCBV3 #88](https://github.com/Thornbots/MCBV3/pull/88),
  [bridge #7](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/7) and the
  [motor validation](sim/docs/mcb-motor-plant-2026-10-11.md). Drive/match diagnostics
  passed at that revision; parked hit-path repeatability remained unresolved.

### Low — internal: sim harness, CI, tests, docs, tooling

- The robot image holds TensorRT at 10.16.2.10 (cuda13.2): NVIDIA's repo now
  also serves 11.4, which broke `ros-jazzy-isaac-ros-tensor-rt` resolution.
  nav_pkg CI pins workspace tooling that lists it, and sim/thornbots_pkg CI
  build against a dependency workspace with the current bridge messages
  ([isaac_ros_common #27](https://github.com/Thornbots/isaac_ros_common/pull/27),
  [nav_pkg #7](https://github.com/Thornbots/nav_pkg/pull/7),
  [sim #112](https://github.com/Thornbots/sim/pull/112),
  [thornbots_pkg #81](https://github.com/Thornbots/thornbots_pkg/pull/81)).

- The sim's emulated sentry pitch encoder zero now matches the firmware's `PITCH_OFFSET` (-0.26, was a stale
  -0.09), and a sim test fails if they diverge. Sim only; no real-robot behavior change
  ([sim #109](https://github.com/Thornbots/sim/pull/109)).

- rf2o unit tests run as separate startup, reference-motion,
  reference-lifecycle and clock-reset executables with 120 s limits, and sim
  adds an opt-in `long_park_patrol` scenario (3-minute park with obstacle
  crossings, head patrol and a wheels-held shove)
  ([rf2o #18](https://github.com/Thornbots/rf2o_laser_odometry/pull/18),
  [sim #44](https://github.com/Thornbots/sim/pull/44)).

- The field STEP export places the blue Bumpy Road mirror correctly (it was
  stacked on the red side) and the placeholder donut pole sweeps along one
  smooth spline, so Onshape imports it without self-intersection. In the gz
  world only the pole visual mesh changes
  ([sim #104](https://github.com/Thornbots/sim/pull/104)).

- Refresh package CI dependency pins for `thornbots_pkg`, `sim` and the serial
  bridge so their ROS jobs include `thornbots_nav` and build compatible
  `CVTarget` consumers ([thornbots_pkg #73](https://github.com/Thornbots/thornbots_pkg/pull/73),
  [sim #100](https://github.com/Thornbots/sim/pull/100),
  [serial bridge #44](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/44)).
- Nightly tests include `nav_pkg` in checkout, dependency resolution and builds,
  fixing setup failures on the `thornbots_nav` dependency. MCBV3 is a standard
  workspace submodule; remove the former local firmware opt-out as described in
  [clone setup](README.md#mcb-firmware).
- Simulation: ROADMAP T17 status recorded. Sim UART, epoch-zero bring-up, stamped TF
  reads, keyed noise and a lockstep harness have landed; runs are still not
  bit-identical because Jetson-to-MCB frames arrive on different 1 ms steps
  ([investigation](sim/docs/t17-consistent-runs-2026-11-05.md),
  [sim #84](https://github.com/Thornbots/sim/pull/84),
  [sim #85](https://github.com/Thornbots/sim/pull/85)).
- Add opt-in strict simulator lockstep startup: it holds to the first positive
  scheduled deadline, stops on missing acknowledgments, and adds an epoch-zero
  readiness barrier with a bounded startup timeout and missing-topic
  diagnostics. The detector acknowledges epoch-zero initialization and consumed
  truth at scheduled capture stamps, rounded up to the next 1 ms physics step
  ([sim #73](https://github.com/Thornbots/sim/pull/73)). Scored T17 acceptance
  and downstream deterministic consumption gates remain open.
- Restore green nightly CI: reformat the bridge's coordinated clock callback
  for `uncrustify` ([bridge #38](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/38))
  and refresh all seven portable package CI workspace pins to an integration
  that includes the bridge's `SimFrameMetadata`, so sim's package CI builds.
  No behavior change.
- Extend the E2E epoch-zero diagnostic to `mcb_drive` and `mcb_match`: every
  ghost spawns at its scenario t=0 pose and yaw, and target and match timers
  start at zero ([sim #74](https://github.com/Thornbots/sim/pull/74)). Fixes the
  intermittent Gazebo abort, caused by one test launch's surviving gz server
  latching stale MCB readiness for the next. The aim phase can still slip 1 ms;
  scored acceptance remains open.
- Wire the opt-in parked E2E diagnostic to paused epoch-zero robot and opponent
  scene verification, detector and aim timer initialization, and MCB bootstrap
  before lockstep release ([sim #73](https://github.com/Thornbots/sim/pull/73)).
  The verifier safely tears down its transport callbacks and the diagnostic pins
  the expected timer phases. Scored acceptance and downstream first-data gates
  remain open.
- Add opt-in simulated epoch-zero initialization for the aim publisher’s
  timers, with a latched readiness acknowledgment
  ([thornbots_pkg #59](https://github.com/Thornbots/thornbots_pkg/pull/59)).
  Downstream E2E consumption gates remain open.
- Add opt-in paused epoch-zero UART clock bootstrap: the bridge reports actual
  clock receipt and the simulator waits for it and detector readiness before
  reporting plugin readiness ([bridge #37](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/37),
  [sim #73](https://github.com/Thornbots/sim/pull/73)). Scored acceptance remains open.
- Add an opt-in epoch-zero readiness barrier to strict simulator lockstep
  startup, with a separate bounded startup timeout and missing-topic diagnostics
  ([sim #73](https://github.com/Thornbots/sim/pull/73)). Scored T17 acceptance remains open.
- Add an opt-in paused-world spawn readiness gate to the simulator
  `opponent_driver`: it publishes epoch-zero `~/ready` only after a single
  correctly posed opponent is confirmed in a paused world at sim time zero, and
  exits on collision, wrong pose, nonzero epoch or timeout
  ([sim #73](https://github.com/Thornbots/sim/pull/73)). This does not establish a scored T17 run.
- Add an opt-in strict simulator lockstep startup primitive that holds to the
  first positive scheduled deadline and stops on missing acknowledgments
  ([sim #73](https://github.com/Thornbots/sim/pull/73)). The detector can
  independently acknowledge epoch-zero initialization and consumed truth at
  scheduled capture stamps, rounded up to the next 1 ms physics step; downstream
  deterministic consumption gates are still open.
- Add an opt-in sim-time UART relay fixture with a shared bridge baud for T17;
  Jetson input observed during a firmware cycle is deferred to the next cycle.
  The bridge now provides opt-in verified capture stamps and publication
  acknowledgments ([bridge #37](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/37));
  An experimental opt-in simulator metadata and acknowledgment path is under
  validation; its dedicated ROS clock path emits once per physics step and
  bridge matching is event-driven ([hosted diagnostic](sim/docs/uart-coordination-2026-11-03.md));
  scored integration and match repeatability remain open.
- Correct Season 2 side-wall face placement, preserve the central-road 15 mm printed-chain conflict, and clarify pole-height and building-spec page authority.
- Transcribe [Season 2 rule figures and power audit](docs/rules/season2-geometry.md), separating printed dimensions, derived placements and implementation estimates; retain unpublished-source and package acceptance under DOC14g/RULES-S2.
- Separate sim README experiment narratives into [dated history](sim/docs/simulation-history-2026-11-02.md), retaining current instructions and compatibility headings ([sim #71](https://github.com/Thornbots/sim/pull/71), DOC14f; independently reviewed and completed).
- Estimation harness reset acknowledgement ordering and scorer pacing handoffs
  are corrected without changing scored watchdogs or numeric limits
  ([sim #68](https://github.com/Thornbots/sim/pull/68),
  [validation status](sim/docs/de-harness-2026-11-02.md)).
- The sim suite wrapper and T3 shortcuts use `localization_drift`, `ekf`, `aim` and `tracking`; `mcb_*` stage names are unchanged ([sim #65](https://github.com/Thornbots/sim/pull/65), [sim tests](sim/README.md#run-the-tests)).
- Unfinished plans, package open-work lists and dated follow-ups now route to two canonical homes;
  the consolidation audit recorded sources and dependencies, including distinct T23 visibility/visualization/head stages corrected H scan-bag provenance, and complete T17 suite-order/no-wall-time-sleep gates. Distinct mapping duplicate-graph and transient save-freshness investigations remain explicitly open with source evidence and acceptance.
- Open work now separates unfinished Mini/software/sim tasks in [ROADMAP](docs/ROADMAP.md) from physical validation in [ROBOT_TESTS](docs/ROBOT_TESTS.md). Completed items are removed after integration; final completion also requires a separate full automated-suite pass on integrated nightly.
- Document [rf2o fork usage](rf2o_laser_odometry/README.md#thornbots-fork-and-usage), move [October 3 parked results](sim/docs/mcb-parked-results-2026-10-03.md) into a dated report, and narrow the [remaining documentation audit](docs/ROADMAP.md#issues-found) with sourced Season 2 match timing ([rf2o #23](https://github.com/Thornbots/rf2o_laser_odometry/pull/23), [sim #64](https://github.com/Thornbots/sim/pull/64)).
- Adding a package submodule no longer needs a `reviewed_history` line; the policy hook and CI trust the imported history and check later bumps ([policy](docs/CI.md#repository-policy)).
- The [Sentry rules context](docs/ARCC_2026_SENTRY_CONTEXT.md) now follows the ARCC Season 2 (2027) manuals V1.0 of 2026-11-01 instead of ARCC 2026. Changes that matter to the robot: the 3v3 Sentry chassis limit drops to 80 W, there is a new Sentry Tournament (5×5 m, 120 W, 250 rounds, 2 minutes, no respawn, healing from damage dealt), armor hit faces are dot-matrix screens (style not yet published), the 3v3 field has Limbo Bars (420/300 mm) and object-scoring with Scoring-Area Penalty Zones instead of a Capture Point, and the Sentry weight limit is 28 kg including the referee system. Firmware, sim and nav defaults have not been changed yet.
- MCBV3 dev container: one config that mounts the whole workspace, so git and the policy hooks work from `firmware/MCBV3` (standalone clones are no longer supported); CMSIS-DAP hardware debugging targets the STM32F407IG and the selected robot; `.vscode` drops stale Windows-only settings ([MCBV3 #121](https://github.com/Thornbots/MCBV3/pull/121), [#122](https://github.com/Thornbots/MCBV3/pull/122), [#123](https://github.com/Thornbots/MCBV3/pull/123), [README](firmware/MCBV3/README.md)).
- Commit signing is no longer required: the policy hooks and CI `policy` job drop the signature and `commit.gpgsign` checks, so unsigned commits push and pass. Gitlink fast-forward, reviewed-history and `.msg` stamp checks are unchanged ([repository policy](docs/CI.md#repository-policy)).
- Field mapping now follows MMM: the root README "Map a new field" procedure is removed, the [Notion mapping doc](https://app.notion.com/p/fff357611caa4131b216742bb7c6e048) covers the MMM operator steps with a [state diagram](docs/images/mmm-states.png), MMM drivers need no speed rule because the MCB caps drive speed, and the manual workflow allows 0.4 m/s instead of 0.2 m/s ([thornbots_pkg #44](https://github.com/Thornbots/thornbots_pkg/pull/44)).
- Agents may restart a robot's `thornbots` stack without asking; other physical-robot runs still need approval ([AGENTS](AGENTS.md#containers-and-runs)).
- The workspace [AGENTS](AGENTS.md) no longer sets delegation rules; agents follow their own harness and user defaults.
- The Mac mini's [nightly run](docs/CI.md#nightly-tests) now builds and tests
  the robots' JetPack image on the registry's shared base layers after a local
  PASS, publishing immutable workspace SHA and nightly tags with bounded local
  cache and old registry-tag cleanup. Containerd base content is fetched before
  retagging so snapshot reuse cannot send missing-blob export requests to nvcr.
- A [hosted MMM end-to-end suite](sim/README.md#run-the-tests) connects the
  compiled sentry firmware to the real bridge and in-stack mapping node, covering
  telemetry load, UART faults/backpressure, restarts, restrictions and validated
  saving. Start/save inputs are private to the hosted fixture; the hardware
  target excludes the hook.
- Clarify the field-mapping procedure: boot-pose
  provenance and SLAM save gate, session/room terms, still-head and slow-drive
  checks, controller continuity, and post-flash power/clock/container recovery.
  The [package workflow](https://github.com/Thornbots/sentry_localization/pull/23)
  owns the gate rationale; match boot keeps rf2o off
  after false-motion head-sweep replay findings.
- Complete the Map a new field operator procedure,
  deliberately mirrored to the Notion mapping doc: stop boot mapping, synchronize
  the clock, capture/map/save/register, check AMCL and configure/recheck match boot.
  Ten steps use the baked release image (verified by image ID), explicit manual
  head controls and CV suppression, plus Oct 25 odometry/head-motion gates and a
  technical reference correction ([sentry_localization #21](https://github.com/Thornbots/sentry_localization/pull/21)).
  No behavior changes.
- CAD odometry pod identities,
  with wheel positions, rolling directions and firmware encoder/field signs.
  Firmware and Oct 25 motion data establish the start-frame axes; the missing
  motor-to-CAD yaw datum limits source-part assignment. The models omit the pods.
- Lidar range documentation and a real-format rf2o test. No behavior change:
  the 0.15 m SLAM/AMCL range floor stays (the A2M8 minimum is 0.05 m; the
  self-filter's body coverage is unproven on hardware, see
  [sentry_localization #11](https://github.com/Thornbots/sentry_localization/pull/11)),
  rf2o gains a 720-beam -pi..+pi scan test
  ([rf2o #11](https://github.com/Thornbots/rf2o_laser_odometry/pull/11)), and stale
  sim/lidar text is corrected
  ([thornbots_pkg #20](https://github.com/Thornbots/thornbots_pkg/pull/20),
  [sim #34](https://github.com/Thornbots/sim/pull/34)).
- Untested step-by-step setup for running the Isaac ROS container on Windows
  with Docker Desktop on WSL2; an NVIDIA GPU is required. See
  [Windows (WSL2)](isaac_ros_common/docker/README.md#windows-wsl2),
  [isaac_ros_common #9](https://github.com/Thornbots/isaac_ros_common/pull/9),
  [#10](https://github.com/Thornbots/isaac_ros_common/pull/10) and
  [#11](https://github.com/Thornbots/isaac_ros_common/pull/11).
- Six English RoboMaster 2027 PDF editions and their original Chinese sources,
  linked from the [translation index](docs/rules/rm2027/README.md), with a
  reproducible renderer and English flowcharts. Completed the RMUC page review
  and translated contents lists across the full document set.
- Unofficial English translations of the RoboMaster 2027 RMUL and RMUC
  Rules and Participant manuals, the shared Robot Building Specifications
  Manual and the rule-change preview, checked against rendered pages. The RMUL
  Rules Manual includes translated contents, table and figure lists. The game context
  gains an [RMUL 2027 summary](docs/ARCC_2026_SENTRY_CONTEXT.md#robomaster-2027-rmul-base-rules)
  of Sentry, field and armor changes. See the
  [translation index](docs/rules/rm2027/README.md).
- MCBV3 shared headers now live at `MCB-project/src/util/HitTracker.hpp` and
  `MCB-project/src/util/MappingMachine.hpp`; includes and current firmware
  coordination docs use the matching paths. Firmware behavior is unchanged.
- MCBV3 IMU recalibration now lives in `MCB-project/src/util/ImuRecalibration.hpp`; class text and behavior are unchanged.
- Correct the hosted parked E2E idle-look zone to match its existing scene
  frame, restoring camera acquisition after patrol removal without changing
  paths or acceptance gates.
- Refresh the [Sentry rules context](docs/ARCC_2026_SENTRY_CONTEXT.md) against
  ARC 2026 V1.6 / building diff V1.3.1 and RMUS/RMUL 2027 V1.0.0; correct
  armor citations, distinguish actual rule changes from stale 2024 values,
  and flag the English 2026 basis and October 31 event rules as unconfirmed.
  ARC's September 2027 preview is separate from the RMUL comparison.
- Raise host quality tooling to pytest 9.0.3 for CVE-2025-71176 (insecure
  temporary-directory handling), retaining the other tooling pins. Package CI
  uses the patched tooling snapshot; the native Mac environment now requires
  pytest >=9.0.3 and locks 9.1.1
  ([isaac_ros_common #19](https://github.com/Thornbots/isaac_ros_common/pull/19)).
  Firmware CI remains on its existing snapshot.
- Removed `docs/JAZZY_FLASH.md` now that all four Orins run JetPack 7.2.1/Jazzy;
  it remains in git history. Remaining robot acceptance and the `ROS_DOMAIN_ID`
  0 switch are [robot acceptance T38](docs/ROBOT_TESTS.md#robot-acceptance).
- Complete the [local firmware check instructions](docs/CI.md#local-checks-for-prs-into-nightly)
  by linking the GCC 14 unit tests, hosted build and hosted UART/control tests.
- Clean up the YOLO bridge package description and RealSense configuration:
  remove an unused JSON preset and Humble-only bare `profile` keys. Launch
  behavior is unchanged. See
  [YOLO bridge #6](https://github.com/Thornbots/realsense-yolov8-nitros-bridge/pull/6)
  and [workspace #38](https://github.com/Thornbots/thornbots_workspace/pull/38).
- Each agent task makes and removes its own container (`isaac-agent-<task>`)
  instead of attaching to the user's, with a unique ROS domain, gz partition,
  worktree mount and build volumes enforced by `agent_container.sh`; stale ones
  are cleaned by label. On the Mac mini Colima runs only while an agent
  container does ([AGENTS](AGENTS.md#containers-and-runs),
  [skill](.claude/skills/isaac-ros-docker/SKILL.md#your-own-container),
  [isaac_ros_common #12](https://github.com/Thornbots/isaac_ros_common/pull/12)).
- Full GitHub CI and robot-image builds run on `main` pushes, PRs into
  `main` and manual dispatch; `nightly` runs its tests
  each night on the Mac mini (hosted firmware, colcon tests and the
  `mcb_parked`/`mcb_drive` sim E2E, then a dispatch of GitHub CI on nightly).
  PRs into `nightly` run no CI; authors run the
  [local checks](docs/CI.md#local-checks-for-prs-into-nightly) first.
  Build a nightly image on demand with `gh workflow run`; see
  [Nightly tests](docs/CI.md#nightly-tests) and the package PRs
  (e.g. [sim #36](https://github.com/Thornbots/sim/pull/36)).
- isaac_ros_common's README now links this fork's clone, image and Mac
  setup ([isaac_ros_common #8](https://github.com/Thornbots/isaac_ros_common/pull/8)).
  Standalone MCB flashing points at this repo's GitHub CI ELF artifacts and
  the current build path instead of GitLab
  ([MCBV3 #95](https://github.com/Thornbots/MCBV3/pull/95)).
- Add opt-in tracker innovation diagnostics and estimation-bench radius/prior
  controls. G.1 trials expose regressions in the full matrix, so tracker tuning,
  validity and estimation limits stay unchanged; defaults are numerically
  identical to before. See
  [tracker #16](https://github.com/Thornbots/thornbots_pkg/pull/16),
  [sim #25](https://github.com/Thornbots/sim/pull/25) and the
  [dated investigation](sim/docs/cv-estimation-g1-2026-10-15.md).
- English RoboMaster PDFs now preserve each Chinese source's page count,
  page breaks, tables and artwork positions. Contents, table and figure lists
  link to their destination pages; source-region translations prevent reflow
  from moving material onto different pages.
- Move standalone workspace reference documents into `docs/` and update
  incoming links in the workspace and its packages. Conventional root files
  (README, CHANGELOG, AGENTS and CLAUDE) stay at the repository root.
- Calibrate the hosted direct-sensor aim fixture's 8 ms gyro age and model
  projectile speed at 24 m/s, matching the firmware solver; add inherited
  muzzle motion and pose-latency controls. The 8 ms delay is fixture-specific;
  board execution uses its full IMU filter. Firmware yaw prediction now uses
  geared torque and configured friction, control integration uses the actual
  1 ms interval. That experiment introduced a zero-wheel-velocity parked
  hold and a 3 cm displacement limit, with estimated passive rolling
  resistance in sim. The later drivetrain reversion above removed the
  automatic hold: the default stop cuts wheel current; centred manual drive
  still holds zero wheel velocity. Three hosted pre-track-I repeats measured
  maximum chassis displacement of 19.2, 28.9 and 22.4 mm versus the 132.0 mm coasting observation. These
  scores are not controlled comparisons with the new board auto-drive route.
  Native failures remain failures, not accepted accuracy results; moving-shot
  accuracy remains an acceptance gate. See the [dated accuracy investigation](sim/docs/aim-accuracy-2026-10-12.md).
- Sim pose diagnostics distinguish local EKF field-alignment error from
  globally corrected localization error, retain capture-time TF exceptions,
  and retry delayed pose telemetry for up to one simulated second. The
  [follow-up investigation](sim/docs/aim-followup-2026-10-12.md) checks TF
  composition, startup gaps, nightly localization behavior and combat
  repeatability. `mcb_parked` first used a 0.10 m displacement bound; the
  accuracy experiment tightened it to 0.03 m and added powered velocity
  holding, which the later drivetrain reversion above removed. Those earlier
  measurements are not acceptance evidence for the current stop behavior.
  Capture-stamp and native accuracy failures remain visible.
- MCB driving stages select firmware waypoints and spin through DBUS instead of
  scripted chassis velocities. Renode board execution is the stage default;
  hosted execution remains an explicit fixture. The emulator supplies three-axis
  IMU samples and derives traction from gz model mass. Jetson UART is unchanged.
  Track I is complete; all three board stages pass at diagnostic tier, while
  calibrated combat accuracy and repeatability remain open. See
  [sim #19](https://github.com/Thornbots/sim/pull/19),
  [MCBV3 #92](https://github.com/Thornbots/MCBV3/pull/92),
  [bridge #11](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/11), and
  [board-stage verification and limits](sim/docs/mcb-auto-drive-2026-10-12.md).
- At the T32/T33 revision, all three hosted-firmware match stages were
  checked: parked moving cells failed, while drive/match passed diagnostic
  completion with zero native hits. Later aim and board-stage work above
  superseded these results; retain the historical
  [per-cell/segment results and native checker verdicts](sim/docs/match-check-2026-10-11.md).
- A fresh clone stays on the pinned package commits; the README and
  JAZZY_FLASH no longer check out every
  submodule's branch tip. Start work with `git switch -c` in the package. See
  [Working with submodules](README.md#working-with-submodules).
- Agents run tests, sim integration tests, sim benches and reruns as they see
  fit, and start laptop containers, VMs and stacks as needed, without asking.
  Physical-robot runs and restarting or stopping what an agent did not start
  still need the user. A delegation brief naming other user-approved actions
  counts as that approval ([runs](AGENTS.md#containers-and-runs)).
- Sim temporary-world cleanup tolerates repeated shutdown events, and the native
  log checker rejects launch exceptions. Fresh hosted MCB builds, UART traffic
  and live gimbal aiming were verified on x86_64. See
  [sim #10](https://github.com/Thornbots/sim/pull/10) and the
  [verification and shutdown findings](sim/docs/mcb-hosted-check-2026-10-11.md).
- `.claude/settings.local.json` is no longer tracked and is now gitignored; it
  held one maintainer's personal permissions and paths. Pulling this removes
  the tracked copy, so keep a backup first if you edited it locally.
- Firmware: Ctrl+Shift+B builds and flashes from the MCBV3 VS Code dev
  container. It now matches CI's toolchain, adds openocd and pipenv, sees the
  host's USB probe, runs as the host user and defaults the robot to SENTRY.
  Inside this workspace pick "MCBV3 (Isaac ROS workspace)" so commits are
  signed and run the policy hooks. Untested against a board: no flash yet.
  [MCBV3 #112](https://github.com/Thornbots/MCBV3/pull/112)
- Portable package CI now builds against the current nightly dependency
  workspace, restoring matching target-message and localization launch
  interfaces. Keep immutable dependency pins separate from reusable tooling
  pins; [CI policy](docs/CI.md) describes when to refresh them
  ([thornbots_pkg #34](https://github.com/Thornbots/thornbots_pkg/pull/34),
  [sentry_localization #25](https://github.com/Thornbots/sentry_localization/pull/25),
  [sim #52](https://github.com/Thornbots/sim/pull/52),
  [rf2o #20](https://github.com/Thornbots/rf2o_laser_odometry/pull/20),
  [serial bridge #25](https://github.com/Thornbots/ros2_dji_serial_bridge/pull/25),
  [ROI rectifier #10](https://github.com/Thornbots/Realsense_ROI_Depth_Rectifier/pull/10),
  [sllidar #11](https://github.com/Thornbots/sllidar_ros2/pull/11)).
- Sim's CV bench armor validation now checks ground clearance and the 400 mm
  maximum lower-edge height instead of an unsupported 60 mm minimum; rule
  citations link to the verified workspace comparison
  ([sim #51](https://github.com/Thornbots/sim/pull/51)).
- E2E referee parameter requests have a two-second response deadline and
  bounded retries of the current desired state, so a lost bring-up response
  no longer permanently blocks a later `drive=simple` update. Sim fixture
  only; see [sim #39](https://github.com/Thornbots/sim/pull/39) and
  [workspace #85](https://github.com/Thornbots/thornbots_workspace/pull/85).
- A new sim stack replaces a stale MCB PTY link pointing to its own reused
  `/dev/pts` number after an interrupted teardown. Links to other live PTYs
  remain protected, preventing one failed teardown from aborting subsequent
  E2E stages. Sim fixture only; see
  [sim #40](https://github.com/Thornbots/sim/pull/40) and
  [workspace #87](https://github.com/Thornbots/thornbots_workspace/pull/87).
- Nightly results require a zero runner exit and the complete valid stage
  report, so interrupted runs cannot pass after setup alone. Failure-driven
  SKIPs remain visible; malformed, duplicate or impossible records fail.
  See [nightly tests](docs/CI.md#nightly-tests).
- Automatic agent-container cleanup now removes only resources labelled for
  the creating invocation, including partial startup; duplicate task refusal
  preserves the existing container and volumes. Interruptible command waits
  let signal cleanup run while the helper is active and preserve piped input.
  Existing volumes are not
  silently reused. See [isaac_ros_common #15](https://github.com/Thornbots/isaac_ros_common/pull/15).

## 2026-10-10

### Added

- Native MCB batch lockstep for sim's three E2E stages, with stamped
  acknowledgments and timeout rejection. This changes simulation timing; full
  hit-path repeatability is open (T17). See [sim #8](https://github.com/Thornbots/sim/pull/8) and the
  [MCB emulator](sim/README.md#mcb-emulator).
- Repository quality checks and Jazzy CI on PRs and pushes to `nightly` and
  `main`: native arm64 robot-image build and package tests, GHCR publishing by
  branch and workspace revision, hosted sentry firmware tests, and CTest for
  startup helpers. GPU validation stays manual. See
  [CI coverage and limits](docs/CI.md),
  [workspace 5e2d584](https://github.com/Thornbots/thornbots_workspace/commit/5e2d584),
  [workspace #20](https://github.com/Thornbots/thornbots_workspace/pull/20),
  [startup #4](https://github.com/Thornbots/isaac-ros-startup/pull/4) and
  [MCBV3 #84](https://github.com/Thornbots/MCBV3/pull/84).
- A coordinated `nightly` branch in the workspace and all eleven top-level
  submodule repositories; `.gitmodules` tracks them and the workspace pins
  their integrated commits.
- A hosted MCB fixture that runs the checked-out sentry C++ control code
  against fake sensor, UART, referee/DBUS, CAN, ADC and clock interfaces. See
  [MCBV3 #82](https://github.com/Thornbots/MCBV3/pull/82).
- `mcb.launch.py` runs compiled firmware against Gazebo and the real ROS
  bridge; the T3 **MCB: run firmware** action builds this worktree first. See
  [sim #3](https://github.com/Thornbots/sim/pull/3) and
  [workspace #13](https://github.com/Thornbots/thornbots_workspace/pull/13).
- Simulated E2E stages `mcb_drive` (spawn-to-center) and `mcb_match` (two
  versus two over the Jetson UART; only our robot runs the real CV stack).
  `ros2 run sim compare_runs` diffs two runs. These are diagnostics, not
  combat-accuracy validation. See [sim a515ca6](https://github.com/Thornbots/sim/commit/a515ca6) and
  [sim c4d47f5](https://github.com/Thornbots/sim/commit/c4d47f5).
- `auto.launch.py` accepts `initial_x` and `initial_y` (default 0) so
  localization starts in firmware's spawn frame. See
  [thornbots_pkg be1af7e](https://github.com/Thornbots/thornbots_pkg/commit/be1af7e).
- A repository policy check in hooks and the CI `policy` job: signed commits,
  fast-forward gitlinks, and a documented `std_msgs/Header` in first-party
  `.msg` files. Install hooks with
  `python3 scripts/install_policy_hooks.py --recursive`. See
  [repository policy](docs/CI.md#repository-policy).

### Changed

- Field-frame coordinates (origin at field centre, x toward blue's base) in
  firmware, ROS bridge, robot stack, localization and sim, replacing the
  `mcb_x_right` axis swap. This changes real-robot odometry, aiming,
  relocalization and drive coordinates: deploy matching firmware and ROS stack
  together. Maps are rotated into the new frame and ARCC26's pose graph no
  longer ships, so `slam` needs one saved from a mapping run. See
  [workspace #12](https://github.com/Thornbots/thornbots_workspace/pull/12) and
  [UART protocol](ros2_dji_serial_bridge/UART_PROTOCOL.md#message-types).
- Robot and simulation nodes, scoring harnesses and startup helpers build as
  C++17 (launch adapters and lint tooling stay Python). Node names, topics and
  scoring thresholds are unchanged; localization uses `ament_cmake`; GTests
  replace the core pytest suites. See the [node graph](thornbots_pkg/README.md#nodes),
  [native port map](sim/README.md#native-port-map) and
  [workspace #17](https://github.com/Thornbots/thornbots_workspace/pull/17).
- Every simulated E2E stage (`mcb_parked`, `mcb_drive`, `mcb_match`; test
  `e2e_suite`) runs the compiled MCB firmware through the UART bridge, with
  `detector_standin` feeding gz truth instead of YOLO. The former non-MCB stage is gone;
  scoring uses field-safe paths and patrol is on. See
  [sim e834ba2](https://github.com/Thornbots/sim/commit/e834ba2) and [sim aef5ab1](https://github.com/Thornbots/sim/commit/aef5ab1).
- Sim's Python copy of MCB control logic is removed; firmware edits are tested
  by rebuilding the hosted executable. See [sim e594f56](https://github.com/Thornbots/sim/commit/e594f56).
- The simulated referee reports RFID zones in Taproot's current bit layout. See
  [sim 48455e2](https://github.com/Thornbots/sim/commit/48455e2).
- `pose_translator` stamps `/odom` and `/joint_states` with the incoming
  `RobotPose` stamp; the wall-clock fallback for zero stamps is gone, so
  upstream poses must carry a real stamp. See
  [thornbots_pkg 61725e1](https://github.com/Thornbots/thornbots_pkg/commit/61725e1).
- MCBV3 uses HitTracker for hit reactions and the UI hit ring. `CV_TARGET`
  bit 2 enables a 500 ms hit turn during no-estimate patrol. Per-frame
  gating, radian scaling and report latching were completed by T31 above; see
  [firmware limitations](ros2_dji_serial_bridge/README.md#where-the-firmware-stands)
  and [MCBV3 529fc4e](https://github.com/Thornbots/MCBV3/commit/529fc4e).
- MCBV3 drops the hopper lid indicator and Ctrl-only lid closing. The old
  infantry target is now `engineer`; `oldinfantry` and `oldstandard` build
  names are rejected. See [MCBV3 a2ea519](https://github.com/Thornbots/MCBV3/commit/a2ea519).
- Firmware builds are warning-free (`-Werror`) on GCC 13 ARM and GCC 14
  hosted. See [MCBV3 33e853e](https://github.com/Thornbots/MCBV3/commit/33e853e).
- `humble` is read-only in thornbots_workspace, sentry_localization, sim and
  thornbots_pkg (a ruleset blocks pushes and deletion, admins included); other
  repos are in [ROADMAP T36](docs/ROADMAP.md#short-todos).
- Workspace merges no longer advance package branches automatically; merge
  package PRs first. See
  [coordinated package integration](docs/CI.md#coordinated-package-integration).
- Docs: migration and hardware status consolidated in `JAZZY_FLASH.md`, CV
  interfaces in package READMEs and open work in `docs/ROADMAP.md`; package
  guidance updated for compiled firmware, match-stage patrol and saved-map
  startup.
- rf2o repository CI integrated with repaired workflow pins. See
  [rf2o #7](https://github.com/Thornbots/rf2o_laser_odometry/pull/7).

### Fixed

- Native harnesses keep service responses while reading results and shut down
  cleanly after the ROS context stops; CI disables background Git maintenance
  before cleanup, and `COLCON_IGNORE` keeps host startup helpers out of
  robot-image ROS tests. See [sim 4e9445a](https://github.com/Thornbots/sim/commit/4e9445a) and
  [workspace 0f928af](https://github.com/Thornbots/thornbots_workspace/commit/0f928af).
- Estimation pacing waits for model and aim consumption, seeded noise draws
  have a fixed order, and suite launches propagate failed tests and pacing
  timeouts. Runtime determinism and full Gazebo lockstep remain open. See
  [sim 80ddaa1](https://github.com/Thornbots/sim/commit/80ddaa1) and
  [thornbots_pkg 705840a](https://github.com/Thornbots/thornbots_pkg/commit/705840a).
- MCB UI drawing waits for its container, fixing a null-pointer crash when
  referee data arrives first (also affects real-robot builds). See
  [MCBV3 fff0c06](https://github.com/Thornbots/MCBV3/commit/fff0c06).
- Firmware aiming subtracts the pitch pivot's 0.39 m height from ground-frame
  `CV_TARGET.z`, correcting shots that aimed too high; needs physical shot
  validation. See [MCBV3 d792a61](https://github.com/Thornbots/MCBV3/commit/d792a61).
- Off-origin spawns no longer trigger a bogus startup relocalization to zero.
  See [sentry_localization 03e1e84](https://github.com/Thornbots/sentry_localization/commit/03e1e84).
- Target odometry twists are published in the child frame. See
  [sim d39fa60](https://github.com/Thornbots/sim/commit/d39fa60).
- Gimbal control no longer applies an extra degrees-to-radians scaling to the
  Taproot IMU's radians; this changes real-robot gimbal feedback and needs
  hardware validation. See [MCBV3 c1922aa](https://github.com/Thornbots/MCBV3/commit/c1922aa).
- Fixed a null comparison in navigation that GCC 14 exposed as a crash,
  null-safe command mappings, UART timeouts across boot-clock wraparound and
  uninitialized chassis velocity histories. See
  [MCBV3 33e853e](https://github.com/Thornbots/MCBV3/commit/33e853e) and
  [MCBV3 948cf88](https://github.com/Thornbots/MCBV3/commit/948cf88).

### Validation and limits

- Fake interfaces are active only in hosted builds. Physical motor dynamics,
  STM32 timing, boot calibration and projectile exit are outside the test
  boundary; none of this was flashed or verified on a physical robot.
- Results and revisions: [nightly validation, 2026-10-06](https://github.com/Thornbots/thornbots_workspace/blob/6bd0692ddd6f553a156eab624f7c85975c501136/docs/testing/nightly-2026-10-06.md),
  the 2026-10-08 sim sweep in
  [workspace e0f2425](https://github.com/Thornbots/thornbots_workspace/commit/e0f2425) (open problems in
  [ROADMAP issues](docs/ROADMAP.md#issues-found)), and firmware validation at
  [MCBV3 a2ea519](https://github.com/Thornbots/MCBV3/commit/a2ea519).
