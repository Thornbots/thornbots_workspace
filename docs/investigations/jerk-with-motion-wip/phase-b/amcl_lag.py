"""AMCL's wall-clock lag behind the scan it used, per 1 s of sim time. Args: jsonl files."""
import json, os, statistics, sys
for p in sys.argv[1:]:
    scan, pose, clk = {}, [], []
    for l in open(p):
        r = json.loads(l)
        if r[0] == 'scan': scan[round(r[1], 3)] = r[2]
        elif r[0] == '/amcl_pose': pose.append(r[1:3])
        elif r[0] == '/sim/raw_odom': clk.append(r[1:3])
    lag = [(t, (w - scan[round(t, 3)]) / 1e6) for t, w in pose if round(t, 3) in scan]
    v = sorted(x for _, x in lag)
    mid = [c for c in clk if c[0] > clk[0][0] + 20] or clk
    rtf = (mid[-1][0] - mid[0][0]) / ((mid[-1][1] - mid[0][1]) / 1e9)
    print(f"{os.path.basename(p)} rtf {rtf:.2f} poses {len(pose)} last {clk[-1][0] - pose[-1][0]:.1f} s before end, "
          f"lag ms median {statistics.median(v):.0f} p90 {v[int(.9 * len(v))]:.0f} max {v[-1]:.0f}")
