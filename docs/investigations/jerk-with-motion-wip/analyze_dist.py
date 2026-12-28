import re,glob,os,statistics as st
rows=[]
for f in sorted(glob.glob((os.environ['JERK_RESULTS']+'/jerk/*/out/*-*.console'))):
    t=open(f,errors='replace').read()
    m=re.search(r'\[(?:PASS|FAIL)\] jerk_with_motion: [^\n]*',t)
    if not m: print('no result',f); continue
    d={int(a):(float(b),float(c),float(e),float(g)) for a,b,c,e,g in re.findall(r'trial (\d): truth error ([\d.]+) m after one leg and 1 s \(limit ([\d.]+) m for a ([\d.]+) m jerk\), \S+ moved ([\d.]+)',m[0])}
    v={int(a):(float(b),float(c)) for a,b,c in re.findall(r'--- trial (\d)/8 ---.*?\(dx, dy\) = \((-?[\d.]+), (-?[\d.]+)\)',t,re.S)}
    for k,x in d.items(): rows.append((f.split('/')[-4]+'/'+os.path.basename(f)[:-8],k)+x+v.get(k,(0,0)))
print('trials',len(rows))
for side in ('new','old'):
    r=[x for x in rows if '/'+side in x[0]]; e=sorted(x[2] for x in r)
    print(side,len(r),'fail',sum(x[2]>=x[3] for x in r),'q10/50/75/90/95/max',[round(e[int(q*(len(e)-1))],3) for q in (.1,.5,.75,.9,.95,1)])
f=[x for x in rows if x[2]>=x[3]]; p=[x for x in rows if x[2]<x[3]]
for n,g in (('fail',f),('pass',p)):
    if g: print(n,len(g),'jerk med',st.median(x[4] for x in g),'moved med',st.median(x[5] for x in g),'err/jerk med',round(st.median(x[2]/x[4] for x in g),2))
for k in range(1,9): print('trial',k,'fail',sum(x[1]==k for x in f),'of',sum(x[1]==k for x in rows))
for x in sorted(f,key=lambda x:-x[2]): print(x)
