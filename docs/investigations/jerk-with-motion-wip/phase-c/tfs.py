import glob, sys, struct
from mcap.reader import make_reader
from collections import Counter
# tiny CDR parse of TFMessage
def tfs(b):
    o=4; n=struct.unpack_from('<I',b,o)[0]; o+=4
    def al(o,k): return 4+((o-4+k-1)//k)*k
    for _ in range(n):
        o=al(o,4)+8; r=[]
        for _ in range(2):
            o=al(o,4); l=struct.unpack_from('<I',b,o)[0]; o+=4; r.append(b[o:o+l-1].decode()); o+=l
        o=al(o,8); v=struct.unpack_from('<7d',b,o); o+=56; yield r[0],r[1],v
for f in sorted(glob.glob('/tmp/jerk201/robot/*.mcap')):
    c=Counter(); st={}; fr=None
    with open(f,'rb') as h:
        for s,ch,m in make_reader(h).iter_messages(topics=['/tf','/tf_static','/scan']):
            if ch.topic=='/scan':
                if fr is None: l=struct.unpack_from('<I',m.data,12)[0]; fr=m.data[16:16+l-1].decode()
                continue
            for a,b,v in tfs(m.data):
                if ch.topic=='/tf_static': st[(a,b)]=v
                else: c[(a,b)]+=1
            if sum(c.values())>4000 and fr: break
    print(f[-8:-5],'scan frame',fr,'| tf',[f'{a}>{b}' for (a,b) in c],'| static',{f'{a}>{b}':[round(x,3) for x in v] for (a,b),v in st.items() if 'lidar' in b or 'laser' in b or 'head' in b})
