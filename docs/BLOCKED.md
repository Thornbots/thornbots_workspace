# Blocked work

Software work that Claude Opus 5.6's safeguards stopped partway, we think by mistake. **It's all agent work.**

If a safeguard stops you, don't work around it. Note the step here and carry on with the rest. Robot checks are in
[ROBOT_TESTS](ROBOT_TESTS.md).

No item blocks the release. Last updated 2026-12-30.

| Item | Status |
| --- | --- |
| [Shot speed](#shot-speed) | Merged: nightly firmware targets 23 m/s ([MCBV3 #195](https://github.com/Thornbots/MCBV3/pull/195), [sim #216](https://github.com/Thornbots/sim/pull/216)). Needs the robot check |
| [Shots land high](#shots-land-high) | Merged fix for one cause, about 1° of a roughly 3.5° miss. The rest needs measured shots |
| [Docs cleanup](#docs-cleanup) | Two parts stopped before any file changed. The rest continues |

## Shot speed

**What we want:** the sentry always shoots at a constant 23 m/s. The MCB tunes itself to hold that speed from the
barrel's measurements. The Jetson isn't involved and doesn't need the data.

**Merged in [MCBV3 #195](https://github.com/Thornbots/MCBV3/pull/195):** the
[trim](../firmware/MCBV3/README.md#muzzle-speed-trim) targets 23 m/s and the starting RPM is 5310, scaled from one
measurement (26 m/s at 6000 RPM). Tests show the trim settling at 23 m/s from above and below. The trim's 5% ceiling
is about 24.2 m/s.

**Still to do:** pass [muzzle speed](ROBOT_TESTS.md) on the robot before any match on this firmware.

## Shots land high

**What we want:** find out why the sentry's shots land above the plate, then fix it.

**What we saw** at the last robot test, from memory rather than measurements:

| Distance | Where shots landed |
| --- | --- |
| 0.3 m | On center |
| 1 m | At or above the top of the plate |
| 2 m | About half a plate above it |

Phone videos from 2026-12-29 show the same: most balls cross at or above the top edge of the plates. In one of
them, a registered hit turns all the target's lights off for about 0.2 s, which makes hits countable from the video.
The videos have no measured distances, so they can't size the miss.

**What we know**
- The miss grows with distance, like a fixed upward angle of about 3.5°. That's a guess, not a finding.
- Shot speed explains only about 1 cm of it at 2 m.
- **About 1° found:** the pitch bias was fitted while the head sagged about 1° below its setpoint. The 2026-12-26
  sentry pitch gains removed the sag but kept the bias. [MCBV3 #195](https://github.com/Thornbots/MCBV3/pull/195),
  merged, subtracts it (0.042 to 0.024 rad). This is calculated, not refit.
- No error found in the aim math from the camera image to the pitch command.
- The robot model assumes the camera and barrel are parallel.
- The image size settings match the camera on `main` and `nightly`. We haven't checked for overrides in each robot's
  `/etc/thornbots/launch.env`: `ts-nano-sentry` was unreachable on 2026-12-29.

**Still to do**
- Look for image size overrides in each robot's `launch.env`.
- Measure impact heights at two or more known distances ([shot height](ROBOT_TESTS.md)), then refit the bias.

**Done when:** we know the cause and the fix is in.

## Docs cleanup

**What we want:** almost no code comments, and each fact in one place, with fewer places than before.

**Stopped on 2026-12-30, before any file changed:**
- **sim:** rewrite [its README](../sim/README.md) as the only prose home for sim, then remove `sim/docs/`, sim's
  changelog, `E2E_PLAN.md` and `E2E_LOCKSTEP_PLAN.md`. The agent read them all and found no report that has to stay
  as its own file.
- **Workspace:** merge the Docker skill's two files, shorten [CI.md](CI.md), retire finished investigations, and trim
  comments in `scripts/` and `.github/`.

**Done when:** both parts are in, and no link points at a removed file.
