import glob,os,re
root=os.path.expanduser('~/rjj')
tot=[0,0]
for pat in ('cmp/*/out/*-*/localization-logs','jerk/*/out/*-*/localization-logs','rc/drift/out/run/localization-logs'):
    for d in sorted(glob.glob(root+'/'+pat)):
        c={}
        for f in glob.glob(d+'/robot_*.log'):
            t=open(f,errors='replace').read(); n=t.count('RTPS_TRANSPORT_SHM')
            tot[1]+=1; tot[0]+=n>0
            if n: c[int(re.search(r'robot_(\d+)',f)[1])]=n
        if c or 'cmp' in pat: print(d.replace(root+'/','').replace('/localization-logs',''),dict(sorted(c.items())))
print('stacks with SHM port errors',tot)
