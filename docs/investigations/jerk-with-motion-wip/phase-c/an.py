import json, glob, sys, collections, math
for g in sys.argv[1:]:
    tot=collections.Counter(); print('==',g)
    for f6 in sorted(glob.glob(f'rp/{g}/*.6.jsonl')):
        n=f6.split('/')[-1][:-8]; L=lambda s:[json.loads(l) for l in open(f'rp/{g}/{n}.{s}.jsonl')]
        a,b,B,B0=L('6'),L('12'),L('B'),L('B0')
        tot['scans']+=len(a); tot['B0 differs']+=a!=B0; tot['runs']+=1; tot['B!=A']+=b!=B
        rs=collections.Counter(x[1] for x in a if x[1]!='good')
        for x in a:
            if x[3] and x[3]>6: tot['6: >6 '+x[1]+(' >12' if x[3]>12 else '')]+=1
        for x in b:
            if x[3] and x[3]>6 : tot['A: >6 '+x[1]+(' >12' if x[3]>12 else '')]+=1
        for x in B:
            if x[3] and x[3]>6 : tot['B: >6 '+x[1]+(' >12' if x[3]>12 else '')]+=1
        if g!='jerk':
            sp=sorted(x[3] or 0 for x in a); print(n,len(a),'maxspeed %.2f p99.9 %.2f'%(sp[-1],sp[int(len(sp)*.999)]) if sp else '',dict(rs))
    for k,v in tot.items(): print('  ',k,v)
