#!/usr/bin/env python3
"""
Exact-GT renderer for the 2D segmentation test (2026-12-02). Runs inside
the ROS 2 Jazzy container while Isaac plays the scene (no Nav2, no
perception, no runner).

The depth + bbox GT of tools/analysis/lseg_2d_probe.py `select` picks up
whatever lies inside a GT bbox (a forklift parked in front of the shelf,
the wall behind a wall-mounted panel, a bag in front of a door), so this
script re-renders dense mapping views and takes the GT from
/instance_segmentation instead.

For each pose of --poses (JSON list of {name, x, y, z, qx, qy, qz, qw}:
World pose of /World/jackal_basic/base_link, i.e. the actual pose logged
while the dense dataset was captured): PAUSED -> set_entity_state -> PLAYING
-> settle (sim time) -> first /instance_segmentation, /rgb and /depth with
stamp after the settle. GT pixels = every /semantic_labels id whose label
path is a GT `entity` of the object or below it (the runner's matching),
union over the object's GT instances.

Output in --out-dir: render_<name>.png (full-res RGB), exact_<name>.png
(GT mask) and renders.csv (GT px, median depth of the GT pixels, World
pose read back after the frame).

    python3 pose_render_probe.py --object chair --poses P.json --out-dir D
"""

import argparse
import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import rclpy
import yaml
from simulation_interfaces.srv import GetEntityState

sys.path.insert(0, str(Path(__file__).resolve().parent))
from start_frame_probe import (CONFIG, ROBOT, Probe,  # noqa: E402
                               decode_32sc1, label_strings, stamp_ns)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--object', required=True)
    ap.add_argument('--poses', required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--settle', type=float, default=1.0)
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    poses = json.load(open(args.poses))
    with open(CONFIG / f'{args.object}_ground_truth.yaml') as f:
        gt = yaml.safe_load(f)

    rclpy.init()
    node = Probe()
    if not node.spin_until(lambda: bool(node.labels), 60.0):
        raise SystemExit('no /semantic_labels')
    entities = [inst['entity'] for inst in gt['instances'].values()]

    rows = []
    for p in poses:
        node.set_state(2)
        node.teleport(p)
        node.set_state(1)
        t0 = node.now_ns()
        node.spin_until(lambda: node.now_ns() - t0 >= args.settle * 1e9,
                        120.0)
        t_settle = node.now_ns()
        node.seg = node.rgb = node.depth = None
        ok = node.spin_until(
            lambda: all(m is not None and stamp_ns(m) >= t_settle
                        for m in (node.seg, node.rgb, node.depth)), 60.0)
        if not ok:
            raise SystemExit(f'{p["name"]}: no frame after settle')
        seg = decode_32sc1(node.seg)
        ids = [int(k) for k, v in node.labels.items()
               if k.lstrip('-').isdigit() and any(
                   s == e or s.startswith(e + '/')
                   for e in entities for s in label_strings(v))]
        mask = np.isin(seg, ids) if ids else np.zeros(seg.shape, bool)
        m = node.depth
        dep = np.frombuffer(m.data, np.float32).reshape(
            m.height, m.step // 4)[:, :m.width]
        rgb = np.frombuffer(node.rgb.data, np.uint8).reshape(
            node.rgb.height, node.rgb.step)[:, :node.rgb.width * 3].reshape(
            node.rgb.height, node.rgb.width, 3)
        if node.rgb.encoding == 'rgb8':
            rgb = rgb[:, :, ::-1]
        cv2.imwrite(str(out / f'render_{p["name"]}.png'), rgb)
        cv2.imwrite(str(out / f'exact_{p["name"]}.png'),
                    mask.astype(np.uint8) * 255)
        r = GetEntityState.Request()
        r.entity = ROBOT
        st = node.call(node.get_ent, r).state.pose
        d = dep[mask]
        d = d[np.isfinite(d) & (d > 0)]
        row = {'name': p['name'], 'gt_px': int(mask.sum()),
               'gt_median_depth_m': (round(float(np.median(d)), 3)
                                     if d.size else ''),
               'req_x': p['x'], 'req_y': p['y'],
               'got_x': round(st.position.x, 4),
               'got_y': round(st.position.y, 4)}
        rows.append(row)
        print(row, flush=True)

    node.set_state(2)
    with open(out / 'renders.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
