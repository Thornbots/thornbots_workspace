"""Per trial: where the estimate leaves truth. trace.py FILE.jsonl [verbose]"""
import bisect, json, math, sys
def load(f):
    d = {}
    for l in open(f):
        r = json.loads(l); d.setdefault(r[0], []).append(r[1:])
    return d
def at(rows, t, i=2):
    k = bisect.bisect_right([r[0] for r in rows], t) - 1
    return rows[max(k, 0)][i:i + 2]
def main(f, verbose):
    d = load(f)
    T = d['/sim/raw_odom']; stamps = [r[0] for r in T]
    def truth(t):
        k = min(max(bisect.bisect_left(stamps, t), 1), len(T) - 1); a, b = T[k - 1], T[k]
        w = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0
        w = min(max(w, 0), 1)
        return a[2] + w * (b[2] - a[2]), a[3] + w * (b[3] - a[3])
    jumps = [b[0] for a, b in zip(T, T[1:]) if math.hypot(b[2] - a[2], b[3] - a[3]) > max(0.02, 8 * (b[0] - a[0])) and b[0] - T[0][0] > 5]
    print(f, 'teleports', len(jumps))
    for name in ('/odom', '/scan_odom', '/localization/scan_odom', '/localization/odom', '/amcl_pose', 'clock'):
        r = d.get(name, [])
        if len(r) > 2:
            gaps = [(b[1] - a[1]) / 1e9 for a, b in zip(r, r[1:])]; g = [b[0] - a[0] for a, b in zip(r, r[1:])]
            print('  %-26s n=%d max stamp gap %.3f max arrival gap %.3f' % (name, len(r), max(g), max(gaps)))
    for n, j in enumerate(jumps, 1):
        print(' jump %d t=%.2f' % (n, j), 'size %.3f' % math.dist(truth(j - .02), truth(j + .02)))
        for dt in ((-.05, .05, .1, .2, .4, .7, 1, 1.5, 2, 2.4) if verbose else (-.05, .2, .7, 1.5, 2.4)):
            t = j + dt; out = []
            for name in ('/localization/scan_odom', '/localization/odom', '/amcl_pose'):
                r = d.get(name)
                if not r: continue
                k = bisect.bisect_right([x[0] for x in r], t) - 1
                if k < 0: continue
                x = r[k]; e = (x[2] - truth(x[0])[0], x[3] - truth(x[0])[1])
                out.append('%s(%+.2f,%+.2f age %.2f)' % (name.split('/')[-1] if 'scan' in name or 'amcl' in name else 'ekf', *e, t - x[0]))
            c = d.get('cloud')
            if c:
                k = bisect.bisect_right([x[0] for x in c], t) - 1
                if k >= 0: out.append('cloud sd %.3f,%.3f' % tuple(c[k][6:8]))
            print('   %+.2f' % dt, ' '.join(out))
        q = [r for r in d.get('quality', []) if j - .15 < r[0] < j + 1.5 and not r[2].startswith('good')]
        print('   not good:', [(round(r[0] - j, 2), r[2], r[3], r[5]) for r in q][:8])
main(sys.argv[1], len(sys.argv) > 2)
