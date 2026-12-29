import json,math,re,sys,bisect,os
legs=[(0,-2),(2,0),(0,2),(-2,0)]
tot=[]
for path in sys.argv[1:]:
    T=[];tilt=[];cmd=[]
    for l in open(path):
        r=json.loads(l)
        if r[0]=='/sim/raw_odom':T.append(r[1:])
        elif r[0]=='tilt':tilt.append(r[1:])
        elif r[0]=='cmd':cmd.append(r[1:])
    text=open(path[:-6]+'.console').read().split('trials passed --')[0]
    # split by trial
    parts=re.split(r'--- trial (\d)/8 ---',text)
    tr={int(parts[i]):parts[i+1] for i in range(1,len(parts),2)}
    st=[t[0] for t in T];k=0
    jumps=[i for i in range(1,len(T)) if math.dist(T[i][2:4],T[i-1][2:4])>max(.05,8*(T[i][0]-T[i-1][0])) and T[i][0]>st[0]+5]
    for n in range(1,9):
        if n not in tr: continue
        m=re.search(r'\(dx, dy\) = \((\S+), (\S+)\)',tr[n]); e=re.search(r'after 1 s ([\d.]+) m',tr[n])
        if not m: continue
        d=(float(m[1]),float(m[2]))
        c=[j for j in range(k,len(jumps)) if math.dist((T[jumps[j]][2]-T[jumps[j]-1][2],T[jumps[j]][3]-T[jumps[j]-1][3]),d)<.05]
        if not c: continue
        k=c[0]+1;i=jumps[c[0]];P=T[i-1][2:4]
        L=legs[(n-1)%4]
        good=(P[0]+L[0],P[1]+L[1]);stale=(good[0]-d[0],good[1]-d[1])
        # closest approach to each target within 1.0..3.5 s
        a=bisect.bisect_left(st,T[i][0]); b=bisect.bisect_left(st,T[i][0]+2.2)
        if k<len(jumps): b=min(b,jumps[k]-1)
        rest=T[min(b,len(T)-1)][2:4]
        
        # rest = first 0.3 s window after 0.5 s in which the robot moves < 1 cm
        q=bisect.bisect_left(st,T[i][0]+.5)
        while q+30<len(T) and math.dist(T[q][2:4],T[q+30][2:4])>.01: q+=1
        rest=T[q][2:4]; b=min(b,q+100) if q+100>a else b
        s=math.hypot(*d); err=float(e[1]); 
        lean=max(math.degrees(math.hypot(tilt[q][3],tilt[q][4])) for q in range(a,min(b,len(tilt))))
        dg,ds=math.dist(rest,good),math.dist(rest,stale)
        # latency: first cmd wall after jump wall
        w=next((x[1] for x in cmd if x[1]>T[i][1] and math.hypot(x[2],x[3])>0),None)
        lat=(w-T[i][1])/1e6 if w else float('nan')
        kind='STALE' if ds<dg else 'fresh'
        tot.append((kind,lean>5,err>=min(.4,max(.22,.7*s)),stale[0]))
        print('%-9s t%d shove %.2f start(%.2f,%.2f) corner(%.2f,%.2f) staletgt(%.2f,%.2f) rest(%.2f,%.2f) d_corner %.2f d_stale %.2f lean %4.1f cmd+%.1fms %s %s'%(os.path.basename(path)[:-6],n,s,*P,*good,*stale,*rest,dg,ds,lean,lat,kind,'FAIL' if tot[-1][2] else ''))
from collections import Counter
print('(kind, leaned>5, failed):');[print(k,v) for k,v in sorted(Counter(t[:3] for t in tot).items())]
