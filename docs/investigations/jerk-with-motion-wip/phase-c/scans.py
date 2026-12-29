"""Head yaw (map frame rel. root), and independent brute-force scan-to-scan displacement around the fast match."""
import sys, struct, math, json, numpy as np
from mcap.reader import make_reader
from scipy.spatial import cKDTree
from tfs_p import tfs
def load(r, t0, a, b):
    S=[]; H=[]; O=[]; st=None
    for s,c,m in make_reader(open(f'/tmp/jerk201/robot/{r}.mcap','rb')).iter_messages(topics=['/scan','/tf','/tf_static','/odom']):
        d=m.data; t=struct.unpack_from('<iI',d,4); t=t[0]+t[1]*1e-9
        if c.topic=='/tf_static':
            for x,y,v in tfs(d):
                if y=='lidar': st=v
        elif c.topic=='/tf':
            for (x,y,v),tt in zip(tfs(d),tfs(d,True)):
                if y=='head' and t0+a-1<tt<t0+b+1: H.append((tt,2*math.atan2(v[5],v[6]),v[0],v[1]))
        elif t0+a<=t<=t0+b:
            if c.topic=='/scan':
                l=struct.unpack_from('<I',d,12)[0]; o=16+l; o=4+((o-4+3)//4)*4
                f=struct.unpack_from('<7f',d,o); n=struct.unpack_from('<I',d,o+28)[0]; S.append((t,f,np.frombuffer(d,'<f4',n,o+32)))
    return S,np.array(sorted(H)),st
def pts(s,H,st):
    t,f,r=s; ang=f[0]+np.arange(len(r))*f[2]; ok=np.isfinite(r)&(r>f[5])&(r<f[6]); r=r[ok]; ang=ang[ok]
    ly=2*math.atan2(st[5],st[6]); y=np.interp(t,H[:,0],np.unwrap(H[:,1]))
    p=np.c_[r*np.cos(ang+ly)+st[0],r*np.sin(ang+ly)+st[1]]; c,s_=math.cos(y),math.sin(y)
    return p@np.array([[c,s_],[-s_,c]])+[np.interp(t,H[:,0],H[:,2]),np.interp(t,H[:,0],H[:,3])], y
def shift(P,Q):
    """best (dx,dy,dyaw) moving Q onto P: multi-start trimmed ICP"""
    T=cKDTree(P); best=None
    for x0 in np.arange(-.9,.91,.3):
        for y0 in np.arange(-.9,.91,.3):
            R=np.eye(2); t=np.array([x0,y0])
            for _ in range(40):
                q=Q@R.T+t; d,i=T.query(q); k=d<=np.quantile(d,.6); a=Q[k]; b=P[i[k]]; ca,cb=a.mean(0),b.mean(0)
                U,_,V=np.linalg.svd((a-ca).T@(b-cb)); D=np.diag([1,np.sign(np.linalg.det(V.T@U.T))]); R=V.T@D@U.T; t=cb-R@ca
            d,_=T.query(Q@R.T+t); e=np.quantile(d,.6)
            if best is None or e<best[0]: best=(e,t[0],t[1],math.atan2(R[1,0],R[0,0]))
    return best
if __name__=='__main__':
    for r in sys.argv[1:]:
        L=[json.loads(l) for l in open(f'rp/resampled/{r}.6.jsonl')]; t0=next(x for x in L if 'implausible' in x[1])[0]
        S,H,st=load(r,t0,-.45,1.0); W=[pts(s,H,st) for s in S]; k=min(range(len(S)),key=lambda i:abs(S[i][0]-t0)); print(r,'head yaw',[round(math.degrees(w[1]),1) for w in W])
        print('valid',[len(w[0]) for w in W],'of',[len(s[2]) for s in S],'match index',k)
        for i in range(max(1,k-2),min(len(S),k+5)):
            print(i-k,'from before: rms60 %.3f  dx %.3f dy %.3f yaw %.2f deg'%(*(b:=shift(W[k-1][0],W[i][0]))[:3],math.degrees(b[3])))
