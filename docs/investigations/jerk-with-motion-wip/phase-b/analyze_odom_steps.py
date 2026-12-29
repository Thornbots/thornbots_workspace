# Would rf2o #38's odomStepped rule fire on the recorded /odom?
import json,math,glob,os,sys
from concurrent.futures import ProcessPoolExecutor
def run(f):
    o=[]
    for l in open(f):
        if l.startswith('["/odom"'): r=json.loads(l); o.append((r[1],r[3],r[4],math.hypot(r[8],r[9])))
    fire=0;worst=0;maxgap=0;big=0
    for a,b in zip(o,o[1:]):
        dt=b[0]-a[0]
        if dt<=0: continue
        st=math.dist(a[1:3],b[1:3]); maxgap=max(maxgap,dt); big=max(big,st)
        sp=dt+.5; lim=max(a[3],b[3])*sp+8.83*sp*sp/4
        z=dt>=.5 and math.hypot(b[1],b[2])<.05 and st>.1
        worst=max(worst,st/lim); fire+= z or (st>lim and not(dt>=.5 and math.hypot(b[1],b[2])<.05))
    return os.path.basename(f),len(o),fire,round(worst,3),round(maxgap,3),round(big,3)
if __name__=='__main__':
    print('file samples fires worst_step/limit max_gap_s max_step_m')
    with ProcessPoolExecutor(8) as p:
        for r in p.map(run,sorted(glob.glob(sys.argv[1]+'/*.jsonl'))): print(*r)
