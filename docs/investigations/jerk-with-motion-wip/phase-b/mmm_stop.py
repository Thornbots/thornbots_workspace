#!/usr/bin/env python3
"""Start mmm beside a few peers, SIGINT all at once, report any that outlive 10 s.

Run in a sourced container: mmm_stop.py ITERATIONS OUTDIR [SEED] [WORKERS]. Each worker has
its own ROS domain. A hung mmm gets a gdb backtrace (if gdb exists), then SIGTERM, then SIGKILL.
"""
import os
import random
import shutil
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

N, OUT = int(sys.argv[1]), sys.argv[2]
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 1
WORKERS = int(sys.argv[4]) if len(sys.argv) > 4 else 4
PREFIX = subprocess.run(['ros2', 'pkg', 'prefix', 'thornbots_pkg'], capture_output=True,
                        text=True, check=True).stdout.strip() + '/lib/thornbots_pkg/'
PEERS = ['mcb_relay', 'pose_translator', 'waypoint_nav']


def one(i):
    rng = random.Random(SEED * 100003 + i)
    env = dict(os.environ, ROS_DOMAIN_ID=str(200 + i % WORKERS))
    log = open(f'{OUT}/{i:04d}.log', 'w')
    procs = {n: subprocess.Popen([PREFIX + n, '--ros-args', '-p', 'use_sim_time:=true'], env=env,
                                 stdout=log, stderr=log, start_new_session=True)
             for n in ['mmm', *PEERS] if os.path.exists(PREFIX + n)}
    time.sleep(rng.uniform(0.1, 3.0))
    early = [n for n, p in procs.items() if p.poll() is not None]
    order = list(procs)
    rng.shuffle(order)
    for n in order:
        if procs[n].poll() is None:
            procs[n].send_signal(signal.SIGINT)
    result = 'ok'
    try:
        procs['mmm'].wait(10)
    except subprocess.TimeoutExpired:
        result = 'HUNG'
        if shutil.which('gdb'):
            with open(f'{OUT}/{i:04d}.bt', 'w') as bt:
                subprocess.run(['gdb', '-p', str(procs['mmm'].pid), '-batch', '-ex',
                                'thread apply all bt'], check=False, stdout=bt, stderr=bt, timeout=60)
        procs['mmm'].terminate()
        try:
            procs['mmm'].wait(5)
        except subprocess.TimeoutExpired:
            result = 'HUNG past SIGTERM'
    for p in procs.values():
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
    return i, result, procs['mmm'].returncode, early


os.makedirs(OUT, exist_ok=True)
start, bad = time.time(), 0
# Domain i % WORKERS is only exclusive if one worker owns it, so split by worker.
with ThreadPoolExecutor(WORKERS) as pool:
    for rows in pool.map(lambda w: [one(i) for i in range(w, N, WORKERS)], range(WORKERS)):
        for i, result, code, early in rows:
            if result != 'ok' or code not in (0, -2) or early:
                bad += 1
                print(f'{i:04d} {result} mmm exit {code} exited early: {early}')
print(f'{N} stops, {bad} abnormal, {time.time() - start:.0f} s')
sys.exit(bad > 0)
