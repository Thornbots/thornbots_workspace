"""Per shove: did rf2o measure it, and what did the scan look like? Args: jsonl files."""
import bisect
import json
import math
import os
import re
import statistics
import sys

ROWS = []
for path in sys.argv[1:]:
    data = {}
    with open(path) as handle:
        for line in handle:
            row = json.loads(line)
            data.setdefault(row[0], []).append(row[1:])
    truth = data['/sim/raw_odom']
    stamps = [r[0] for r in truth]

    def error(rows, t):
        """Estimate minus truth at the newest sample stamped at or before t."""
        r = rows[max(bisect.bisect_right([x[0] for x in rows], t) - 1, 0)]
        k = min(bisect.bisect_left(stamps, r[0]), len(truth) - 1)
        return r[2] - truth[k][2], r[3] - truth[k][3]

    text = open(path[:-6] + '.console').read()
    head = text.split('trials passed --')[0]
    final = [float(x) for x in re.findall(r'after 1 s ([\d.]+) m', head)]
    shoves = [tuple(map(float, x)) for x in re.findall(r'\(dx, dy\) = \((\S+), (\S+)\)', head)]
    jumps = [b[0] for a, b in zip(truth, truth[1:]) if a[0] > truth[0][0] + 5
             and math.hypot(b[2] - a[2], b[3] - a[3]) > max(0.05, 8 * (b[0] - a[0]))]
    # A shove under the detection step leaves the lists unequal: match on size and order.
    k = 0
    for (dx, dy), err in zip(shoves, final):
        size = math.hypot(dx, dy)
        k0 = k
        while k < len(jumps):
            i = bisect.bisect_left(stamps, jumps[k])
            seen = math.hypot(truth[i][2] - truth[i - 1][2], truth[i][3] - truth[i - 1][3])
            if abs(seen - size) < 0.05:
                break
            k += 1
        if k == len(jumps):
            k = k0
            continue
        t = jumps[k]
        k += 1
        before = error(data['/localization/scan_odom'], t - 1e-6)
        after = error(data['/localization/scan_odom'], t + 0.095)
        change = (after[0] - before[0], after[1] - before[1])
        lost = -(change[0] * dx + change[1] * dy) / size ** 2
        grade = [q for q in data['quality'] if t <= q[0] < t + 0.0901][:1]
        limit = min(0.4, max(0.22, 0.7 * size))
        ROWS.append((os.path.basename(path)[:-6], size, lost, math.hypot(*before), err, limit,
                     grade[0][2] if grade else '?', grade[0][3] if grade else '?'))
for r in ROWS:
    print('%-10s shove %.3f lost %3.0f%% rf2o error before %.2f final %.3f/%.3f %s %s speed %s' % (
        r[0], r[1], 100 * r[2], *r[3:6], 'FAIL' if r[4] >= r[5] else 'ok  ', r[6], r[7]))
for name, group in (('lost', [r for r in ROWS if r[2] > .5]), ('measured', [r for r in ROWS if r[2] <= .5])):
    if group:
        print(name, len(group), 'failed', sum(r[4] >= r[5] for r in group),
              'median final error %.3f' % statistics.median(r[4] for r in group))
