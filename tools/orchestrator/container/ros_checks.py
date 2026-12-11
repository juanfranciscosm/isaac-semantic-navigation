#!/usr/bin/env python3
"""
Readiness checks run inside the ROS 2 Jazzy container (rclpy).

Isaac is considered ready when:
  - /clock is advancing,
  - /rgb and /depth are publishing,
  - /set_simulation_state, /get_entity_state, /set_entity_state answer
    (service servers discovered),
  - TF odom -> base_link and odom -> Camera can be looked up and are
    recent with respect to /clock.

Usable as a module (wait_until_ready) or as a CLI:
    python3 ros_checks.py --timeout 300 [--topics /depth_pcl ...]
"""

import argparse
import sys
import time

import rclpy
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import Image
from tf2_ros import Buffer, TransformListener

REQUIRED_SERVICES = [
    '/set_simulation_state',
    '/get_entity_state',
    '/set_entity_state',
]

REQUIRED_TF = [
    ('odom', 'base_link'),
    ('odom', 'Camera'),
]


class ReadinessProbe(Node):

    def __init__(self):
        super().__init__('benchmark_readiness_probe')
        self.clock_stamps = []
        self.counts = {'/rgb': 0, '/depth': 0}
        self.create_subscription(Clock, '/clock', self.on_clock, 10)
        self.create_subscription(
            Image, '/rgb', lambda _m: self.on_image('/rgb'),
            qos_profile_sensor_data)
        self.create_subscription(
            Image, '/depth', lambda _m: self.on_image('/depth'),
            qos_profile_sensor_data)
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

    def on_clock(self, msg):
        ns = msg.clock.sec * 1_000_000_000 + msg.clock.nanosec
        self.clock_stamps.append(ns)
        self.clock_stamps = self.clock_stamps[-50:]

    def on_image(self, topic):
        self.counts[topic] += 1

    def clock_advancing(self):
        return (len(self.clock_stamps) >= 5
                and self.clock_stamps[-1] > self.clock_stamps[0])

    def services_ready(self):
        names = {name for name, _ in self.get_service_names_and_types()}
        return [s for s in REQUIRED_SERVICES if s not in names]

    def tf_ready(self):
        missing = []
        if not self.clock_stamps:
            return [f'{a}->{b}' for a, b in REQUIRED_TF]
        now_ns = self.clock_stamps[-1]
        for parent, child in REQUIRED_TF:
            try:
                t = self.tf_buffer.lookup_transform(
                    parent, child, Time(), timeout=Duration(seconds=0.0))
            except Exception:
                missing.append(f'{parent}->{child}')
                continue
            stamp = t.header.stamp.sec * 1_000_000_000 + t.header.stamp.nanosec
            # Static transforms have stamp 0; dynamic ones must be recent.
            if stamp and abs(now_ns - stamp) > 2_000_000_000:
                missing.append(f'{parent}->{child}(stale)')
        return missing


def wait_until_ready(timeout_s=300.0, min_images=5, log=print):
    """Returns (ok, report)."""
    own_init = not rclpy.ok()
    if own_init:
        rclpy.init()
    node = ReadinessProbe()
    start = time.monotonic()
    last_log = 0.0
    report = {}
    try:
        while time.monotonic() - start < timeout_s:
            rclpy.spin_once(node, timeout_sec=0.1)
            report = {
                'clock_advancing': node.clock_advancing(),
                'rgb_msgs': node.counts['/rgb'],
                'depth_msgs': node.counts['/depth'],
                'missing_services': node.services_ready(),
                'missing_tf': node.tf_ready(),
            }
            ok = (report['clock_advancing']
                  and report['rgb_msgs'] >= min_images
                  and report['depth_msgs'] >= min_images
                  and not report['missing_services']
                  and not report['missing_tf'])
            if ok:
                report['elapsed_s'] = round(time.monotonic() - start, 1)
                log(f'[ready] {report}')
                return True, report
            if time.monotonic() - last_log > 10.0:
                last_log = time.monotonic()
                log(f'[waiting] {report}')
        report['elapsed_s'] = round(time.monotonic() - start, 1)
        return False, report
    finally:
        node.destroy_node()
        if own_init and rclpy.ok():
            rclpy.shutdown()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--timeout', type=float, default=300.0)
    args = parser.parse_args()
    ok, report = wait_until_ready(args.timeout)
    print('READY' if ok else f'NOT READY: {report}', flush=True)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
