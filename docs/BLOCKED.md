# Blocked work

Work we want done that Claude Opus 5.6's safeguards stopped partway, we think by mistake. **Agents can pick it up.**

If a safeguard stops you, don't work around it. Note the step here and carry on with the rest. Robot checks are in
[ROBOT_TESTS](ROBOT_TESTS.md).

Neither item blocks the release. Last updated 2026-12-29.

| Item | Status |
| --- | --- |
| [Shot speed](#shot-speed) | No code changed. The firmware still targets 22 m/s |
| [Shots land high](#shots-land-high) | Nothing checked yet |

## Shot speed

**What we want:** the sentry always shoots at a constant 23 m/s. The MCB tunes itself to hold that speed from the
barrel's measurements. The Jetson isn't involved and doesn't need the data.

**What we know**
- The barrel measures each shot's speed and tells the MCB. The firmware already uses that to
  [trim flywheel RPM](../firmware/MCBV3/README.md#muzzle-speed-trim) and correct the aim.
- The trim can only raise RPM by 5%, and it starts over at each boot, so it doesn't act on the first shot. A 23 m/s
  target needs a higher starting RPM too.

**Still to do**
- Set the sentry's target to 23 m/s and raise its starting RPM to match.
- Test that the trim settles at 23 m/s from above and below.

**Done when:** the firmware targets 23 m/s and the tests pass.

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
- The robot model assumes the camera and barrel are parallel.
- The image size settings match the camera on `main` and `nightly`. We haven't checked for overrides in each robot's
  `/etc/thornbots/launch.env`.

**Still to do**
- Check the aim math from the camera image to the pitch command.
- Look for image size overrides in each robot's `launch.env`.
- Fix the cause.

**Done when:** we know the cause and the fix is in.
