#!/usr/bin/env python3
"""Check DDS discovery and stamped delivery between two machines.

`profile` copies the supported Fast DDS profile with other initial peers;
`run`, started on both machines, exchanges numbered messages both ways and
prints one JSON result. Each message repeats its sequence, stamp and CRC in
`format`, so the receiver can prove the header and body arrived unchanged.
Usage: .claude/skills/isaac-ros-docker/reference.md, "Cross-machine ROS 2".
"""
import argparse
import array
import json
import os
import re
import socket
import sys
import time
import zlib

MULTICAST = '239.255.0.1'
LATCHED = 5
# topic: (bytes, Hz, reliable). 60 kB is one IP-fragmented datagram; 300 kB
# exceeds a UDP datagram, so Fast DDS fragments it itself. Both are opt-in:
# their reliable repairs have flooded a lossy link (reference.md).
STREAMS = {
    'small_best_effort': (32, 20.0, False),
    'small_reliable': (32, 20.0, True),
    'kb8_best_effort': (8_000, 5.0, False),
    'kb8_reliable': (8_000, 5.0, True),
    'kb60_best_effort': (60_000, 1.0, False),
    'kb300_best_effort': (300_000, 0.5, False),
    'kb60_reliable': (60_000, 1.0, True),
    'kb300_reliable': (300_000, 0.5, True),
}


def set_peers(xml, peers):
    """Replace every initial peer except the multicast one."""
    locators = ''.join(f'<locator><udpv4><address>{p}</address></udpv4></locator>'
                       for p in [MULTICAST, *peers])
    text, count = re.subn(r'(<initialPeersList>).*?(</initialPeersList>)',
                          lambda m: m[1] + locators + m[2],
                          re.sub(r'<!--.*?-->', '', xml, flags=re.S), flags=re.S)
    if count != 1:
        raise ValueError(f'expected one initialPeersList, found {count}')
    return text


def tag(seq, stamp_ns, body):
    return f'{seq}:{stamp_ns}:{zlib.crc32(body)}'


class Tally:
    """What arrived on one topic."""

    def __init__(self):
        self.seqs, self.delays = [], []
        self.bad_stamp = self.bad_body = 0

    def add(self, fmt, header_ns, body, now_ns):
        seq, stamp_ns, crc = map(int, fmt.split(':'))
        self.seqs.append(seq)
        self.delays.append((now_ns - header_ns) / 1e6)
        self.bad_stamp += stamp_ns != header_ns
        self.bad_body += crc != zlib.crc32(body)

    def report(self, expected):
        unique = set(self.seqs)
        missing = sorted(set(range(expected)) - unique)
        delays = sorted(self.delays)
        return {'received': len(unique), 'expected': expected,
                'duplicates': len(self.seqs) - len(unique), 'missing': missing[:20],
                'out_of_order': sum(b < a for a, b in zip(self.seqs, self.seqs[1:])),
                'bad_stamp': self.bad_stamp, 'bad_body': self.bad_body,
                'delay_ms_min_median_max': [round(delays[i], 1) for i in
                                            (0, len(delays) // 2, -1)] if delays else None}


def run(args):
    import rclpy
    from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
    from sensor_msgs.msg import CompressedImage

    def qos(reliable, latched=False):
        return QoSProfile(
            depth=50,
            reliability=ReliabilityPolicy.RELIABLE if reliable else ReliabilityPolicy.BEST_EFFORT,
            durability=DurabilityPolicy.TRANSIENT_LOCAL if latched else DurabilityPolicy.VOLATILE)

    rclpy.init()
    start = time.monotonic()
    started_ns = time.time_ns()
    node = rclpy.create_node(f'dds_probe_{args.name}')
    streams = {name: STREAMS[name] for name in args.streams.split(',')}
    tallies = {name: Tally() for name in [*streams, 'latched']}
    seen, sent, matched = {}, dict.fromkeys(streams, 0), {}

    def publish(pub, seq, size):
        body = bytes([seq % 251]) * size
        msg = CompressedImage()
        msg.header.stamp = node.get_clock().now().to_msg()
        stamp_ns = msg.header.stamp.sec * 10**9 + msg.header.stamp.nanosec
        msg.format = tag(seq, stamp_ns, body)
        msg.data = array.array('B', body)
        pub.publish(msg)

    def receive(name):
        def callback(msg):
            stamp = msg.header.stamp
            tallies[name].add(msg.format, stamp.sec * 10**9 + stamp.nanosec,
                              bytes(msg.data), time.time_ns())
        return callback

    latched_pub = node.create_publisher(
        CompressedImage, f'/dds_probe/{args.name}/latched', qos(True, True))
    for seq in range(LATCHED):
        publish(latched_pub, seq, 32)
    node.create_subscription(CompressedImage, f'/dds_probe/{args.peer}/latched',
                             receive('latched'), qos(True, True))
    for name, (size, rate, reliable) in streams.items():
        pub = node.create_publisher(
            CompressedImage, f'/dds_probe/{args.name}/{name}', qos(reliable))
        node.create_subscription(CompressedImage, f'/dds_probe/{args.peer}/{name}',
                                 receive(name), qos(reliable))

        def tick(name=name, pub=pub, size=size, total=int(rate * args.send)):
            if not pub.get_subscription_count():
                return
            # Let the reader finish matching too: volatile data sent before is lost.
            if time.monotonic() - matched.setdefault(name, time.monotonic()) < 3:
                return
            if sent[name] < total:
                publish(pub, sent[name], size)
                sent[name] += 1
        node.create_timer(1 / rate, tick)

    def look():
        elapsed = round(time.monotonic() - start, 2)
        if f'dds_probe_{args.peer}' in node.get_node_names():
            seen.setdefault('node', elapsed)
        prefix = f'/dds_probe/{args.peer}/'
        if sum(bool(node.get_publishers_info_by_topic(prefix + t)) for t in tallies) == len(tallies):
            seen.setdefault('all_topics', elapsed)
    node.create_timer(0.1, look)

    while time.monotonic() - start < args.duration:
        rclpy.spin_once(node, timeout_sec=0.1)
    result = {'name': args.name, 'host': socket.gethostname(), 'case': args.case,
              'started_ns': started_ns, 'discovered_s': seen, 'sent': sent,
              'topics': {n: t.report(LATCHED if n == 'latched' else int(STREAMS[n][1] * args.send))
                         for n, t in tallies.items()}}
    print(json.dumps(result), flush=True)
    node.destroy_node()
    rclpy.shutdown()
    ok = 'all_topics' in seen and all(
        r['received'] == r['expected'] and not r['bad_stamp'] and not r['bad_body']
        for r in result['topics'].values())
    return 0 if ok else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest='command', required=True)
    profile = commands.add_parser('profile', help='write the supported profile with these peers')
    profile.add_argument('source')
    profile.add_argument('output')
    profile.add_argument('--peer', action='append', default=[])
    probe = commands.add_parser('run', help='exchange messages with the other machine')
    probe.add_argument('name')
    probe.add_argument('peer')
    probe.add_argument('--case', default='')
    probe.add_argument('--duration', type=float, default=45)
    probe.add_argument('--send', type=float, default=20, help='seconds of data per topic')
    probe.add_argument('--streams', default=','.join(n for n, s in STREAMS.items() if s[0] < 60_000),
                       help='comma-separated; of ' + ', '.join(STREAMS))
    args = parser.parse_args()
    if args.command == 'profile':
        with open(args.source, encoding='utf-8') as src:
            text = set_peers(src.read(), args.peer)
        with open(args.output, 'w', encoding='utf-8') as out:
            out.write(text)
        return 0
    if not 100 <= int(os.environ.get('ROS_DOMAIN_ID', 0)) <= 199:
        parser.error('set ROS_DOMAIN_ID to an unused 100-199; robots use 1, 3 and 7')
    return run(args)


if __name__ == '__main__':
    sys.exit(main())
