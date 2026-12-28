# UNFINISHED: the two failed release jobs (paused 2026-12-28)

Working notes for run 52201889275. Not reviewed; no robot code is changed here.

## Leading suspect: `ROS_LOCALHOST_ONLY=1` in the jobs

The localization launch pins Fast DDS to UDP and sets
`ROS_AUTOMATIC_DISCOVERY_RANGE=SYSTEM_DEFAULT`. `ROS_LOCALHOST_ONLY=1` overrides
that and adds shared memory back. No robot launch or startup file found sets it;
`ros.yml` and `nightly_tests_inside.sh` do.

`jerk_with_motion` at nightly package heads, same machine, one slot per run:

| Setting | Runs passed | Trials passed | Real-time factor |
| --- | --- | --- | --- |
| `=1` (as the job) | 0 of 4 | 25 of 32 | 1.17-1.23 |
| unset | 4 of 4 | 32 of 32 | 1.10-1.14 |

Small sample, and each side ran as one block, not interleaved. Suggestive, not proof.
The mechanism is not shown yet.

## Known

- Earlier paired runs, all with `=1`: 74 of 480 trials failed (new 34/240, old 40/240).
  Failing errors were 0.23-1.41 m, so not only near misses.
- Full drift run 52206484886: 6 of 12 failed. Five include `jerk_with_motion`; two of
  those also had a localization startup failure (`odom_stuck`, `parked_push`). The sixth
  passed all scenarios, but `mmm` ignored SIGINT and SIGTERM at teardown (cause unknown).
- Shared-memory port errors appear in 2 of 190 saved stack startups: those two failures.
- In one passing run (setting unset) rf2o lost most valid beams for up to 0.4 s after some shoves
  and fell back to wheel odometry, which cannot see a shove. Not linked to a failure.
  `/clock` arrival gaps reached 0.31 s in the same run.
- `test_filter_base_diagnostics_timestamps` sends bad stamps once without waiting for
  discovery. Fix: robot_localization branch `fix/diagnostics-test-discovery`. It builds
  and passes style checks; the comparison under load and with the setting has NOT run.

## Not ruled out

rf2o fallback, AMCL update lag, EKF weighting, scorer timing. No failing trial has been traced.

## Next

1. Re-extract the saved recordings (`extract_local.py`, needs `mcap` and
   `mcap-ros2-support`), then run `analyze_cmp.py` and `analyze_trace.py` on failing trials
   for message gaps. The first extraction hit a script bug, now fixed but untested.
2. Interleave about 30 runs a side with and without the setting.
3. Run `diagtest.sh` (setting on/off, idle/loaded).
4. If confirmed, drop the setting from the release jobs, `ros.yml` and the nightly script,
   keeping isolation through the container network or domain ID.

`stage.sh`, `build*.sh`, `runs.sh`, `diagtest.sh` run the experiments; `analyze_*.py` read
results from `~/rjj`. `analyze_yaw.py` counts each trial twice (the console prints it twice).
