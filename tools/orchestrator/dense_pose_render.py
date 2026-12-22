#!/usr/bin/env python3
"""
Exact-GT frame selection for the 2D segmentation test (2026-12-02).

The depth + bbox GT of tools/analysis/lseg_2d_probe.py `select` is
contaminated for several objects (other objects or the wall inside the GT
bbox). This driver re-renders dense mapping views in Isaac (same USD as the
evaluation) and takes the GT from /instance_segmentation:

 1. Candidates per I0 scene: dense frames whose camera frustum (60 x 36 deg,
    K of the Jackal camera) contains a corner or the centre of a GT bbox of
    the object, 0.3 m in front of the camera or more; the --n-candidates
    nearest by camera-to-bbox distance. The base_link World pose of each
    frame is the actual pose logged during the dense capture
    (evaluation/automation/dense/frames/<scene>_mapping_world_odom_poses.csv).
 2. Isaac + container/pose_render_probe.py renders them (RGB, exact GT
    mask, depth). chair, computer, door, drinks_machine and medical_bag
    have no semantic label in their USD; for them the GT prims are
    labelled in memory in the render session (isaac_label_prims.py), the
    USD file is never modified.
 3. Per object: the 3 renders with >= --min-gt-px exact GT pixels and the
    smallest median depth of those pixels -> frames.json (same schema as
    lseg_2d_probe.py, so its `lseg` / `compose` modes and
    container/clipseg_2d_probe.py run unchanged on --out-dir). The mean
    absolute RGB difference between the render and the dense frame is
    recorded as a check that the view is the same.

Writes only under evaluation/automation/diagnostics/lseg_2d_exact/.

    python3 tools/orchestrator/dense_pose_render.py
"""

import argparse
import csv
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import config  # noqa: E402
import ros_container  # noqa: E402
import scenes as scenes_mod  # noqa: E402
from isaac_session import IsaacSession  # noqa: E402

EV = config.EVALUATION
OUT = config.AUTOMATION / 'diagnostics' / 'lseg_2d_exact'
FRAMES = config.AUTOMATION / 'dense' / 'frames'
DATA = Path.home() / 'vlmaps_data_benchmark_dense'
OBJECTS = ['boxes', 'cargo_vehicle', 'chair', 'computer',
           'cylindrical_container', 'door', 'drinks_machine',
           'electrical_panel', 'extinguisher', 'medical_bag']
# no semantic label in their USD: their GT prims are labelled in memory for
# the render session (isaac_label_prims.py; the USD is never saved)
UNLABELLED = ['chair', 'computer', 'door', 'drinks_machine', 'medical_bag']
LABEL_SCRIPT = HERE / 'isaac_label_prims.py'
CAM_OFFSET = np.array([0.2494, 0.0, 0.2158])      # base_link -> Camera
HFOV = math.atan(640 / 1108.5125)
VFOV = math.atan(360 / 1108.5125)
BASE_Z = 0.0635


def candidates(obj, n):
    gt = yaml.safe_load(open(EV / 'config' / f'{obj}_ground_truth.yaml'))
    pts, boxes = [], []
    for inst in gt['instances'].values():
        b = inst['bounds']
        lo = np.array([b['xmin'], b['ymin'], b['zmin']])
        hi = np.array([b['xmax'], b['ymax'], b['zmax']])
        boxes.append((lo, hi))
        for c in range(8):
            pts.append(np.where([c & 1, c & 2, c & 4], hi, lo))
        pts.append((lo + hi) / 2)
    pts = np.array(pts)
    rows = list(csv.DictReader(open(
        FRAMES / f'{obj}_I0_mapping_world_odom_poses.csv')))
    cand = []
    for r in rows:
        x, y = float(r['actual_x']), float(r['actual_y'])
        yaw = math.radians(float(r['actual_yaw_deg']))
        c, s = math.cos(yaw), math.sin(yaw)
        cam = np.array([x, y, BASE_Z]) + np.array(
            [c * CAM_OFFSET[0], s * CAM_OFFSET[0], CAM_OFFSET[2]])
        d = pts - cam
        fwd = c * d[:, 0] + s * d[:, 1]
        left = -s * d[:, 0] + c * d[:, 1]
        up = d[:, 2]
        ok = (fwd > 0.3) & (np.abs(np.arctan2(left, fwd)) < HFOV) & (
            np.abs(np.arctan2(up, fwd)) < VFOV)
        if not ok.any():
            continue
        dist = min(float(np.linalg.norm(np.maximum(lo - cam, 0)
                                        + np.maximum(cam - hi, 0)))
                   for lo, hi in boxes)
        q = (0.0, 0.0, math.sin(yaw / 2), math.cos(yaw / 2))
        cand.append((dist, {'name': r['frame'], 'x': x, 'y': y, 'z': BASE_Z,
                            'qx': q[0], 'qy': q[1], 'qz': q[2],
                            'qw': q[3]}))
    cand.sort(key=lambda t: t[0])
    return [p for _, p in cand[:n]], len(cand)


def render(scene, poses_json, out_dir, log_dir):
    extra = []
    if scene.object_name in UNLABELLED:
        gt = yaml.safe_load(open(EV / 'config' /
                                 f'{scene.object_name}_ground_truth.yaml'))
        prims = ','.join(i['entity'] for i in gt['instances'].values())
        extra = ['--exec', f'{LABEL_SCRIPT} --label {scene.object_name} '
                           f'--prims {prims}']
    for attempt in (1, 2):
        session = IsaacSession(
            scene, log_dir / f'{scene.name}_isaac_{attempt}.log',
            extra_args=extra)
        try:
            session.start()
            code = ros_container.run_in_container(
                'poserender', scene.name,
                ['python3',
                 str(config.CONTAINER_TOOLS / 'pose_render_probe.py'),
                 '--object', scene.object_name, '--poses', str(poses_json),
                 '--out-dir', str(out_dir)],
                log_dir / f'{scene.name}_probe_{attempt}.log', 1200)
        except Exception as error:
            print(f'{scene.name}: intento {attempt}: {error}', flush=True)
            code = -1
        finally:
            session.stop()
        if code == 0 and (out_dir / 'renders.csv').exists():
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--n-candidates', type=int, default=30)
    ap.add_argument('--min-gt-px', type=int, default=2000)
    ap.add_argument('--n-frames', type=int, default=3)
    args = ap.parse_args()
    config.RUNTIME_DIR = OUT / 'runtime'
    log_dir = OUT / 'logs'
    log_dir.mkdir(parents=True, exist_ok=True)
    chosen, stats = [], []
    for obj in OBJECTS:
        scene = scenes_mod.parse_scenarios(f'{obj}_I0')[0]
        sdir = OUT / scene.name
        sdir.mkdir(parents=True, exist_ok=True)
        if not (sdir / 'renders.csv').exists():
            poses, n_view = candidates(obj, args.n_candidates)
            pj = sdir / 'poses.json'
            json.dump(poses, open(pj, 'w'), indent=1)
            print(f'{scene.name}: {n_view} frames con bbox en el FOV, '
                  f'se renderizan {len(poses)}', flush=True)
            if not render(scene, pj, sdir, log_dir):
                print(f'{scene.name}: FALLO', flush=True)
                continue
        rows = list(csv.DictReader(open(sdir / 'renders.csv')))
        ok = sorted(((float(r['gt_median_depth_m']), r) for r in rows
                     if int(r['gt_px']) >= args.min_gt_px
                     and r['gt_median_depth_m'] != ''),
                    key=lambda t: (t[0], t[1]['name']))
        stats.append({'scene': scene.name, 'rendered': len(rows),
                      'with_gt_ge_min_px': len(ok)})
        dense_rgb = sorted((DATA / scene.name / 'rgb').glob('*.png'))
        for med, r in ok[:args.n_frames]:
            k = int(r['name'])
            ren = cv2.imread(str(sdir / f'render_{r["name"]}.png'))
            den = cv2.imread(str(dense_rgb[k]))
            mad = (float(np.abs(ren.astype(int) - den.astype(int)).mean())
                   if den is not None and den.shape == ren.shape else '')
            chosen.append({
                'object': obj, 'scene': scene.name, 'frame': k,
                'rgb': str(sdir / f'render_{r["name"]}.png'),
                'gt_png': str(sdir / f'exact_{r["name"]}.png'),
                'gt_px': int(r['gt_px']), 'gt_median_depth_m': med,
                'dense_rgb': str(dense_rgb[k]),
                'render_vs_dense_rgb_mad': (round(mad, 2) if mad != ''
                                            else '')})
            print(chosen[-1], flush=True)
    with open(OUT / 'frames.json', 'w') as f:
        json.dump(chosen, f, indent=1)
    with open(OUT / 'frames_selection.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(stats[0]))
        w.writeheader()
        w.writerows(stats)


if __name__ == '__main__':
    main()
