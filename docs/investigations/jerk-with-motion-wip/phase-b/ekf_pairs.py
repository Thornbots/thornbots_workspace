#!/usr/bin/env python3
"""Paired ekf comparison, fixed before runs 4-13: ekf_pairs.py OUT FIRST LAST.

Primary: old/new difference in mean fused error (pair = run number, exact sign-flip p) and
passes a side. Secondary: error before driving; error gained while driving (mean distance of
the error vector from its pre-drive value); rf2o's starting pose; restart-rule count.
"""
import glob
import itertools
import math
import re
import sys

out, first, last = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
NUM = r'(-?[\d.]+(?:e-?\d+)?)'
P = r'\(' + NUM + r', ?' + NUM + r'\)'


def run(side, n):
    text = open(f'{out}/ekf-{side}-{n}.console').read()
    logs = ''.join(open(f, errors='replace').read()
                   for f in glob.glob(f'{out}/ekf-{side}-{n}/localization-logs/*.log'))
    a = [float(v) for v in re.search(rf'initial truth={P}\s+odom={P}\s+ekf={P}', text).groups()]
    start = (a[4] - a[0], a[5] - a[1])
    drive = []
    for row in re.findall(rf't=.*truth={P}\s+odom={P}\s+ekf={P}', text):
        b = [float(v) for v in row]
        drive.append(math.dist((b[4] - b[0], b[5] - b[1]), start))
    seed = re.search(rf'Initialized at scan [\d.]+: x={NUM} y={NUM}', logs)
    return {
        'fused': float(re.search(r'ekf fused\s+vs truth: mean=([\d.]+)', text)[1]),
        'raw': float(re.search(r'raw /odom\s+vs truth: mean=([\d.]+)', text)[1]),
        'pre': math.hypot(*start), 'gain': sum(drive) / len(drive),
        'seed': tuple(map(float, seed.groups())) if seed else None,
        'rule': logs.count('not motion; continuing'),
        'ok': '[  PASSED  ] 1 test' in text}


def sign_flip(d):
    total = abs(sum(d))
    hits = sum(abs(sum(s * v for s, v in zip(signs, d))) >= total - 1e-12
               for signs in itertools.product((1, -1), repeat=len(d)))
    return hits / 2 ** len(d)


rows = {s: [run(s, n) for n in range(first, last + 1)] for s in ('old', 'new')}
print('run side pass fused raw pre-drive gained rule rf2o-start')
for i in range(last - first + 1):
    for s in rows:
        r = rows[s][i]
        print(first + i, s, 'PASS' if r['ok'] else 'FAIL', *(f"{r[k]:.4f}" for k in
              ('fused', 'raw', 'pre', 'gain')), r['rule'], r['seed'])
for key in ('fused', 'pre', 'gain'):
    d = [n[key] - o[key] for o, n in zip(rows['old'], rows['new'])]
    print(f'{key}: old {sum(r[key] for r in rows["old"]) / len(d):.4f} '
          f'new {sum(r[key] for r in rows["new"]) / len(d):.4f} '
          f'mean new-old {sum(d) / len(d):+.4f} m, sign-flip p={sign_flip(d):.3f}')
print('passes: ' + ', '.join(f"{s} {sum(r['ok'] for r in v)}/{len(v)}" for s, v in rows.items()))
