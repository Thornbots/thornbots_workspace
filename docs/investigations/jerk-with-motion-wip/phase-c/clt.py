import re,glob,statistics as s,collections
from math import comb
D=collections.defaultdict(list); runs=collections.defaultdict(list)
for f in glob.glob('cl/c-jerk_with_motion-*.console'):
    side,run=f[:-8].split('-')[-2:]
    t=open(f,errors='replace').read(); L=[l for l in t.split('\n') if 'trials passed --' in l and 'trial 1:' in l]
    if not L: print('no trials',f); continue
    v=re.findall(r'trial (\d): truth error ([\d.]+) m.*?\(limit ([\d.]+) m for a ([\d.]+) m jerk',L[0]); assert len(v)==8,(f,len(v))
    D[side]+=[(int(run),int(n),float(e),float(l),float(j)) for n,e,l,j in v]; runs[side].append(all(float(e)<=float(l) for n,e,l,j in v))
for k in ('old','new'):
    v=D[k]; big=[x for x in v if x[4]>.53]; mid=[x for x in v if .44<x[4]<=.53]; sm=[x for x in v if x[4]<=.44]
    print(k,'runs %d/%d'%(sum(runs[k]),len(runs[k])),'trials failed %d/%d'%(sum(x[2]>x[3] for x in v),len(v)))
    for n,g in (('<=.44',sm),('.44-.53',mid),('>.53',big)): print('   ',n,'n',len(g),'fail',sum(x[2]>x[3] for x in g),'median %.3f max %.3f'%(s.median(x[2] for x in g),max(x[2] for x in g)))
    for x in sorted(v):
        if x[2]>x[3]: print('    FAIL run %d.%d shove %.2f err %.3f limit %.3f'%(x[0],x[1],x[4],x[2],x[3]))
a,b=(sum(not r for r in runs[k]) for k in ('old','new')); n,m=len(runs['old']),len(runs['new']); K=a+b
p=lambda i:comb(n,i)*comb(m,K-i)/comb(n+m,K); print('Fisher runs p=%.4f'%sum(p(i) for i in range(max(0,K-m),min(n,K)+1) if p(i)<=p(a)+1e-12))
print('max err/limit',{k:round(max(x[2]/x[3] for x in D[k]),2) for k in D})
print('new, closest:'); 
for x in sorted(D['new'],key=lambda x:-x[2]/x[3])[:4]: print('   %d.%d shove %.2f err %.3f limit %.3f'%(x[0],x[1],x[4],x[2],x[3]))
