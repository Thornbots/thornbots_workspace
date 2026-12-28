import json,glob,os,re,sys,bisect
sys.argv=['x']; 
for f in sorted(glob.glob((os.environ['JERK_RESULTS']+'/traces/diag*.jsonl'))):
    d={}
    for l in open(f):
        r=json.loads(l); d.setdefault(r[0],[]).append(r[1:])
    if len(d.get('clock',[]))<1000: print(os.path.basename(f),'no clock',{k:len(v) for k,v in d.items()}); continue
    clk=d['clock']
    rate=(clk[-1][0]-clk[0][0])/((clk[-1][1]-clk[0][1])/1e9)
    ct=[c[1] for c in clk]
    def sim(t): return clk[max(bisect.bisect_right(ct,t)-1,0)][0]
    c=open(f[:-6]+'.console').read()
    e=[float(x) for x in re.findall(r'after 1 s ([\d.]+) m$',c,re.M)]
    print(os.path.basename(f),'err',e)
    for n in ('/sim/raw_odom','/odom','scan','quality','/localization/scan_odom','/localization/odom','/amcl_pose','clock'):
        r=d.get(n)
        if not r: continue
        r=[x for x in r if x[0]>15] if n!='clock' else r[15000:]
        lag=sorted(sim(x[1])-x[0] for x in r)
        g=sorted((b[1]-a[1])/1e9 for a,b in zip(r,r[1:])); sg=sorted(b[0]-a[0] for a,b in zip(r,r[1:]))
        q=lambda v,p:v[int(p*(len(v)-1))]
        print('   %-25s n=%6d lag p50 %.3f p95 %.3f max %.3f | arrival gap p99 %.3f max %.3f | stamp gap max %.3f'%(n,len(r),q(lag,.5),q(lag,.95),lag[-1],q(g,.99),g[-1],sg[-1]))
    q=d.get('quality',[]); print('   quality', {k:sum(x[2].startswith(k) for x in q) for k in('good','degraded','failed')}, 'odom fallback',sum(x[5]=='odom' for x in q))
