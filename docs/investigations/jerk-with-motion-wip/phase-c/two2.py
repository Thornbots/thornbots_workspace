import json,math,bisect
for run,v in (('15',7.18),('26',6.77),('6',6.37)):
    L=[json.loads(l) for l in open(f'rp/jerk/{run}.12.jsonl')]
    T=[r for r in (json.loads(l) for l in open(f'../res/bag/{run}.jsonl')) if r[0]=='/sim/raw_odom']; ts=[r[1] for r in T]
    i=next(k for k,x in enumerate(L) if x[3] and abs(x[3]-v)<.006); t=L[i][0]
    print('run',run,'scan stamp',t)
    t=L[i-1][0]; print('previous scan',t); j=bisect.bisect_left(ts,t)
    for r in T[j-3:j+4]: print('   truth %.3f (%.3f,%.3f)'%(r[1],r[3],r[4]))
    def at(t):
        k=min(max(bisect.bisect_left(ts,t),1),len(T)-1); a,b=T[k-1],T[k]; w=(t-a[1])/(b[1]-a[1]); return a[3]+w*(b[3]-a[3]),a[4]+w*(b[4]-a[4])
    p0,q0=at(L[i-1][0]),L[i-1]
    for x in L[i:i+4]:
        q=at(x[0]); print('  +%.3f motion since before: truth (%.3f,%.3f) rf2o (%.3f,%.3f) err %.3f'%(x[0]-L[i-1][0],q[0]-p0[0],q[1]-p0[1],x[7]-q0[7],x[8]-q0[8],math.dist((q[0]-p0[0],q[1]-p0[1]),(x[7]-q0[7],x[8]-q0[8]))))
