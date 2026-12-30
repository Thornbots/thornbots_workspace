"""Every recorded ekf run: start offset, error gained, raw error, margin, result."""
import re,glob,math,statistics as st
N=r'(-?[\d.]+(?:e-?\d+)?)'; P=r'\('+N+r', ?'+N+r'\)'
R=[]
for base,tag in (('/tmp/jerk201/res/drift','rf2o38'),('/tmp/jerk201/n/ekf','optB')):
    for f in sorted(glob.glob(base+'/ekf-*.console'),key=lambda p:(p.split('-')[1],int(re.search(r'(\d+)\.console',p)[1]))):
        t=open(f,errors='replace').read(); logs=''.join(open(g,errors='replace').read() for g in glob.glob(f[:-8]+'/localization-logs/*.log'))
        m=re.search(rf'initial truth={P}\s+odom={P}\s+ekf={P}',t)
        if not m or 'ekf fused' not in t: print('no result',f); continue
        a=[float(x) for x in m.groups()]; off=(a[4]-a[0],a[5]-a[1]); ro=(a[2]-a[0],a[3]-a[1])
        rows=[[float(x) for x in r] for r in re.findall(rf't=.*truth={P}\s+odom={P}\s+ekf={P}',t)]
        ee=[(r[4]-r[0],r[5]-r[1]) for r in rows]; oo=[(r[2]-r[0],r[3]-r[1]) for r in rows]
        sd=re.search(rf'Initialized at scan ([\d.]+): x={N} y={N}',logs)
        R.append(dict(run=tag+' '+f.split('/')[-1][4:-8],pre=math.hypot(*off),off=off,ro=ro,gain=st.mean(math.dist(e,off) for e in ee),fused=st.mean(math.hypot(*e) for e in ee),raw=st.mean(math.hypot(*o) for o in oo),
            rawgain=st.mean(math.dist(o,off) for o in oo),nofs=st.mean(math.dist(e,off) for e in ee),ok='[  PASSED  ] 1 test' in t,t=float(sd[1]) if sd else None,seed=(float(sd[2]),float(sd[3])) if sd else None))
if __name__=='__main__':
    print('run              pre   gain  fused  raw   margin raw-minus-start seed-vs-pre t_init')
    for r in sorted(R,key=lambda r:r['raw']-r['fused']):
        s=math.dist(r['seed'],r['off']) if r['seed'] else -1
        print('%-15s %.3f %.3f %.3f %.3f %+.3f   %.3f   %.3f  %s %s'%(r['run'],r['pre'],r['gain'],r['fused'],r['raw'],r['raw']-r['fused'],r['rawgain'],s,r['t'],'ok' if r['ok'] else 'FAIL'))
    def corr(a,b): 
        ma,mb=st.mean(a),st.mean(b); return sum((x-ma)*(y-mb) for x,y in zip(a,b))/math.sqrt(sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))
    g=lambda k:[r[k] for r in R]; print(len(R),'runs, failed',sum(not r['ok'] for r in R)); print('corr fused~pre %.3f fused~gain %.3f'%(corr(g('fused'),g('pre')),corr(g('fused'),g('gain'))))
    for k in ('pre','gain','fused','raw','rawgain'):
        print(k,'pass mean %.3f'%st.mean(r[k] for r in R if r['ok']),'fail mean %.3f'%st.mean(r[k] for r in R if not r['ok']))
    print('if the start offset were zero, driving error alone would beat raw in',sum(r['gain']<r['raw'] for r in R),'and raw-from-start in',sum(r['gain']<r['rawgain'] for r in R))
