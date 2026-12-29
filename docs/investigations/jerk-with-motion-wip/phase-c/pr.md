Caps the drift suite's sim at 2x real time by default, so its results depend less on how fast the machine is and what else it's doing. For #212.

- `real_time_factor:=0` removes the cap, and any other value still works.
- The ekf suite stays uncapped.
- No test limit changes.

**The cap improves accuracy, not the pass rate.** `jerk_with_motion`, same machine and build, alternating, no recorder:

| | Uncapped (3.8–3.9x) | 2x cap |
| --- | --- | --- |
| Runs passed | 10 of 12 | 9 of 12 |
| Trials failed | 2 of 96 | 4 of 96 |
| Median error, shoves up to 0.53 m | 0.090 m | 0.040 m |

The error difference holds run by run (p = 0.00002). With a bag recorder on the same machine, uncapped runs passed 0 of 5; at 2.2x they passed 27 of 30.

**The cap holds.** With no speed argument, three `jerk_with_motion` runs ran at 1.96–1.97x and passed. One full drift suite ran at 1.98x and failed one trial: a 0.82 m shove, 0.459 m off against a 0.400 m limit. That's the large-shove problem in #201.

**The cost is time.** On that machine the sim runs at about half its uncapped speed.

**Tests:** `test_localization_launch_args.py` has 12 new cases (default, override and ekf, for both the suite and a stack started by hand), all passing with the style checks. The full sim package suite passes on 0ed3c33: 512 tests, 0 failures, 64 skipped. The drift runs above used b8b1fda; the commit after it only changes the changelog, README and a launch-file comment.
