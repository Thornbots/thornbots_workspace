The drift suite defaults to `real_time_factor:=0`, so a fast machine runs the sim as fast as it can. That leaves AMCL little slack: errors grow, and with anything else using the machine, trials fail.

**Correction:** we first said uncapped runs fail on their own. They don't. Every uncapped failure in that version had a bag recorder running. The first table below is a new comparison without it.

`jerk_with_motion`, same machine and build, alternating, no recorder:

| | Uncapped (3.8–3.9x) | 2x cap |
| --- | --- | --- |
| Runs passed | 10 of 12 | 9 of 12 |
| Trials failed | 2 of 96 | 4 of 96 |
| Median error, shoves up to 0.53 m | 0.090 m | 0.040 m |

So the cap halves the typical error but doesn't make the test pass more often.

With a bag recorder running:

| | Uncapped (3.1–3.2x) | 2.2x cap |
| --- | --- | --- |
| Runs passed | 0 of 5 | 27 of 30 |
| AMCL lag on large shoves | up to 0.27 s | 7–14 ms |

The failures left at 2.2x are the large-shove problem in #201, not pacing: AMCL was 8–9 ms behind in those.

**Proposal:** cap the drift suite at 2x by default, so results depend less on the machine and what else it's doing. `real_time_factor:=0` still removes the cap, and no test limit changes. The ekf suite stays uncapped.
