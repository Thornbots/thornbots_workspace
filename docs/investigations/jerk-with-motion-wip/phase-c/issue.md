The drift suite defaults to `real_time_factor:=0`, so a fast machine runs the sim as fast as it can. AMCL doesn't keep up with that, and trials fail because of the machine, not the code.

We ran `jerk_with_motion` on the same machine with the same build, recording a bag each time:

| | Uncapped (3.1–3.2x) | Capped at 2.2x |
| --- | --- | --- |
| Runs passed | 0 of 5 | 27 of 30 |
| AMCL lag on large shoves | up to 0.27 s | 7–14 ms |

The recorder was running in both, so it added some load to each. We haven't measured an uncapped run without it.

The three failures at 2.2x aren't pacing: AMCL was 8–9 ms behind in those. They're the large-shove problem in #201.

**Proposal:** cap the drift suite at 2x by default. `real_time_factor:=0` still removes the cap, and no test limit changes. The ekf suite stays uncapped.
