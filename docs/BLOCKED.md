# Blocked work

Software work that Claude Opus 5.6's safeguards stopped partway, we think by mistake. **It's all agent work.**

If a safeguard stops you, don't work around it. Note the step here and carry on with the rest. Robot checks are in
[ROBOT_TESTS](ROBOT_TESTS.md).

Neither item blocks the release. Last updated 2026-12-30. **What's left needs the sentry:** no agent work remains.

| Item | Status |
| --- | --- |
| [Shot speed](#shot-speed) | Merged: nightly firmware targets 23 m/s ([MCBV3 #195](https://github.com/Thornbots/MCBV3/pull/195), [sim #216](https://github.com/Thornbots/sim/pull/216), [MCBV3 #197](https://github.com/Thornbots/MCBV3/pull/197)). Needs the robot check |
| [Shots land high](#shots-land-high) | Merged fix for one cause, about 1° of a roughly 3.5° miss. The rest needs measured shots |

## Shot speed

**What we want:** the sentry always shoots at a constant 23 m/s. The MCB tunes itself to hold that speed from the
barrel's measurements. The Jetson isn't involved and doesn't need the data.

**Merged in [MCBV3 #195](https://github.com/Thornbots/MCBV3/pull/195):** the
[trim](../firmware/MCBV3/README.md#muzzle-speed-trim) targets 23 m/s and the starting RPM is 5310, scaled from one
measurement (26 m/s at 6000 RPM). Tests show the trim settling at 23 m/s from above and below. The trim caps RPM, not
speed: its 5% ceiling is about 24.2 m/s only if speed scales with RPM as in that measurement. The first shot after
boot is untrimmed, and the trim reacts only after a shot, so nothing in firmware keeps a shot below 25 m/s.
[MCBV3 #197](https://github.com/Thornbots/MCBV3/pull/197) adds a test that the planner aims with the speed and bias the
sentry shoots with.

**Still to do:** pass [muzzle speed](ROBOT_TESTS.md) on the robot before any match on this firmware.

## Shots land high

**What we want:** find out why the sentry's shots land above the plate, then fix it.

**What we saw** at the last robot test, from memory rather than measurements:

| Distance | Where shots landed |
| --- | --- |
| 0.3 m | On center |
| 1 m | At or above the top of the plate |
| 2 m | About half a plate above it |

Phone videos from 2026-12-29 show the same: most balls cross at or above the top edge of the plates. A registered hit
turns the hit plate's lights off for about 0.2 s; in one video the whole robot's lights go off. Counting hits from
the videos by those blinks and by where the v3 YOLO model loses a plate finds most known hits, but a plate turning
edge-on looks the same, so a person still has to confirm each one. The videos have no measured distances, so they
can't size the miss.

**What we know**
- The miss grows with distance, like a fixed upward angle of about 3.5°. That's a guess, not a finding.
- Shot speed explains only about 1 cm of it at 2 m.
- **About 1° found:** the pitch bias was fitted while the head sagged about 1° below its setpoint. The 2026-12-26
  sentry pitch gains removed the sag but kept the bias. [MCBV3 #195](https://github.com/Thornbots/MCBV3/pull/195),
  merged, subtracts it (0.042 to 0.024 rad). This is calculated, not refit.
- No error found in the aim math from the camera image to the pitch command.
- The robot model assumes the camera and barrel are parallel.
- The image size settings match the camera on `main` and `nightly`. We haven't checked for overrides in each robot's
  `/etc/thornbots/launch.env`: the sentry, standard and hero were all unreachable on 2026-12-29 and 2026-12-30.

**Still to do**
- Look for image size overrides in each robot's `launch.env`.
- Measure impact heights at two or more known distances ([shot height](ROBOT_TESTS.md)), then refit the bias.

**Done when:** we know the cause and the fix is in.
