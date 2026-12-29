import json
for r in ('r06','r00'):
    L={s:[json.loads(l) for l in open(f'rp/resampled/{r}.{s}.jsonl')] for s in ('6','12','B')}
    i=next(k for k,x in enumerate(L['6']) if 'implausible' in x[1])
    print(r,'t0 +%.2f of %.2f s'%(L['6'][i][0]-L['6'][0][0],L['6'][-1][0]-L['6'][0][0]))
    for k in range(max(0,i-4),i+12):
        x=L['6'][k]; w=(x[11]**2+x[12]**2)**.5
        print(k,'%.3f'%(x[0]-L['6'][i][0]),x[1],x[2],'v',x[3],'vf',x[4],'sig',x[5],'gap',x[6],'wheel %.4f'%w,*[s+' %.3f,%.3f'%(L[s][k][7],L[s][k][8]) for s in L])
    e=[L[s][-1] for s in L]; print('end',[(round(x[7],3),round(x[8],3)) for x in e])
