#!/usr/bin/env python3
"""Per shove: did rf2o keep the match, and how did EKF and AMCL recover? Args: jsonl files.

Error is estimate minus truth. 'lost' is the share of the shove missing from rf2o's pose.
'carry' is the map error just before the shove, 'along' its part pointing the way this
shove's own error will point (against the shove).
"""
import bisect
import json
import math
import os
import re
import statistics
import sys


def load(path):
    data = {}
    for line in open(path):
        row = json.loads(line)
        if row[0] not in ('clock', 'tilt'):
            data.setdefault(row[0], []).append(row[1:])
    return data


def trials(path):
    data = load(path)
    truth = data['/sim/raw_odom']
    ts = [r[0] for r in truth]

    def near(rows, stamps, t):
        return rows[max(bisect.bisect_right(stamps, t) - 1, 0)]

    def true_at(t):
        return truth[min(bisect.bisect_left(ts, t), len(truth) - 1)]

    index = {k: [r[0] for r in v] for k, v in data.items() if v[0][0] is not None}

    def err(topic, t):
        r = near(data[topic], index[topic], t)
        k = true_at(r[0])
        return r[2] - k[2], r[3] - k[3]

    def map_err(t):
        o = near(data['/localization/odom'], index['/localization/odom'], t)
        m = near(data['tf_map'], index['tf_map'], t)
        c, s = math.cos(m[4]), math.sin(m[4])
        k = true_at(o[0])
        return m[2] + c * o[2] - s * o[3] - k[2], m[3] + s * o[2] + c * o[3] - k[3]

    text = open(path[:-6] + '.console').read().split('trials passed --')[0]
    final = [float(x) for x in re.findall(r'after 1 s ([\d.]+) m', text)]
    shoves = [tuple(map(float, x)) for x in re.findall(r'\(dx, dy\) = \((\S+), (\S+)\)', text)]
    # The suite prints lines once live and once more on failure; keep the first 8.
    final, shoves = final[:8], shoves[:8]
    jumps = [(b[0], b[2] - a[2], b[3] - a[3]) for a, b in zip(truth, truth[1:]) if a[0] > truth[0][0] + 5
             and math.hypot(b[2] - a[2], b[3] - a[3]) > max(0.03, 8 * (b[0] - a[0]))]
    out, k = [], 0
    for n, ((dx, dy), e) in enumerate(zip(shoves, final), 1):
        size = math.hypot(dx, dy)
        hit = next((j for j in range(k, len(jumps))
                    if math.hypot(jumps[j][1] - dx, jumps[j][2] - dy) < 0.06), None)
        if hit is None:
            continue
        k = hit + 1
        t = jumps[hit][0]
        q = next((q for q in data['quality'] if q[0] >= t), None)
        b, a = err('/localization/scan_odom', t - 1e-6), err('/localization/scan_odom', q[0] + 0.005)
        lost = -((a[0] - b[0]) * dx + (a[1] - b[1]) * dy) / size ** 2
        carry = map_err(t - 0.005)
        amcl = [r for r in data['/amcl_pose'] if r[0] >= t]
        series = [math.hypot(*map_err(t + s)) for s in (0.3, 0.6, 1.0, 1.4, 1.8, 2.2)]
        ekf = [math.hypot(err('/localization/odom', t + s)[0] - err('/localization/odom', t - .005)[0],
                          err('/localization/odom', t + s)[1] - err('/localization/odom', t - .005)[1])
               for s in (0.3, 1.8)]
        updates = [(r[0] - t, math.hypot(r[2] - true_at(r[0])[2], r[3] - true_at(r[0])[3])) for r in amcl[:8]]
        limit = min(0.40, max(0.22, 0.7 * size))
        out.append({'run': os.path.basename(path)[:-6], 'trial': n, 'size': size, 'final': e, 'limit': limit,
                    'fail': e >= limit, 'lost': lost, 'q': q[2], 'speed': q[3], 'valid': q[4], 'inc': q[5],
                    'gap': q[0] - t, 'carry': math.hypot(*carry),
                    'along': -(carry[0] * dx + carry[1] * dy) / size,
                    'series': series, 'ekf': ekf, 'amcl': updates})
    return out


rows = [r for p in sys.argv[1:] for r in trials(p)]
for r in rows:
    if r['size'] > 0.45 or r['fail'] or r['lost'] > 0.5:
        print(f"{r['run']}.{r['trial']} {'FAIL' if r['fail'] else 'ok  '} shove {r['size']:.3f} "
              f"final {r['final']:.3f}/{r['limit']:.3f} lost {100 * r['lost']:3.0f}% {r['q']} speed {r['speed']} "
              f"valid {r['valid']} used {r['inc']} | carry {r['carry']:.2f} along {r['along']:+.2f} | map err "
              + ' '.join(f'{v:.2f}' for v in r['series']) + f" | EKF {r['ekf'][0]:.2f} {r['ekf'][1]:.2f} | AMCL "
              + ' '.join(f'{t:.1f}s:{v:.2f}' for t, v in r['amcl']))
print()
print('trials matched', len(rows), 'failed', sum(r['fail'] for r in rows))


def show(name, group):
    if group:
        print(f"{name}: {len(group)} trials, {sum(r['fail'] for r in group)} failed, median final "
              f"{statistics.median(r['final'] for r in group):.3f}, max {max(r['final'] for r in group):.3f}")


for lab, f in (('match lost', lambda r: r['lost'] > .5), ('match kept', lambda r: r['lost'] <= .5)):
    for lo, hi in ((0, .45), (.45, .53), (.53, 9)):
        show(f'{lab}, shove {lo}-{hi}', [r for r in rows if f(r) and lo <= r['size'] < hi])
after_loss = [b for a, b in zip(rows, rows[1:]) if a['run'] == b['run'] and b['trial'] == a['trial'] + 1 and a['lost'] > .5]
show('trial after a lost match', after_loss)
show('trial after a kept match', [b for a, b in zip(rows, rows[1:]) if a['run'] == b['run'] and a['lost'] <= .5])
json.dump(rows, open('/tmp/jerk_rows.json', 'w'))
