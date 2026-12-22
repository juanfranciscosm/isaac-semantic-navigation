#!/usr/bin/env python3
"""
Passive CLIPSeg latency probe (runs in the container next to the eval
stack; clipseg_ros is not modified).

clipseg_node copies the /rgb header into /clipseg/mask, so each mask is
paired with its source image by header.stamp:

    latency = wall time the mask arrives here - wall time the image with the
              same stamp arrived here

i.e. /rgb -> /clipseg/mask end to end as a subscriber sees it (CLIPSeg
pre-processing + inference + post-processing + publication; both legs
cross the same DDS transport). Both subscriptions take serialized
messages (raw=True) and read only the CDR header stamp, so the probe does
not deserialize images.

    python3 clipseg_latency_probe.py --out <csv> [--rgb /rgb]
        [--mask /clipseg/mask]

Writes one row per mask on SIGINT/SIGTERM: wall_time, stamp_s,
latency_ms; plus <csv stem>_summary.csv (n, median, p95, max, mask rate).
"""

import argparse
import csv
import signal
import statistics
import struct
import time
from pathlib import Path

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image


def cdr_stamp(raw):
    # 4-byte encapsulation, then std_msgs/Header.stamp (int32 sec,
    # uint32 nanosec), little endian (Fast DDS default).
    sec, nsec = struct.unpack_from('<iI', raw, 4)
    return sec, nsec


class LatencyProbe(Node):

    def __init__(self, rgb_topic, mask_topic):
        super().__init__('clipseg_latency_probe')
        self.rgb_seen = {}
        self.rows = []
        self.create_subscription(Image, rgb_topic, self.on_rgb,
                                 qos_profile_sensor_data, raw=True)
        self.create_subscription(Image, mask_topic, self.on_mask,
                                 qos_profile_sensor_data, raw=True)

    def on_rgb(self, raw):
        now = time.time()
        self.rgb_seen[cdr_stamp(raw)] = now
        if len(self.rgb_seen) > 400:
            for k in sorted(self.rgb_seen)[:200]:
                del self.rgb_seen[k]

    def on_mask(self, raw):
        now = time.time()
        stamp = cdr_stamp(raw)
        t_rgb = self.rgb_seen.get(stamp)
        if t_rgb is None:
            return
        self.rows.append((round(now, 4),
                          round(stamp[0] + stamp[1] * 1e-9, 4),
                          round((now - t_rgb) * 1000.0, 2)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    parser.add_argument('--rgb', default='/rgb')
    parser.add_argument('--mask', default='/clipseg/mask')
    args = parser.parse_args()

    rclpy.init()
    node = LatencyProbe(args.rgb, args.mask)
    stop = {'flag': False}

    def handler(*_):
        stop['flag'] = True
    signal.signal(signal.SIGINT, handler)
    signal.signal(signal.SIGTERM, handler)

    while not stop['flag'] and rclpy.ok():
        rclpy.spin_once(node, timeout_sec=0.2)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['wall_time', 'stamp_s', 'latency_ms'])
        writer.writerows(node.rows)

    lat = [r[2] for r in node.rows]
    summary = {'masks': len(lat)}
    if lat:
        lat_sorted = sorted(lat)
        span = node.rows[-1][0] - node.rows[0][0]
        summary.update({
            'latency_median_ms': round(statistics.median(lat), 1),
            'latency_mean_ms': round(statistics.mean(lat), 1),
            'latency_p95_ms': round(
                lat_sorted[min(len(lat) - 1, int(0.95 * len(lat)))], 1),
            'latency_max_ms': round(lat_sorted[-1], 1),
            'mask_rate_hz': round((len(lat) - 1) / span, 3) if span else 0,
        })
    with open(out.with_name(f'{out.stem}_summary.csv'), 'w', newline='',
              encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(list(summary))
        writer.writerow(list(summary.values()))
    print(summary, flush=True)
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == '__main__':
    main()
