# UNFINISHED: `jerk_with_motion` misses its limit

Not reviewed and not for merging. No robot code, limits or test code change here.
Workspace nightly `cc4eed96`, sim `a08bfdf`, sentry_localization `1f00cb1`, rf2o `e201142`.

## Finding

The robot drives into the Central Wall and leans on it. In failing trials it is usually
tilted 6-29 degrees at x = 0.26-0.45 m. The wall face is x = 0.085 m, and the loop's -x
corners (x = 0.55 m) leave the chassis about 0.15 m. The tilted lidar loses most returns,
so rf2o and AMCL match bad scans.

| Trial (8 runs, 60 of 64 trials matched) | Failed | Median error |
| --- | --- | --- |
| Leaned more than 5 degrees after the shove | 6 of 18 | 0.204 m |
| Stayed level | 1 of 42 | 0.070 m |

The one level failure directly followed two leaning failures. This is a correlation from eight runs:
no change that keeps the robot off the wall has been tested, and why it overshoots the
corner is not known.

**Second problem:** rf2o can drop the scan match spanning a shove. It rejects anything over
`max_speed` 6 m/s, about 0.53 m per 0.089 s scan, or with under 25% valid beams. It then
follows wheel odometry, which cannot see the shove, so the whole shove stays in
`nav_odom` until AMCL corrects it. That happened in 3 of 60 trials (shoves of 0.48, 0.59
and 0.51 m; one failed). In 480 earlier trials, shoves over 0.53 m failed 17 of 37,
smaller ones 57 of 443. A teleport within one physics step may itself be unrealistic.

## Failure rate

480 trials in 60 runs: 74 trials failed (15%), 21 runs passed. Errors in failing trials
were 0.23-1.41 m. The older nightly was no better (40 of 240 against 34 of 240).

## `ROS_LOCALHOST_ONLY=1`

Runs with it failed 4 of 4 and runs without it passed 4 of 4, but the shoves are random,
the sides were not interleaved, and message delays and gaps look the same on both. Not shown
to matter for this failure. It does re-enable the shared memory transport that the
localization launch turns off; 2 of 190 stack startups logged shared-memory port errors,
and those two failed to start.

## Next experiment

1. Record chassis tilt and wall contact in the suite, and plot the approach to the -x corners
   to see why the robot passes x = 0.55 m.
2. Keep the robot off the wall by fixing that overshoot or moving the loop, without
   changing the limit, trial count or shove sizes. Run about 30 runs a side, interleaved.
3. If level trials still fail, look at rf2o's handling of the scan that spans a shove.

## Files

`recordings/`: per-run traces (`/clock` removed) and trial lines; `diag-*` had
`ROS_LOCALHOST_ONLY=1`, `diagoff-*` did not. Unpack with `gunzip -k recordings/*.gz`, then:

    python3 analyze_tilt.py recordings/*.jsonl
    python3 analyze_loss.py recordings/*.jsonl

`analyze_trace.py` prints one run in detail. The other `analyze_*.py` read raw results
under `$JERK_RESULTS`; `analyze_yaw.py` counts each trial twice. `stage.sh`, `build.sh` and
`runs.sh` rebuild and record runs in the ROS container, with `/out` mounted for these
scripts and results. `extract.py` and `extract_local.py` flatten a bag. `diagtest.sh` and
`build-diag.sh` belong to robot_localization PR 4.
