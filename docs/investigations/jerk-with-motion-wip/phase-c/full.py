import re,itertools,statistics as s
P={'baseline':r'drift over 10s = ([\d.]+)','noise_correction':r'max truth error=([\d.]+)','drift_correction':r'max truth error = ([\d.]+)','drift_correction_obstacle':r'max truth error = ([\d.]+)','moving_obstacles':r'max truth error = ([\d.]+)','real_accel':r'max truth error = ([\d.]+)','odom_stuck':r'after odom_stuck = ([\d.]+)','scan_degraded before':r'before ([\d.]+)','scan_degraded during':r'during ([\d.]+)','scan_degraded after':r'after ([\d.]+)','parked_push':r'missed by ([\d.]+)','jerk (worst error/limit)':None}
R={k:{'old':[],'new':[]} for k in P}
for side in ('old','new'):
    for i in range(1,7):
        L={}
        for l in open(f'cl/c-all-{side}-{i}.console',errors='replace'):
            m=re.search(r'\[(PASS|FAIL)\] (\w+): (.*)',l)
            if m: L.setdefault(m[2],(m[1],m[3]))
        for k,p in P.items():
            st,t=L['jerk_with_motion' if p is None else k.split()[0]]; assert st=='PASS'
            R[k][side].append(float(re.search(p,t)[1]) if p else max(float(a)/float(b) for a,b in re.findall(r'truth error ([\d.]+) m.*?\(limit ([\d.]+)',t)))
for k,v in R.items():
    a,b=v['old'],v['new']; d=s.mean(b)-s.mean(a); z=a+b; n=sum(abs(s.mean([z[i] for i in c])-(sum(z)-sum(z[i] for i in c))/6)>=abs(d)-1e-12 for c in itertools.combinations(range(12),6))
    print('%-26s old mean %.3f max %.3f | new mean %.3f max %.3f | diff %+.3f p %.2f'%(k,s.mean(a),max(a),s.mean(b),max(b),d,n/924))
