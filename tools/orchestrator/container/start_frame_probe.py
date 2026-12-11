#!/usr/bin/env python3
"""
Diagnostic (2026-12-02): is the target object visible in the first camera
frame of each start position P1-P4? Runs inside the ROS 2 Jazzy container
while Isaac plays the scene; no Nav2, no perception, no runner.

Per position it repeats the start of evaluation_runner.prepare_episode
(PAUSED -> set_entity_state with the pose of <object>_positions.yaml and
zero twist on /World/jackal_basic/base_link -> PLAYING -> settle 3.0 s of
sim time) and takes the first /instance_segmentation (and /rgb) whose
stamp is after the settle. Pixels of each GT instance are counted with the
runner's own matching (get_expected_gt_ids: every /semantic_labels id whose
label path is the GT `entity` or below it).

Output: one CSV row per position, a JPEG of the RGB frame (640 px wide)
and a PNG of the GT pixels, in --out-dir.

--save-depth-dir D (variant `fov`, 2026-12-02): also saves, per position,
D/<scene>_<P>_depth.npz (float32 /depth of the same instant, the first one
whose stamp is after the settle) and D/<scene>_<P>_camera.json with
/camera_info K, the TF odom->Camera and odom->base_link at the depth stamp
and the World pose of base_link (/get_entity_state) right after the frame,
so that the camera pose can be expressed in the mapping odom frame.

    python3 start_frame_probe.py --object chair --condition I0 --out-dir D
"""

import argparse
import csv
import json
import time
from pathlib import Path

import cv2
import numpy as np
import rclpy
import yaml
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from simulation_interfaces.msg import EntityState
from simulation_interfaces.srv import (GetEntityState, SetEntityState,
                                       SetSimulationState)
from sensor_msgs.msg import CameraInfo
from std_msgs.msg import String
from tf2_ros import Buffer, TransformListener
from rclpy.time import Time

CONFIG = Path.home() / 'indoor' / 'evaluation' / 'config'
ROBOT = '/World/jackal_basic/base_link'


def label_strings(value):
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in label_strings(v)]
    if isinstance(value, (list, tuple)):
        return [s for v in value for s in label_strings(v)]
    return []


def decode_32sc1(msg):
    dtype = np.dtype('>i4' if msg.is_bigendian else '<i4')
    img = np.frombuffer(msg.data, dtype=dtype,
                        count=msg.height * (msg.step // 4))
    return img.reshape(msg.height, msg.step // 4)[:, :msg.width]


class Probe(Node):
    def __init__(self):
        super().__init__('start_frame_probe', parameter_overrides=[
            Parameter('use_sim_time', value=True)])
        self.labels = {}
        self.seg = None
        self.rgb = None
        self.create_subscription(Image, '/instance_segmentation',
                                 self.on_seg, qos_profile_sensor_data)
        self.create_subscription(Image, '/rgb', self.on_rgb,
                                 qos_profile_sensor_data)
        self.create_subscription(String, '/semantic_labels', self.on_labels,
                                 10)
        self.sim = self.create_client(SetSimulationState,
                                      '/set_simulation_state')
        self.ent = self.create_client(SetEntityState, '/set_entity_state')
        self.get_ent = self.create_client(GetEntityState,
                                          '/get_entity_state')
        self.depth = None
        self.info = None
        self.create_subscription(Image, '/depth', self.on_depth,
                                 qos_profile_sensor_data)
        self.create_subscription(CameraInfo, '/camera_info', self.on_info,
                                 qos_profile_sensor_data)
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

    def on_depth(self, m):
        self.depth = m

    def on_info(self, m):
        self.info = m

    def on_seg(self, m):
        self.seg = m

    def on_rgb(self, m):
        self.rgb = m

    def on_labels(self, m):
        try:
            d = json.loads(m.data)
            if isinstance(d, dict):
                self.labels = d
        except ValueError:
            pass

    def call(self, client, req, timeout=20.0):
        if not client.wait_for_service(timeout_sec=timeout):
            raise RuntimeError(f'service {client.srv_name} not available')
        fut = client.call_async(req)
        rclpy.spin_until_future_complete(self, fut, timeout_sec=timeout)
        if not fut.done():
            raise RuntimeError(f'{client.srv_name} timed out')
        return fut.result()

    def set_state(self, state):
        r = SetSimulationState.Request()
        r.state.state = state
        res = self.call(self.sim, r)
        if res.result.result not in (1, 101):
            raise RuntimeError(f'set_simulation_state {state}: '
                               f'{res.result.error_message}')

    def teleport(self, p):
        r = SetEntityState.Request()
        r.entity = ROBOT
        s = EntityState()
        s.header.frame_id = 'world'
        s.pose.position.x, s.pose.position.y, s.pose.position.z = (
            float(p['x']), float(p['y']), float(p['z']))
        (s.pose.orientation.x, s.pose.orientation.y, s.pose.orientation.z,
         s.pose.orientation.w) = (float(p['qx']), float(p['qy']),
                                  float(p['qz']), float(p['qw']))
        r.state = s
        res = self.call(self.ent, r)
        if res.result.result != 1:
            raise RuntimeError('set_entity_state failed')

    def now_ns(self):
        return self.get_clock().now().nanoseconds

    def spin_until(self, cond, wall_timeout):
        end = time.monotonic() + wall_timeout
        while time.monotonic() < end:
            rclpy.spin_once(self, timeout_sec=0.05)
            if cond():
                return True
        return False


def stamp_ns(m):
    return m.header.stamp.sec * 10**9 + m.header.stamp.nanosec


def tf_dict(t):
    tr, q = t.transform.translation, t.transform.rotation
    return {'xyz': [tr.x, tr.y, tr.z], 'xyzw': [q.x, q.y, q.z, q.w]}


def save_depth(node, args, pid):
    d = Path(args.save_depth_dir)
    d.mkdir(parents=True, exist_ok=True)
    m = node.depth
    if m.encoding != '32FC1':
        raise SystemExit(f'/depth encoding {m.encoding}')
    dep = np.frombuffer(m.data, np.float32).reshape(
        m.height, m.step // 4)[:, :m.width]
    stamp = Time(nanoseconds=stamp_ns(m))
    tfs = {}
    for name, child in (('odom_camera', 'Camera'),
                        ('odom_base', 'base_link')):
        ok = node.spin_until(lambda: node.tf_buffer.can_transform(
            'odom', child, stamp), 10.0)
        if not ok:
            raise SystemExit(f'{pid}: no TF odom->{child} at depth stamp')
        tfs[name] = tf_dict(node.tf_buffer.lookup_transform(
            'odom', child, stamp))
    r = GetEntityState.Request()
    r.entity = ROBOT
    st = node.call(node.get_ent, r).state.pose
    scene = f'{args.object}_{args.condition}'
    for suffix in ('depth.npz', 'camera.json'):
        if (d / f'{scene}_{pid}_{suffix}').exists():   # never overwrite
            raise SystemExit(f'{scene}_{pid}_{suffix} already exists')
    np.savez_compressed(d / f'{scene}_{pid}_depth.npz', depth=dep)
    with open(d / f'{scene}_{pid}_camera.json', 'w') as f:
        json.dump({
            'scene': scene, 'position_id': pid,
            'depth_stamp_s': stamp_ns(m) / 1e9,
            'depth_frame_id': m.header.frame_id,
            'width': m.width, 'height': m.height,
            'K': list(node.info.k),
            'tf_odom_camera': tfs['odom_camera'],
            'tf_odom_base_link': tfs['odom_base'],
            'world_base_link': {
                'xyz': [st.position.x, st.position.y, st.position.z],
                'xyzw': [st.orientation.x, st.orientation.y,
                         st.orientation.z, st.orientation.w]},
        }, f, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--object', required=True)
    ap.add_argument('--condition', required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--settle', type=float, default=3.0)
    ap.add_argument('--save-depth-dir', default=None)
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with open(CONFIG / f'{args.object}_positions.yaml') as f:
        positions = yaml.safe_load(f)['positions']
    with open(CONFIG / f'{args.object}_ground_truth.yaml') as f:
        gt = yaml.safe_load(f)

    rclpy.init()
    node = Probe()
    if not node.spin_until(lambda: bool(node.labels), 60.0):
        raise SystemExit('no /semantic_labels')

    rows = []
    for pid in sorted(positions):
        node.set_state(2)                        # PAUSED
        node.teleport(positions[pid])
        node.set_state(1)                        # PLAYING
        t0 = node.now_ns()
        node.spin_until(lambda: node.now_ns() - t0 >= args.settle * 1e9,
                        120.0)
        t_settle = node.now_ns()
        node.seg = node.rgb = node.depth = None
        ok = node.spin_until(
            lambda: node.seg is not None and stamp_ns(node.seg) >= t_settle
            and node.rgb is not None and (
                not args.save_depth_dir or (
                    node.depth is not None
                    and stamp_ns(node.depth) >= t_settle
                    and node.info is not None)), 60.0)
        if not ok:
            raise SystemExit(f'{pid}: no frame after settle')
        seg = decode_32sc1(node.seg)
        expected = gt['expected_nearest_instance'][pid]['instance']
        row = {'object': args.object, 'condition': args.condition,
               'position_id': pid, 'expected_instance': expected,
               'seg_stamp_s': round(stamp_ns(node.seg) / 1e9, 3),
               'image_px': int(seg.size)}
        any_mask = np.zeros(seg.shape, bool)
        exp_mask = None
        for name, inst in gt['instances'].items():
            entity = inst['entity']
            ids = [int(k) for k, v in node.labels.items()
                   if k.lstrip('-').isdigit() and any(
                       s == entity or s.startswith(entity + '/')
                       for s in label_strings(v))]
            m = np.isin(seg, ids) if ids else np.zeros(seg.shape, bool)
            row[f'px_{name}'] = int(m.sum())
            any_mask |= m
            if name == expected:
                exp_mask = m
        row['px_expected'] = int(exp_mask.sum())
        row['px_any'] = int(any_mask.sum())
        rows.append(row)
        rgb = np.frombuffer(node.rgb.data, np.uint8).reshape(
            node.rgb.height, node.rgb.step)[:, :node.rgb.width * 3].reshape(
            node.rgb.height, node.rgb.width, 3)
        if node.rgb.encoding == 'rgb8':
            rgb = rgb[:, :, ::-1]
        h, w = rgb.shape[:2]
        small = cv2.resize(rgb, (640, int(640 * h / w)))
        cv2.imwrite(str(out / f'{args.object}_{args.condition}_{pid}_rgb.jpg'),
                    small, [cv2.IMWRITE_JPEG_QUALITY, 85])
        vis = small.copy()
        mk = cv2.resize(any_mask.astype(np.uint8), (vis.shape[1],
                                                    vis.shape[0])) > 0
        vis[mk] = (0.4 * vis[mk] + 0.6 * np.array([0, 0, 255])).astype(
            np.uint8)
        cv2.imwrite(str(out / f'{args.object}_{args.condition}_{pid}_gt.jpg'),
                    vis, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if args.save_depth_dir:
            save_depth(node, args, pid)
        print(row, flush=True)

    node.set_state(2)
    with open(out / f'{args.object}_{args.condition}_start_frames.csv', 'w',
              newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
