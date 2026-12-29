#!/usr/bin/env python3
"""Does the map estimate lag AMCL by transform_tolerance, and would less lag change a verdict?

Rebuilds each trial's scored error from the recording (map->nav_odom at the odometry stamp),
then again as if AMCL had post-dated its transform by less. AMCL never reads that transform,
so its own poses would not change. The robot drives on truth, so neither would its path.
"""
import bisect
import collections
import json
import math
import os
import statistics
import sys

TOL, TRY = 1.0, (1.0, 0.5, 0.3, 0.2)
rows = json.load(open('/tmp/jerk_rows.json'))
by = collections.defaultdict(list)
for r in rows:
    by[r['run']].append(r)
out = []
for path in sys.argv[1:]:
    run, d, clock = os.path.basename(path)[:-6], collections.defaultdict(list), []
    for line in open(path):
        r = json.loads(line)
        d[r[0]].append(r[1:])
    truth, odom, tf = d['/sim/raw_odom'], d['/localization/odom'], d['tf_map']
    ts, os_, tfs = [r[0] for r in truth], [r[0] for r in odom], [r[0] for r in tf]
    wall = [r[1] for r in truth]
    ahead = [t[0] - truth[min(bisect.bisect_left(wall, t[1]), len(truth) - 1)][0] for t in tf]
    scan = {round(r[0], 3): r[1] for r in d['scan']}
    lag = [(p[0], (p[1] - scan[round(p[0], 3)]) / 1e6) for p in d['/amcl_pose'] if round(p[0], 3) in scan]

    def err(t, cut):
        o = odom[max(bisect.bisect_right(os_, t) - 1, 0)]
        i = max(bisect.bisect_right(tfs, o[0] + cut) - 1, 0)
        m = tf[i]
        c, s = math.cos(m[4]), math.sin(m[4])
        k = truth[min(bisect.bisect_left(ts, o[0]), len(truth) - 1)]
        return math.hypot(m[2] + c * o[2] - s * o[3] - k[2], m[3] + s * o[2] + c * o[3] - k[3])

    # Scoring instants: the robot stands still for 1 s after arriving; take the shove, then the
    # moment 1.2 s after the last command that moved it.
    jumps = [(b[0], b[2] - a[2], b[3] - a[3]) for a, b in zip(truth, truth[1:])
             if math.hypot(b[2] - a[2], b[3] - a[3]) > max(0.03, 8 * (b[0] - a[0]))]
    for r in by[run]:
        r['t'] = r.get('t')
    k = 0
    for r in by[run]:
        hit = next(j for j in range(k, len(jumps)) if abs(math.hypot(*jumps[j][1:]) - r['size']) < 0.06)
        k = hit + 1
        t = jumps[hit][0]
        end = next((j[0] for j in jumps[hit + 1:]), None)
        # Best match of the recorded error to the logged one, 1.3-2.6 s after the shove.
        grid = [t + 1.3 + 0.01 * i for i in range(131) if end is None or t + 1.3 + 0.01 * i < end]
        when = min(grid, key=lambda x: (abs(err(x, 0.0) - r['final']) > 0.02, x)) if grid else None
        if when is None:
            continue
        l = [v for s, v in lag if t <= s < when]
        out.append({**r, 'after': when - t, 'rebuilt': err(when, 0.0), 'lost2': r['ekf'][0] > 0.5 * r['size'],
                    'cf': {c: err(when, TOL - c) for c in TRY}, 'lag': max(l, default=float('nan')),
                    'n': len(l), 'ahead': statistics.median(ahead)})
print('AMCL transform stamp ahead of sim time, median %.2f s' % statistics.median(r['ahead'] for r in out))
print('rebuilt minus logged score: median |%.3f|, max |%.3f| m over %d trials' % (
    statistics.median(abs(r['rebuilt'] - r['final']) for r in out), max(abs(r['rebuilt'] - r['final']) for r in out), len(out)))
print('scored %.2f s after the shove (median)' % statistics.median(r['after'] for r in out))
for name, g in (('match rejected', [r for r in out if r['lost2']]), ('match kept', [r for r in out if not r['lost2']])):
    print(f"\n{name}: {len(g)} trials, failed {sum(r['fail'] for r in g)}; shove {min(r['size'] for r in g):.2f}-{max(r['size'] for r in g):.2f} m")
    for c in TRY:
        v = [r['cf'][c] for r in g]
        print(f"  tolerance {c}: would fail {sum(e >= r['limit'] for e, r in zip(v, g))}, median {statistics.median(v):.3f}, max {max(v):.3f}")
print('\nrejected-match trials: verdict, shove, carried error, score by tolerance, AMCL max wall lag and updates before scoring')
for r in sorted((r for r in out if r['lost2']), key=lambda r: -r['final'] / r['limit']):
    print(f"{r['run']}.{r['trial']} {'FAIL' if r['fail'] else 'ok  '} {r['size']:.2f} carry {r['carry']:.2f} limit {r['limit']:.2f} "
          + ' '.join(f"{r['cf'][c]:.2f}" for c in TRY) + f" lag {r['lag']:.0f} ms n={r['n']} {r['q']}")
prev = {(r['run'], r['trial']): r for r in out}
for name, want in (('after a rejected match', True), ('after a kept match', False)):
    g = [r for r in out if (p := prev.get((r['run'], r['trial'] - 1))) and p['lost2'] == want]
    print(f"{name}: {len(g)} trials, carried error median {statistics.median(r['carry'] for r in g):.3f} max {max(r['carry'] for r in g):.3f}, "
          f"failed {sum(r['fail'] for r in g)}, median score {statistics.median(r['final'] for r in g):.3f}")
