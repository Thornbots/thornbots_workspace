"""Per trial: did the robot lean, and did the trial fail? Args: jsonl files."""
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
            if row[0] in ('/sim/raw_odom', 'tilt'):
                data.setdefault(row[0], []).append(row[1:])
    truth, tilt = data['/sim/raw_odom'], data['tilt']
    stamps = [r[0] for r in truth]
    text = open(path[:-6] + '.console').read().split('trials passed --')[0]
    final = [float(x) for x in re.findall(r'after 1 s ([\d.]+) m', text)]
    sizes = [math.hypot(float(a), float(b)) for a, b in re.findall(r'\(dx, dy\) = \((\S+), (\S+)\)', text)]
    jumps = [i for i in range(1, len(truth)) if truth[i][0] > stamps[0] + 5 and
             math.dist(truth[i][2:4], truth[i - 1][2:4]) > max(0.05, 8 * (truth[i][0] - truth[i - 1][0]))]
    k = 0
    for number, (size, err) in enumerate(zip(sizes, final), 1):
        match = [n for n in range(k, len(jumps)) if abs(
            math.dist(truth[jumps[n]][2:4], truth[jumps[n] - 1][2:4]) - size) < 0.05]
        if not match:
            continue
        k = match[0] + 1
        i = jumps[match[0]]
        j = bisect.bisect_left(stamps, stamps[i] + 1.6)

        def lean(n):
            return math.degrees(math.hypot(tilt[n][3], tilt[n][4]))
        span = range(i, min(j, len(tilt)))
        worst = max(span, key=lean)
        ROWS.append((os.path.basename(path)[:-6], number, lean(i - 1), lean(worst), truth[worst][2],
                     truth[worst][3], max(tilt[n][2] for n in span), err, err >= min(.4, max(.22, .7 * size))))
for r in ROWS:
    print('%-10s trial %d lean before %4.1f, worst %4.1f deg at (%.2f, %.2f), top z %.2f, error %.3f %s' % (
        *r[:8], 'FAIL' if r[8] else ''))
for name, group in (('leaned > 5 deg', [r for r in ROWS if r[3] > 5]), ('level', [r for r in ROWS if r[3] <= 5])):
    print(name, len(group), 'failed', sum(r[8] for r in group),
          'median error %.3f' % statistics.median(r[7] for r in group) if group else '')
