# Engineer arm control and inverse kinematics

Run inverse kinematics and trajectory generation on the Jetson in a dedicated
ROS 2 `engineer_control` package. Keep calibrated joint-space control and
motion interlocks on the MCB. The ROS package would use the robot description
to plan reachable tool motion for objective handling. Start with joint-space
commissioning before enabling IK.
[Objective rules](../ARCC_2026_SENTRY_CONTEXT.md#battlefield-geometry-and-objectives-3v3)

## Evidence

- **Current firmware.** `robot=engineer` selects `InfantryControl`, which
  constructs `InfantryHardware` and runs the shared four-wheel drivetrain,
  gimbal, flywheel, indexer, servo, UI and Jetson subsystems. Its commands
  cover manual drive and gimbal operation and legacy launcher operation. It
  has no arm or lift subsystem, actuator assignments or commands. Its Jetson
  subsystem receives no odometry subsystem. The separate `EngineerHardware.hpp`
  contains legacy declarations. Indexer homing offset and power-limiter torque
  scaling still require calibration.
  [Target selection](../../firmware/MCBV3/MCB-project/src/robots/RobotControl.hpp) ·
  [Subsystems and commands](../../firmware/MCBV3/MCB-project/src/robots/infantry/InfantryControl.hpp) ·
  [Robot validation](../ROBOT_TESTS.md#consolidated-hardware-checks)
- **Controller budget.** The board services the scheduler on a 1 ms timer
  alongside IMU and CAN work. At 168 MHz on the STM32F407, that is a nominal
  168,000 cycles for the whole tick. Sentry's bounded numerical planner
  already requires worst-case DWT timing measurements. Engineer-specific
  compute headroom is unmeasured. Keeping IK on the Jetson lets the actuator
  loop run independently of solver latency.
  [Main loop](../../firmware/MCBV3/MCB-project/src/main.cpp) ·
  [Firmware timing](../../firmware/MCBV3/README.md#mcbv3-aiming-planner)
- **Existing split and bandwidth.** On sentry, ROS estimates localization,
  tracks targets, and sends navigation waypoints, position corrections and
  target state. The MCB owns the corresponding fast local control loops. UART
  carries pose, referee and debug data back to ROS. The link has no joint
  command or feedback message. At 115,200 baud with 8N1 framing the ceiling is
  11,520 bytes/s per direction. Even one 4-byte joint position per frame with
  the existing 9-byte framing overhead would exceed that ceiling at 1 kHz.
  [Sentry nodes](../../thornbots_pkg/README.md#nodes) ·
  [Wire message table](../../ros2_dji_serial_bridge/UART_PROTOCOL.md#message-types)

## Mechanism

In the local `engineer_description` export at `351faca`, these revolutes lie
on the tree path from `root` to the candidate tool mount
`wrist_manipulator_side__1_`.

| CAD joint | Parent → child | Local axis | CAD travel (rad) |
| --- | --- | --- | --- |
| `cylindrical_1_1` | `cylindrical_1` → `part_1` | +X | −1.66339 to 1.47821 |
| `revolute_2` | `bearing_1` → `bearing_2` | +X | −0.46568 to 1.10512 |
| `cylindrical_2_1` | `cylindrical_2` → `part_16` | ≈−X | −2.58598 to 0.904683 |

The same path crosses continuous `revolute_3` (local +Y) and both cylindrical
translation mates. The proximal mate has placeholder ±10,000 m travel, and the
distal mate has a placeholder lower bound. The export cuts the closed belt and
suspension loops and has no collision geometry. The `ode_yaw` joint and the
wheel and suspension mates are outside the tool path. Confirm the independently
driven axes, belt coupling, whether there is a separate lift, and the tool
contact frame. Use the reachable position and orientation components supported
by the confirmed mechanism.

## Interfaces for the split

1. **Description and ROS.** Integrate `engineer_description`, then identify the
   independent joints, dependent motions, chassis-relative arm base, tool frame
   and physical workspace limits. Add collision geometry before planning
   around the chassis or game pieces. `engineer_control` owns IK, trajectories
   and the arm goal interface. It consumes measured joint state and publishes
   bounded joint-space samples with an agreed cadence and validity interval.
   Verify forward kinematics, reachability, singularities and trajectory
   limits offline.
2. **Firmware.** Add dedicated engineer controls once the drive and arm
   hardware maps are confirmed. Convert encoders to calibrated joint
   coordinates and enforce homing, local position and rate limits, and
   feedback freshness. Interpolate valid samples locally at 1 kHz. Give the
   MCB ownership of the response to stale commands, lost feedback and faults.
   Validate the appropriate hold or disable behavior for gravity-loaded axes
   on hardware.
3. **UART, bridge and sim.** Add dedicated joint command and measured-state
   messages with a fixed joint order once the independent axes are known.
   Specify units (radians/metres), freshness and timing, homing and fault
   status, rejection behavior and supported rates. Budget for existing
   traffic and measure latency before choosing the sample cadence. Update the
   wire specification, MCBV3, `ros2_dji_serial_bridge` and the sim MCB emulator
   together. Exercise malformed frames, silence, restarts and recovery before
   connecting actuators.
   [Wire specification](../../ros2_dji_serial_bridge/UART_PROTOCOL.md) ·
   [MCB emulator](../../sim/README.md#mcb-emulator)

See the engineer entry in [physical robot validation](../ROBOT_TESTS.md#consolidated-hardware-checks)
for commissioning measurements.
