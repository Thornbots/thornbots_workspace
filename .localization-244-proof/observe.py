import bisect
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

from geometry_msgs.msg import PoseWithCovarianceStamped
from nav_msgs.msg import Odometry
import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Header


def ns(stamp):
    return stamp.sec * 1_000_000_000 + stamp.nanosec


def pose(message):
    p = message.pose.pose
    q = p.orientation
    yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y**2 + q.z**2))
    return p.position.x, p.position.y, yaw


def interpolate(samples, stamps, stamp):
    i = bisect.bisect_left(stamps, stamp)
    if i < len(stamps) and stamps[i] == stamp:
        return samples[stamp]
    assert 0 < i < len(stamps), (stamp, stamps[0], stamps[-1])
    left, right = stamps[i - 1:i + 1]
    ratio = (stamp - left) / (right - left)
    return tuple(a + ratio * (b - a) for a, b in zip(samples[left], samples[right]))


def run(seed, name):
    evidence = Path('src/.localization-244-proof')
    logfile = evidence / f'{name}.log'
    clock, scans, seen, backend, local, result, truth = ([] for _ in range(7))
    node = rclpy.create_node('localization_trace_observer')
    node.create_subscription(Clock, '/clock', lambda msg: clock.append(ns(msg.clock)),
                             qos_profile_sensor_data)
    for cls, topic, target in (
        (LaserScan, '/scan', scans),
        (Header, '/map_pose_publisher/scan_seen', seen),
        (PoseWithCovarianceStamped, '/amcl/scan_result', backend),
        (Odometry, '/localization/odom', local),
        (Odometry, '/localization/map_odom', result),
        (Odometry, '/sim/raw_odom', truth),
    ):
        node.create_subscription(cls, topic, target.append, 500)
    readiness = node.create_publisher(
        Header, '/sim/e2e/localization_trace_ready',
        QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    readiness.publish(Header())
    command = ['ros2', 'launch', 'sim', 'e2e.launch.py', 'run_tests:=false', 'stage:=mcb_parked',
               'backend:=hosted', f'amcl_seed:={seed}', 'foxglove:=false',
               'epoch_readiness_extra:=/sim/e2e/localization_trace_ready']
    print(' '.join(command), flush=True)
    with logfile.open('w') as output:
        process = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT,
                                   start_new_session=True)
        try:
            deadline = time.monotonic() + 155
            while not clock or clock[-1] < 10_000_000_000:
                assert time.monotonic() < deadline, ('clock stopped at', clock[-1:] or None)
                assert process.poll() is None, ('launch exited', process.returncode)
                rclpy.spin_once(node, timeout_sec=0.025)
        finally:
            if process.poll() is None:
                process.send_signal(signal.SIGINT)
                try:
                    process.wait(timeout=25)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
            node.destroy_node()
    subprocess.run(['ros2', 'run', 'sim', 'check_bench_log', str(logfile)], check=True)
    log = logfile.read_text()
    assert 'AMCL started late' not in log
    observed = re.findall(r'AMCL started at scan ([0-9.]+) s, seed (-?[0-9]+)', log)
    assert len(observed) == 1 and int(observed[0][1]) == seed, observed
    lo, hi = 5_000_000_000, 9_500_000_000
    scan_stamps = [ns(msg.header.stamp) for msg in scans if lo <= ns(msg.header.stamp) <= hi]
    seen_stamps = [ns(msg.stamp) for msg in seen if lo <= ns(msg.stamp) <= hi]
    answers = [msg for msg in backend if lo <= ns(msg.header.stamp) <= hi]
    answer_stamps = [ns(msg.header.stamp) for msg in answers]
    assert len(scan_stamps) >= 50 and scan_stamps == seen_stamps == answer_stamps, (
        len(scan_stamps), len(seen_stamps), len(answer_stamps))
    assert len(set(answer_stamps)) == len(answer_stamps)
    valid_answers = {ns(msg.header.stamp): pose(msg) for msg in answers
                     if msg.header.frame_id == 'map'}
    assert len(valid_answers) >= 5 and min(valid_answers) == scan_stamps[0], valid_answers
    assert min(valid_answers) == round(float(observed[0][0]) * 1e9), observed
    local_by_stamp = {ns(msg.header.stamp): pose(msg) for msg in local}
    local_stamps = sorted(local_by_stamp)
    local_ticks = [ns(msg.header.stamp) for msg in local if lo <= ns(msg.header.stamp) <= hi]
    mapped = [msg for msg in result if lo <= ns(msg.header.stamp) <= hi]
    assert Counter(local_ticks) == Counter(ns(msg.header.stamp) for msg in mapped), (
        len(local_ticks), len(mapped))
    truth_by_stamp = {ns(msg.header.stamp): pose(msg) for msg in truth}
    truth_stamps = sorted(truth_by_stamp)
    valid_stamps = sorted(valid_answers)
    truth_errors = []
    map_trace = []
    for msg in mapped:
        stamp = ns(msg.header.stamp)
        x, y, yaw = pose(msg)
        index = bisect.bisect_right(valid_stamps, stamp - 50_000_000) - 1
        if index < 0:
            assert not math.isfinite(x), ('map pose before any due result', stamp, x)
            continue
        assert math.isfinite(x) and math.isfinite(y), ('missing map pose', stamp)
        source = valid_stamps[index]
        bx, by, byaw = valid_answers[source]
        ax, ay, ayaw = interpolate(local_by_stamp, local_stamps, source)
        tx, ty, tyaw = local_by_stamp[stamp]
        rotation = byaw - ayaw
        expected_x = bx + math.cos(rotation) * (tx - ax) - math.sin(rotation) * (ty - ay)
        expected_y = by + math.sin(rotation) * (tx - ax) + math.cos(rotation) * (ty - ay)
        assert math.hypot(x - expected_x, y - expected_y) < 1e-7, (stamp, source, x, y)
        assert abs(math.remainder(yaw - (rotation + tyaw), 2 * math.pi)) < 1e-7
        gx, gy, _ = interpolate(truth_by_stamp, truth_stamps, stamp)
        truth_errors.append(math.hypot(x - gx, y - gy))
        map_trace.append([stamp, source, x, y, yaw])
    assert len(truth_errors) > 100
    error_p95 = sorted(truth_errors)[math.ceil(.95 * len(truth_errors)) - 1]
    assert error_p95 <= .15 and max(truth_errors) <= .2, (error_p95, max(truth_errors))
    trace = json.dumps({'backend': valid_answers, 'map': map_trace})
    (evidence / f'{name}.json').write_text(trace + '\n')
    print(json.dumps({'seed': seed, 'first_scan_ns': scan_stamps[0], 'scans_seen_answered':
                      len(scan_stamps), 'amcl_poses': len(valid_answers), 'ekf_ticks':
                      len(local_ticks), 'finite_map_poses': len(map_trace), 'xy_error_p95_m':
                      error_p95, 'xy_error_max_m': max(truth_errors), 'pose_trace_sha256':
                      hashlib.sha256(trace.encode()).hexdigest()}), flush=True)


rclpy.init()
try:
    run(int(sys.argv[1]), sys.argv[2])
finally:
    rclpy.shutdown()
