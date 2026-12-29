Sets `max_good_speed: 12.0`, so rf2o keeps a scan match between 6 and 12 m/s if every other check grades it good. For Thornbots/sim#201.

**Merge order:** Thornbots/rf2o_laser_odometry#39 first, then this. Without that one, the setting does nothing. The robot uses this config too, and this isn't tested on a robot.

**Replay.** We ran recorded scans through rf2o and listed every match between 6 and 12 m/s:

| Source | Scans | Fast matches | Right? | Raise `max_speed` to 12 | Good matches only |
| --- | --- | --- | --- | --- | --- |
| 30 `jerk_with_motion` runs | 13,637 | 34 | all, within 0.025 m | keeps 34 | keeps 33 |
| 4 `odom_stuck` runs | 2,248 | 0 | – | – | – |
| 4 `scan_degraded` runs | 2,134 | 0 | – | – | – |
| 18 real robot runs | 42,705 | 1 | **no** | **keeps it** | rejects it |

The wrong one was a parked robot reading 6.6 m/s, because two scans were stamped under 1 ms apart. It graded degraded, and keeping it would move the position 1–2 mm. 23,979 of the robot scans use an older beam layout that rf2o now refuses, so we resampled them; the wrong match is one of those.

**Closed loop,** in sim, alternating, at 2.2x real time, with no reruns:

| | 6 m/s limit | Good matches up to 12 m/s |
| --- | --- | --- |
| `jerk_with_motion` runs passed | 25 of 30 | 30 of 30 |
| Trials failed | 6 of 240 | 0 of 240 |
| Shoves over 0.53 m that failed | 5 of 20 | 0 of 17 |
| Median error, shoves over 0.53 m | 0.279 m | 0.090 m |
| Full drift suite | 6 of 6 | 6 of 6 |
| ekf | 3 of 3 | 3 of 3 |
| ekf mean error (before driving / gained while driving) | 0.064 m (0.056 / 0.017) | 0.046 m (0.041 / 0.014) |
| Reboot while driving | 3 of 3 | 3 of 3 |

- **The run count alone is borderline:** 25 against 30 gives p = 0.052.
- **The margin is thin on some shoves.** The closest trial was a 0.66 m shove that ended 0.376 m off, against a 0.400 m limit. Two others over 0.53 m ended about 0.3 m off. rf2o may have graded those shoves degraded and rejected them, but we didn't record grades in these runs.
- **No other drift scenario changed measurably.** The biggest increase in mean error was 0.010 m, in `drift_correction` (p = 0.16).
- **ekf also fails at random** (Thornbots/sim#211), so 3 runs a side can't show a small difference. This one is within chance (p = 0.5).

**Tests:** the runs above used this setting. The commit also rewords one comment and adds a README note. `drift_correction` runs at 0.15 slip inside the full drift suite, so that check is covered.
