import json,glob,numpy as np
A=[]
for f in sorted(glob.glob('/tmp/jerk201/res/bag/*.jsonl'))[:30]+sorted(glob.glob('/tmp/jerk201/n/rp/odom_stuck/*.truth')):
    T=np.array([[r[1],r[3],r[4],r[5]] for r in map(json.loads,open(f)) if r[0]=='/sim/raw_odom'])
    dt=np.diff(T[:,0]); v=np.hypot(*np.diff(T[:,1:3],axis=0).T)/dt; w=np.abs(np.angle(np.exp(1j*np.diff(T[:,3]))))/dt
    # parked: truth within 1 mm over the surrounding second
    n=50; net=np.array([np.ptp(T[max(0,i-n):i+n,1:3],axis=0).max() for i in range(len(dt))]); A.append(np.c_[v,w,net,dt])
A=np.concatenate(A); p=A[A[:,2]<.001]; m=A[(A[:,2]>.2)]
print('dt',np.unique(A[:,3].round(4),return_counts=True)); print('parked samples',len(p),'v mm/s p50/p99/p99.9/max',*(1000*np.quantile(p[:,0],[.5,.99,.999,1])).round(4),'| yaw rate mrad/s',*(1000*np.quantile(p[:,1],[.5,.99,.999,1])).round(4))
for th in (.001,.002,.005,.01): print('moving samples under %.0f mm/s: %.3f%%, parked over: %.4f%%'%(th*1000,100*(m[:,0]<th).mean(),100*(p[:,0]>th).mean()))
print('all samples: speed bands (m/s)',[(b,round(100*((A[:,0]>=b[0])&(A[:,0]<b[1])).mean(),3)) for b in ((0,1e-4),(1e-4,1e-3),(1e-3,5e-3),(5e-3,.02),(.02,.1),(.1,1),(1,9))])
