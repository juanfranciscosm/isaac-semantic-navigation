#!/usr/bin/env python3
"""
Per-episode overlays for the qualitative figures (definitive run,
2026-12-09). Subscriber only: it publishes nothing and calls no service,
so the episode is not affected. The episode boundaries come from the
runner's own log messages on /rosout (node evaluation_runner):

  "INICIANDO Pn"                 -> new episode Pn
  "IoU de instancia congelado" (or "No se pudo obtener IoU válido")
                                 -> <scene>_<Pn>_detect_rgb.jpg,
                                    _detect_overlay.jpg (/clipseg/overlay),
                                    _detect_selected_mask.png: the first
                                    stable target, robot still at the start
                                    pose, the frame of the runner's IoU
                                    (the line goes to the index)
  "Timeout esperando goal semántico"
                                 -> <scene>_<Pn>_nodetect_rgb.jpg and
                                    _nodetect_overlay.jpg
  (goal_pose is NOT used as trigger: the localizer keeps publishing the
  previous episode's goal right after the teleport)
  "Evaluación multi-instancia"   -> <scene>_<Pn>_final_rgb.jpg (robot view
                                    at the end of the episode) + the line

index.csv: one row per saved image set with wall and sim stamps.

    overlay_recorder.py --out-dir D --scene boxes_I0 --method clipseg
"""

import argparse
import csv
import re
import time
from pathlib import Path

import cv2
import numpy as np
import rclpy
from rcl_interfaces.msg import Log
from rclpy.node import Node
from rclpy.qos import (QoSProfile, ReliabilityPolicy, HistoryPolicy,
                       qos_profile_sensor_data)
from sensor_msgs.msg import Image

START_RE = re.compile(r'INICIANDO (P\d+)')


def to_cv(msg):
    if msg is None:
        return None
    channels = {'rgb8': 3, 'bgr8': 3, 'mono8': 1, '8UC1': 1,
                'rgba8': 4, 'bgra8': 4}.get(msg.encoding)
    if channels is None:
        return None
    arr = np.frombuffer(msg.data, np.uint8).reshape(
        msg.height, msg.step)[:, :msg.width * channels]
    arr = arr.reshape(msg.height, msg.width, channels) if channels > 1 \
        else arr.reshape(msg.height, msg.width)
    if msg.encoding == 'rgb8':
        arr = arr[:, :, ::-1]
    elif msg.encoding == 'rgba8':
        arr = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGR)
    elif msg.encoding == 'bgra8':
        arr = arr[:, :, :3]
    return np.ascontiguousarray(arr)


class Recorder(Node):

    def __init__(self, args):
        super().__init__('overlay_recorder')
        self.out = Path(args.out_dir)
        self.out.mkdir(parents=True, exist_ok=True)
        self.scene = args.scene
        self.rgb = self.overlay = self.selected = None
        self.position = None
        self.detect_saved = False
        self.index = self.out / 'index.csv'
        if not self.index.exists():
            with open(self.index, 'w', newline='', encoding='utf-8') as f:
                csv.writer(f).writerow(['wall_time', 'sim_stamp', 'scene',
                                        'position', 'event', 'files',
                                        'runner_line'])
        self.create_subscription(Image, '/rgb', self.on_rgb,
                                 qos_profile_sensor_data)
        self.create_subscription(Image, '/clipseg/overlay', self.on_overlay,
                                 qos_profile_sensor_data)
        # same QoS as the localizer publisher (best effort)
        self.create_subscription(Image, '/semantic_object/selected_mask',
                                 self.on_selected, qos_profile_sensor_data)
        rosout_qos = QoSProfile(depth=1000,
                                reliability=ReliabilityPolicy.RELIABLE,
                                history=HistoryPolicy.KEEP_LAST)
        self.create_subscription(Log, '/rosout', self.on_log, rosout_qos)
        self.get_logger().info(f'overlays en {self.out}')

    def on_rgb(self, m):
        self.rgb = m

    def on_overlay(self, m):
        self.overlay = m

    def on_selected(self, m):
        self.selected = m

    def write_row(self, event, files, sim_stamp='', line=''):
        with open(self.index, 'a', newline='', encoding='utf-8') as f:
            csv.writer(f).writerow([
                time.strftime('%Y-%m-%dT%H:%M:%S'), sim_stamp, self.scene,
                self.position or '', event, ';'.join(files), line])

    def save(self, event):
        prefix = f'{self.scene}_{self.position}_{event}'
        files = []
        items = [('rgb', self.rgb, '.jpg')]
        if event == 'nodetect':
            items.append(('overlay', self.overlay, '.jpg'))
        if event == 'detect':
            items += [('overlay', self.overlay, '.jpg'),
                      ('selected_mask', self.selected, '.png')]
        stamp = ''
        for name, msg, ext in items:
            img = to_cv(msg)
            if img is None:
                continue
            path = self.out / f'{prefix}_{name}{ext}'
            if path.exists():
                continue
            cv2.imwrite(str(path), img,
                        [cv2.IMWRITE_JPEG_QUALITY, 92] if ext == '.jpg'
                        else [])
            files.append(path.name)
            if name == 'rgb':
                stamp = (f'{msg.header.stamp.sec}.'
                         f'{msg.header.stamp.nanosec:09d}')
        return files, stamp

    def on_log(self, m):
        if m.name != 'evaluation_runner':
            return
        start = START_RE.search(m.msg)
        if start:
            self.position = start.group(1)
            self.detect_saved = False
            return
        if not self.position:
            return
        if m.msg.startswith(('IoU de instancia congelado',
                             'No se pudo obtener IoU válido')):
            if not self.detect_saved:
                self.detect_saved = True
                files, stamp = self.save('detect')
                self.write_row('detect', files, stamp, m.msg)
        elif m.msg.startswith('Timeout esperando goal semántico'):
            files, stamp = self.save('nodetect')
            self.write_row('nodetect', files, stamp, m.msg)
        elif m.msg.startswith('Evaluación multi-instancia'):
            files, stamp = self.save('final')
            self.write_row('final', files, stamp, m.msg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--scene', required=True)
    ap.add_argument('--method', default='clipseg')
    args = ap.parse_args()
    rclpy.init()
    node = Recorder(args)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
