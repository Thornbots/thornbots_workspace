import re,glob,os,statistics as st
R=[]
for f in sorted(glob.glob((os.environ['JERK_RESULTS']+'/jerk/*/out/*-*.console'))):
    t=open(f,errors='replace').read()
    n=f.split('/')[-3]+'/'+os.path.basename(f)[:-8]
    b=[tuple(map(float,x)) for x in re.findall(r'map->nav_odom before jerk = \((\S+), (\S+), (\S+)\)',t)]
    a=[tuple(map(float,x)) for x in re.findall(r'after driving to next corner: \((\S+), (\S+), (\S+)\)',t)]
    j=[tuple(map(float,x)) for x in re.findall(r'\(dx, dy\) = \((\S+), (\S+)\)',t)]
    e=[tuple(map(float,x)) for x in re.findall(r'on arrival ([\d.]+) m, after 1 s ([\d.]+)',t)]
    m=re.search(r'after extra lap = \((\S+), (\S+), (\S+)\)',t)
    b2=b[1:]+[tuple(map(float,m.groups())) if m else (0,0,0)]
    prev=0
    for i in range(min(len(b),len(a),len(j),len(e))):
        R.append(dict(n=n,k=i+1,j=(j[i][0]**2+j[i][1]**2)**.5,yb=b[i][2],ya=a[i][2],yn=b2[i][2],ea=e[i][0],e=e[i][1],prev=prev)); prev=e[i][1]
def lim(j): return min(.4,max(.22,.7*j))
print('n',len(R))
for lo,hi in ((0,.01),(.01,.02),(.02,.04),(.04,.08),(.08,9)):
    g=[r for r in R if lo<=abs(r['ya'])<hi]
    if g: print('|yaw corr on arrival| %.2f-%.2f n=%d fail=%d med err=%.3f max=%.3f'%(lo,hi,len(g),sum(r['e']>=lim(r['j']) for r in g),st.median(r['e'] for r in g),max(r['e'] for r in g)))
for lo,hi in ((0,.1),(.1,.2),(.2,.3),(.3,.4),(.4,.6),(.6,9)):
    g=[r for r in R if lo<=r['j']<hi]
    print('jerk %.1f-%.1f n=%d fail=%d med arrival=%.3f med err=%.3f max=%.3f'%(lo,hi,len(g),sum(r['e']>=lim(r['j']) for r in g),st.median(r['ea'] for r in g),st.median(r['e'] for r in g),max(r['e'] for r in g)))
g=[r for r in R if r['e']>=lim(r['j'])]
print('fails following error>0.2 at previous trial',sum(r['prev']>.2 for r in g),'of',len(g))
f=[r for r in g if r['prev']<=.2]; print('fresh fails',len(f))
print('fresh fails worse than jerk',sum(r['e']>r['j'] for r in f),'worse after 1s than arrival',sum(r['e']>r['ea'] for r in f))
for r in f: print(r['n'],r['k'],'jerk %.3f arr %.3f err %.3f yaw %+.3f>%+.3f>%+.3f'%(r['j'],r['ea'],r['e'],r['yb'],r['ya'],r['yn']))
