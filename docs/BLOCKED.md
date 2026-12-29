# Blocked work

We want this work done, and **agents can pick it up.** AI safeguards stopped our coding agents partway last time.

**Agents:** take an item, do the parts marked *agent*, and update this page as you go. If a safeguard stops you, don't
work around it. Write down which step it stopped, then carry on with the other steps. The parts marked *person* need
someone at the robot.

Neither item blocks the release. Last updated 2026-12-29.

| Item | Status |
| --- | --- |
| [Shot speed](#shot-speed) | No code changed. The firmware still targets 22 m/s |
| [Shots land high](#shots-land-high) | Nothing checked or measured yet |

## Shot speed

**What we want:** the sentry always shoots at a constant 23 m/s. The MCB tunes itself to hold that speed from the
barrel's measurements. The Jetson isn't involved and doesn't need the data.

**What we know**
- At the last robot test, shots left at about 26 m/s with a 22 m/s target.
- That was before the shot speed fix in [MCBV3 #173](https://github.com/Thornbots/MCBV3/pull/173). We haven't measured it
  since.
- The barrel measures each shot's speed and tells the MCB. The firmware already uses that to
  [trim flywheel RPM](../firmware/MCBV3/README.md#muzzle-speed-trim) and correct the aim, so we don't need a separate
  chronograph.
- The trim can only raise RPM by 5%, and it starts over at each boot, so it doesn't act on the first shot. A 23 m/s
  target needs a higher starting RPM too.

**Still to do**
- *Person, before the new target goes on a robot:* the MUZZLE-speed check in [ROBOT_TESTS](ROBOT_TESTS.md). It needs
  every shot below 25 m/s. If the robot still shoots over its target, raising the target makes that worse.
- *Agent:* in the firmware, set the sentry's target to 23 m/s and raise its starting RPM to match. Check in tests that
  the trim settles at 23 m/s from above and below. This can start now.
- *Person:* repeat MUZZLE-speed at 23 m/s.

**Done when:** the MCB holds 23 m/s by itself, and MUZZLE-speed passes at that target.

## Shots land high

**What we want:** find out why the sentry's shots land above the plate, then fix it.

**What we saw** at the last robot test, from memory rather than measurements:

| Distance | Where shots landed |
| --- | --- |
| 0.3 m | On center |
| 1 m | At or above the top of the plate |
| 2 m | About half a plate above it |

**What we know**
- The miss grows with distance, like a fixed upward angle of about 3.5°. That's a guess, not a finding.
- Shot speed explains only about 1 cm of it at 2 m.
- The image size settings match the camera on `main` and `nightly`. We haven't checked for overrides in each robot's
  `/etc/thornbots/launch.env`.

**Still to do**
- *Agent:* check the aim math from the camera image to the pitch command.
- *Agent:* add a check to [ROBOT_TESTS](ROBOT_TESTS.md) for how high shots land at 1, 2 and 4 m.
- *Agent:* look for image size overrides in each robot's `/etc/thornbots/launch.env`.
- *Person:* measure the angle between the camera and the barrel. The robot model assumes they're parallel.
- *Person:* run the shot height check.
- *Agent:* fix the cause once we know it.

**Done when:** we know the cause, and shots land on center at 1, 2 and 4 m.
