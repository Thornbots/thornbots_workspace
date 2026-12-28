"""Flatten a drift-suite bag into JSON lines: topic, header stamp, values."""
import json
import math
import sys

from rclpy.serialization import deserialize_message
import rosbag2_py
from rosidl_runtime_py.utilities import get_message


def st(h):
    return h.stamp.sec + h.stamp.nanosec * 1e-9


def yaw(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


r = rosbag2_py.SequentialReader()
r.open(rosbag2_py.StorageOptions(uri=sys.argv[1], storage_id='mcap'), rosbag2_py.ConverterOptions('cdr', 'cdr'))
types = {t.name: get_message(t.type) for t in r.get_all_topics_and_types()}
n = {}
with open(sys.argv[2], 'w') as out:
    while r.has_next():
        topic, data, t = r.read_next()
        n[topic] = n.get(topic, 0) + 1
        if topic == '/tf_static':
            continue
        m = deserialize_message(data, types[topic])
        if topic == '/clock':
            out.write(json.dumps(['clock', m.clock.sec + m.clock.nanosec * 1e-9, t]) + '\n')
            continue
        if topic == '/scan':
            ok = [x for x in m.ranges if math.isfinite(x) and m.range_min <= x <= m.range_max]
            out.write(json.dumps(['scan', st(m.header), t, len(ok), len(m.ranges), min(ok, default=0), max(ok, default=0)]) + '\n')
            continue
        if topic == '/sim/raw_odom':
            q = m.pose.pose.orientation
            out.write(json.dumps(['tilt', st(m.header), t, m.pose.pose.position.z, math.atan2(2 * (q.w * q.x + q.y * q.z), 1 - 2 * (q.x * q.x + q.y * q.y)), math.asin(max(-1, min(1, 2 * (q.w * q.y - q.z * q.x))))]) + '\n')
        if topic == '/cmd_vel':
            out.write(json.dumps(['cmd', None, t, m.linear.x, m.linear.y]) + '\n')
            continue
        if topic == '/tf':
            for x in m.transforms:
                if x.header.frame_id == 'map':
                    v = x.transform
                    out.write(json.dumps(['tf_map', st(x.header), t, v.translation.x, v.translation.y, yaw(v.rotation)]) + '\n')
        elif topic == '/particle_cloud':
            p = [(a.pose.position.x, a.pose.position.y, yaw(a.pose.orientation), a.weight) for a in m.particles]
            if p:
                k = len(p)
                mean = [sum(a[i] for a in p) / k for i in range(3)]
                sd = [math.sqrt(sum((a[i] - mean[i]) ** 2 for a in p) / k) for i in range(3)]
                out.write(json.dumps(['cloud', st(m.header), t, k, *mean, *sd]) + '\n')
        elif topic == '/scan_odom/quality':
            s = m.status[0]
            kv = {v.key: v.value for v in s.values}
            out.write(json.dumps(['quality', st(m.header), t, s.message, kv.get('speed_mps'), kv.get('valid_fraction'), kv.get('increment')]) + '\n')
        else:
            p = m.pose.pose
            row = [topic, st(m.header), t, p.position.x, p.position.y, yaw(p.orientation), m.pose.covariance[0], m.pose.covariance[7]]
            if hasattr(m, 'twist'):
                row += [m.twist.twist.linear.x, m.twist.twist.linear.y]
            out.write(json.dumps(row) + '\n')
print(n)
