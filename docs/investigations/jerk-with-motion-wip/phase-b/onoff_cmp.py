"""Compare /scan_odom between the recorded run and the on/off replays, bit for bit, by stamp."""
import math
import sys

from nav_msgs.msg import Odometry
from rclpy.serialization import deserialize_message
import rosbag2_py


def load(path):
    r = rosbag2_py.SequentialReader()
    r.open(rosbag2_py.StorageOptions(uri=path, storage_id='mcap'), rosbag2_py.ConverterOptions('cdr', 'cdr'))
    out = {}
    while r.has_next():
        topic, data, _ = r.read_next()
        if topic == '/scan_odom':
            m = deserialize_message(data, Odometry)
            p, t = m.pose.pose, m.twist.twist
            out[(m.header.stamp.sec, m.header.stamp.nanosec)] = (
                p.position.x, p.position.y, p.orientation.z, p.orientation.w, *m.pose.covariance,
                t.linear.x, t.linear.y, t.angular.z, *m.twist.covariance)
    return out


d = sys.argv[1]
runs = {n: load(f'{d}/{n}') for n in ('in', 'on1', 'on2', 'off1', 'off2')}
print({n: len(v) for n, v in runs.items()})
for a, b in (('on1', 'on2'), ('off1', 'off2'), ('on1', 'off1'), ('on2', 'off2'), ('in', 'on1')):
    x, y = runs[a], runs[b]
    both = sorted(x.keys() & y.keys())
    differ = [k for k in both if x[k] != y[k]]
    far = max((math.dist(x[k][:2], y[k][:2]) for k in both), default=float('nan'))
    print(f'{a} vs {b}: {len(both)} shared stamps, {len(x.keys() ^ y.keys())} in only one, '
          f'{len(differ)} differ, largest position difference {far:.6g} m')
for n in ('on1', 'on2', 'off1', 'off2'):
    print(n, 'rule fired', open(f'{d}/{n}.node').read().count('not motion; continuing'))
