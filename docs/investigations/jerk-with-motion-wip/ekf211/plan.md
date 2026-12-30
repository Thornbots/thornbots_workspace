# sim#211 plan, fixed before any comparison run

Old: nightly plus the noise seed. New: old plus no drift while parked. Same packages otherwise, same seed list on both
sides, alternating which goes first. No reruns, no limit or scoring change. Each comparison stays on one machine.

1. ekf, default settings (uncapped), seeds 1-30 a side.
   Pass: 30 of 30 on the new side, AND new-side mean start offset (before driving) at most 0.015 m.
   0.015 m = 0.007 (most a parked robot's /odom moved in 10 s, 18 recordings) + 0.008 (mean gap between rf2o's first
   pose and the EKF at the first sample in 32 earlier runs, which this change doesn't touch).
   30 clean runs rule out a failure rate over 9.5% at 95% confidence.
2. Injected faults, seeds 101-110 a side for each size. Detected = the EKF assertion fails.
   - scan position offset: 0.05, 0.10, 0.15, 0.20, 0.30 m
   - lidar turned on its mount: 3, 5, 8, 12 deg
   - no lidar correction, wheel slip 0.05, 0.10, 0.20
   Pass: every fault size the old side catches 10 of 10, the new side also catches 10 of 10. Any miss: stop, report.
3. noise_correction, seeds 1-6 a side: pass counts, truth error, correction size.
4. One full drift suite a side, reboot_while_driving 3 a side, sim package tests on the new side.
A run that dies for another reason (no EKF verdict) is reported as an infrastructure failure, not as a pass or detection.
