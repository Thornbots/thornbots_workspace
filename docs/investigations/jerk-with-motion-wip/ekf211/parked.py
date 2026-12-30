"""Real /odom while parked: wander over windows, and sample-to-sample noise."""
import struct,glob,json,numpy as np
from mcap.reader import make_reader
idx=json.load(open('/tmp/jerk201/robot/index.json'))
tot=0; allw={1:[],10:[],60:[],240:[]}
for f in sorted(glob.glob('/tmp/jerk201/robot/r*.mcap')):
    r=f[-8:-5]; T=[]
    for s,c,m in make_reader(open(f,'rb')).iter_messages(topics=['/odom']):
        d=m.data; t=struct.unpack_from('<iI',d,4); o=12
        for _ in range(2):
            o=4+((o-4+3)//4)*4; l=struct.unpack_from('<I',d,o)[0]; o+=4+l
        o=4+((o-4+7)//8)*8; x,y=struct.unpack_from('<2d',d,o); T.append((t[0]+t[1]*1e-9,x,y))
    a=np.array(T); a=a[np.argsort(a[:,0])]
    # still: within 5 mm over the next 2 s, as rf2o defines parked
    st=np.zeros(len(a),bool); dt=np.median(np.diff(a[:,0])); n=int(2/dt)
    i=0; segs=[]
    while i<len(a)-n:
        j=i
        while j+1<len(a) and a[j+1,0]-a[j,0]<.5 and np.hypot(*(a[j+1,1:]-a[max(i,j-n):j+1,1:].mean(0)))<.005: j+=1
        if a[j,0]-a[i,0]>=10: segs.append((i,j)); i=j+1
        else: i=max(j,i)+1
    p=sum(a[j,0]-a[i,0] for i,j in segs); tot+=p; steps=np.concatenate([np.diff(a[i:j+1,1:],axis=0).ravel() for i,j in segs]) if segs else np.array([0.])
    for i,j in segs:
        for w in allw:
            k=int(w/dt)
            for q in range(i,j-k,k): allw[w].append(np.hypot(*(a[q+k,1:]-a[q,1:])))
    big=max(segs,key=lambda s:s[1]-s[0]) if segs else None
    print(r,'%.0f Hz parked %4.0f s of %4.0f'%(1/dt,p,a[-1,0]-a[0,0]),'step std %.6f m, zero steps %.0f%%'%(steps.std(),100*(steps==0).mean()), 'longest %.0f s net %.4f range %.4f'%(a[big[1],0]-a[big[0],0],np.hypot(*(a[big[1],1:]-a[big[0],1:])),np.ptp(a[big[0]:big[1]+1,1:],axis=0).max()) if big else '', 'start (%.4f,%.4f)'%tuple(a[0,1:]))
print('parked total %.0f s'%tot)
rng=np.random.default_rng(0)
for w,v in allw.items():
    if v: print('real wander over %3d s: median %.5f p99 %.5f max %.5f n %d | emulator ekf suite rms %.3f, default rms %.3f'%(w,np.median(v),np.quantile(v,.99),max(v),len(v),.002*np.sqrt(2*w*100),.0005*np.sqrt(2*w*100)))
