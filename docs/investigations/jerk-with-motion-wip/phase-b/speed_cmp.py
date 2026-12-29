#!/usr/bin/env python3
"""Replays of rf2o at max_speed 6 and 12 against truth. speed_cmp.py BAGGED_DIR SPEED_DIR."""
import bisect
import collections
import glob
import json
import math
import os
import statistics
import sys

bag, sp = sys.argv[1:3]
rows = json.load(open('/tmp/jerk_rows.json'))
ctrl, table = [], []
drive = collections.defaultdict(list)


def load(path, names):
    d = collections.defaultdict(list)
    for line in open(path):
        r = json.loads(line)
        if r[0] in names:
            d[r[0]].append(r[1:])
    return d


for f in sorted(glob.glob(f'{bag}/*.jsonl'), key=lambda p: int(os.path.basename(p)[:-6])):
    run = os.path.basename(f)[:-6]
    live = load(f, ('/sim/raw_odom', '/scan_odom', 'quality'))
    truth = live['/sim/raw_odom']
    ts = [r[0] for r in truth]
    at = lambda t: truth[min(bisect.bisect_left(ts, t), len(truth) - 1)]
    jumps = [(b[0], b[2] - a[2], b[3] - a[3]) for a, b in zip(truth, truth[1:])
             if a[0] > ts[0] + 5 and math.hypot(b[2] - a[2], b[3] - a[3]) > max(0.03, 8 * (b[0] - a[0]))]
    out = {}
    for v in (6, 12):
        p = f'{sp}/{run}-{v}.jsonl'
        out[v] = load(p, ('/scan_odom', 'quality')) if os.path.exists(p) else None
    if not out[6] or not out[12] or not out[6]['/scan_odom']:
        print(run, 'missing replay')
        continue
    ref = {round(r[0], 4): r for r in live['/scan_odom']}
    # Control: per-scan increments of the 6 m/s replay against the live run (starts differ).
    def inc(rs):
        rs = {round(r[0], 4): r for r in rs}
        k = sorted(rs)
        return {b: (rs[b][2] - rs[a][2], rs[b][3] - rs[a][3]) for a, b in zip(k, k[1:]) if b - a < 0.1}
    a, b = inc(live['/scan_odom']), inc(out[6]['/scan_odom'])
    ctrl += [math.dist(a[k], b[k]) for k in a.keys() & b.keys()]
    k = 0
    for r in (r for r in rows if r['run'] == run):
        # In order, as the suite fired them: two shoves can be the same size.
        hit = next(j for j in range(k, len(jumps)) if abs(math.hypot(*jumps[j][1:]) - r['size']) < 0.06)
        k, t = hit + 1, jumps[hit][0]
        if r['size'] <= 0.3:
            continue
        row = {'run': run, 'trial': r['trial'], 'size': r['size'], 'fail': r['fail']}
        for v in (6, 12):
            o = out[v]['/scan_odom']
            os_ = [x[0] for x in o]
            i, j = bisect.bisect_left(os_, t - 0.02) - 1, bisect.bisect_left(os_, t + 0.2)
            if i < 0 or j >= len(o):
                row[v] = None
                continue
            e = [(o[n][2] - at(o[n][0])[2], o[n][3] - at(o[n][0])[3]) for n in (i, j)]
            row[v] = math.dist(*e)
            row[f'q{v}'] = [(q[2], q[3]) for q in out[v]['quality'] if t - 0.02 <= q[0] < t + 0.2]
        table.append(row)
    for v in (6, 12):
        o = out[v]['/scan_odom']
        for p, q in zip(o, o[1:]):
            if not any(p[0] < j[0] <= q[0] + 0.01 for j in jumps):
                drive[v].append(math.dist((q[2] - p[2], q[3] - p[3]), (at(q[0])[2] - at(p[0])[2], at(q[0])[3] - at(p[0])[3])))
ctrl.sort()
print(f'control, 6 m/s replay against live: {len(ctrl)} increments, median {statistics.median(ctrl) * 1000:.2f} mm, '
      f'p99 {ctrl[int(.99 * len(ctrl))] * 1000:.1f} mm, max {ctrl[-1] * 1000:.0f} mm')
for v in (6, 12):
    d = sorted(drive[v])
    print(f'max_speed {v}: {len(d)} scans without a shove, increment error median {statistics.median(d) * 1000:.2f} mm, max {d[-1] * 1000:.0f} mm')
print('\nshoves over 0.3 m: rf2o pose error added across the shove, m')
for lo, hi in ((.3, .45), (.45, .53), (.53, 9)):
    g = [r for r in table if lo <= r['size'] < hi and r[6] is not None and r[12] is not None]
    if g:
        print(f'  {lo}-{hi}: {len(g)} shoves; error over half the shove at 6: {sum(r[6] > r["size"] / 2 for r in g)}, at 12: '
              f'{sum(r[12] > r["size"] / 2 for r in g)}; max at 12: {max(r[12] for r in g):.3f}')
for r in sorted(table, key=lambda r: -r['size']):
    if r['fail'] or (r[6] or 0) > r['size'] / 2 or (r[12] or 0) > 0.05:
        print(f"  {r['run']}.{r['trial']} {'FAILED' if r['fail'] else 'passed'} live, shove {r['size']:.2f}: at 6 {r[6]:.3f} at 12 {r[12]:.3f}  {r.get('q12')}")
