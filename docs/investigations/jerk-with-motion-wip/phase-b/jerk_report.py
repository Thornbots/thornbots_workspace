#!/usr/bin/env python3
"""Per-side summary of jerk_with_motion consoles: jerk_report.py OUT_DIR.

Stopped short = the drive hit its time cap, or the robot was over SHORT m from the corner
1 s after the leg (drive() normally ends within 0.03 m). On the old side a miss also
includes its wrong target, so only the time cap shows a robot that could not get there.
"""
import collections
import glob
import re
import statistics
import sys

SHORT = 0.05
for side in ('old', 'new'):
    trials, runs, passed_runs, unparsed = [], 0, 0, []
    for path in sorted(glob.glob(f'{sys.argv[1]}/jerk_with_motion-{side}-*.console')):
        with open(path, errors='replace') as handle:
            text = handle.read()
        runs += 1
        verdict = re.search(r'\[(PASS|FAIL)\] jerk_with_motion', text)
        passed_runs += bool(verdict and verdict[1] == 'PASS')
        parts = re.split(r'--- trial (\d)/8 ---', text.split('--- extra lap')[0])
        rows = 0
        for number, body in zip(parts[1::2], parts[2::2]):
            size = re.search(r'\|jerk\| = ([\d.]+)', body)
            miss = re.search(r'missed by ([\d.]+) m, max tilt ([\d.]+) deg(?:, min wall gap ([\d.]+))?', body)
            error = re.search(r'after 1 s ([\d.]+) m', body)
            if not (size and miss and error):
                continue
            size, error = float(size[1]), float(error[1])
            ok = error < min(0.40, max(0.22, 0.7 * size))
            trials.append((path.split('-')[-1][:-8] + '.' + number, size, float(miss[1]), float(miss[2]),
                           'WALL CONTACT' in body, 'hit safety cap' in body, error, ok))
            rows += 1
        if rows != 8 or not verdict:
            unparsed.append(f'{path.split("/")[-1]}: {rows} trials, verdict {verdict and verdict[1]}')
    if not trials:
        print(side, 'no trials')
        continue

    def show(name, group):
        fails = sum(not t[7] for t in group)
        median = statistics.median(t[6] for t in group) if group else float('nan')
        print(f'  {name}: {len(group)} trials, {fails} failed, median error {median:.3f} m')
    print(f'{side}: {passed_runs}/{runs} runs passed; incomplete: {unparsed or "none"}')
    show('all', trials)
    show('wall contact', [t for t in trials if t[4]])
    show('no contact', [t for t in trials if not t[4]])
    show('jerk > 0.53 m', [t for t in trials if t[1] > 0.53])
    show('jerk <= 0.53 m', [t for t in trials if t[1] <= 0.53])
    show('time cap hit', [t for t in trials if t[5]])
    show(f'over {SHORT} m from corner', [t for t in trials if t[2] > SHORT])
    misses = sorted(t[2] for t in trials)
    print(f'  corner miss: median {statistics.median(misses):.3f}, max {misses[-1]:.3f} m; '
          f'jerk median {statistics.median(t[1] for t in trials):.3f} m; max tilt {max(t[3] for t in trials)} deg')
    print('  fails by trial:', dict(sorted(collections.Counter(t[0][-1] for t in trials if not t[7]).items())))
    for t in trials:
        if not t[7] or t[5] or (side == 'new' and t[2] > SHORT):
            print('   run.trial %s jerk %.2f miss %.3f tilt %.1f contact %s cap %s error %.3f %s' % (
                *t[:7], 'pass' if t[7] else 'FAIL'))
