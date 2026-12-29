"""Each 6-12 m/s match in the jerk replays: motion over that one scan, rf2o against truth."""
import json, glob, math, bisect, statistics as st
E=[]
for f in sorted(glob.glob('rp/jerk/*.12.jsonl'), key=lambda p:int(p.split('/')[-1].split('.')[0])):
    run=f.split('/')[-1].split('.')[0]; L=[json.loads(l) for l in open(f)]
    T=[r for r in (json.loads(l) for l in open(f'../res/bag/{run}.jsonl')) if r[0]=='/sim/raw_odom']; ts=[r[1] for r in T]
    def at(t):
        i=min(max(bisect.bisect_left(ts,t),1),len(T)-1); a,b=T[i-1],T[i]; w=min(max((t-a[1])/(b[1]-a[1]),0),1)
        return a[3]+w*(b[3]-a[3]), a[4]+w*(b[4]-a[4])
    for q,p,x,y in zip(L,L[1:],L[2:],L[3:]):
        if x[3] and 6<x[3]<=12:
            a,b=at(q[0]),at(y[0]); tr=(b[0]-a[0],b[1]-a[1]); m=(y[7]-q[7],y[8]-q[8]); wheel=(p[11]+x[11]+y[11],p[12]+x[12]+y[12])
            E.append((math.dist(tr,m),math.dist(tr,wheel),x[3],x[1],run,math.hypot(*tr),math.hypot(*m)))
for e in E: print('run %s v %.2f %s truth %.3f rf2o %.3f err %.3f wheel-err %.3f'%(e[4],e[2],e[3],e[5],e[6],e[0],e[1]))
print(len(E),'err med %.3f max %.3f | wheels med %.3f min %.3f'%(st.median(e[0] for e in E),max(e[0] for e in E),st.median(e[1] for e in E),min(e[1] for e in E)))
