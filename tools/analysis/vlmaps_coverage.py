#!/usr/bin/env python3
"""
Diagnostic: how well the 24 mapping frames observe the target instance(s)
and how much of them ends up in the VLMap. CPU only; runs in the `vlmaps`
conda env with cwd = the fork repo (uses the builder's own functions, so
the geometry is the one the map was built with):

    CUDA_VISIBLE_DEVICES= python ~/indoor/tools/analysis/vlmaps_coverage.py \
        boxes_I0 cargo_vehicle_I0 ... [--out <csv>]

The datasets have no instance segmentation, so visibility is measured by
back-projecting EVERY depth pixel (vlmaps.utils.mapping_utils.depth2pc,
same intrinsics as vlmaps_jackal.yaml and the camera pose of poses.txt,
like VLMapBuilderCam.create_camera_map) and taking it to Isaac World with
the World<-odom of the mapping session (evaluation/automation/frames). A
pixel "sees" an instance when its 3D point lies inside the GT bbox of that
instance (<object>_ground_truth.yaml), with 2 cm of margin in x/y and on
top, and the bottom raised by 2 cm so the floor under the object is not
counted. Depth points are visible surface points, so occluded parts of the
bbox are not counted.

Per scene and target instance (the instances expected for P1-P4):
  frames_seen        frames with >= 1 pixel on the instance (depth <= 10 m,
                     the builder's max_depth)
  frames_seen_any    same without the 10 m limit
  pixels             pixels on the instance over the 24 frames (<= 10 m)
  sampled_expected   pixels / depth_sample_rate (100): points the builder
                     fuses on average (it keeps a random 1 % per frame)
  min_range_m, median_range_m
                     camera distance of those pixels
  alpha_median       exp(-d^2 / 1.2) at the median range (ConceptFusion
                     weight of the builder)
  map_voxels         voxels of vlmaps_cam.h5df inside the bbox (+cs/2)
  map_weight_median, map_feat_norm_median of those voxels
"""

import argparse
import csv
import math
import sys
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path.cwd()))
from vlmaps.map.vlmap_builder_cam import VLMapBuilderCam  # noqa: E402
from vlmaps.utils.mapping_utils import (  # noqa: E402
    cvt_pose_vec2tf, depth2pc, load_depth_npy)

INDOOR = Path.home() / 'indoor'
DATA = Path.home() / 'vlmaps_data_benchmark'
FRAMES = INDOOR / 'evaluation' / 'automation' / 'frames'
CONFIG = INDOOR / 'evaluation' / 'config'
DEPTH_SAMPLE_RATE = 100
MAX_DEPTH = 10.0
MARGIN = 0.02


def world_from_odom(scene, frames_dir=None):
    with open((frames_dir or FRAMES) / f'{scene}_mapping_world_odom.yaml',
              encoding='utf-8') as f:
        w = yaml.safe_load(f)['world_from_odom']
    c, s = math.cos(w['yaw']), math.sin(w['yaw'])
    m = np.eye(4)
    m[:3, :3] = [[c, -s, 0], [s, c, 0], [0, 0, 1]]
    m[:3, 3] = [w['x'], w['y'], w['z']]
    return m


def inside(points, b, margin_xy=MARGIN, margin_top=MARGIN,
           raise_bottom=MARGIN):
    x, y, z = points
    return ((x >= b['xmin'] - margin_xy) & (x <= b['xmax'] + margin_xy)
            & (y >= b['ymin'] - margin_xy) & (y <= b['ymax'] + margin_xy)
            & (z >= b['zmin'] + raise_bottom) & (z <= b['zmax'] + margin_top))


def calib():
    with open(Path.cwd() / 'config' / 'map_config' / 'vlmaps_jackal.yaml',
              encoding='utf-8') as f:
        return np.array(yaml.safe_load(f)['cam_calib_mat']).reshape(3, 3)


def scene_coverage(scene, K, data=None, frames_dir=None):
    data = data or DATA
    obj = scene.rsplit('_', 1)[0]
    with open(CONFIG / f'{obj}_ground_truth.yaml', encoding='utf-8') as f:
        gt = yaml.safe_load(f)
    targets = sorted({v['instance'] for v in
                      gt['expected_nearest_instance'].values()})
    d = data / scene
    w_o = world_from_odom(scene, frames_dir)
    poses = np.loadtxt(d / 'poses.txt', ndmin=2)
    depths = sorted((d / 'depth').glob('*.npy'))

    acc = {t: {'frames': 0, 'frames_any': 0, 'pixels': 0, 'ranges': []}
           for t in targets}
    for pose, dpath in zip(poses, depths):
        depth = load_depth_npy(dpath.as_posix())
        pc, _ = depth2pc(depth, intr_mat=K, min_depth=0.1, max_depth=1e9)
        valid = np.isfinite(pc[2]) & (pc[2] > 0.1)
        pc = pc[:, valid]
        rng = np.linalg.norm(pc, axis=0)
        tf = w_o @ cvt_pose_vec2tf(pose)
        pw = tf[:3, :3] @ pc + tf[:3, 3:4]
        near = pc[2] < MAX_DEPTH
        for t in targets:
            sel = inside(pw, gt['instances'][t]['bounds'])
            if sel.any():
                acc[t]['frames_any'] += 1
            sel &= near
            if sel.any():
                acc[t]['frames'] += 1
                acc[t]['pixels'] += int(sel.sum())
                acc[t]['ranges'].append(rng[sel])

    (_, grid_feat, grid_pos, weight, _, _, pcd_min, _, cs) = \
        VLMapBuilderCam.load_3d_map(d / 'vlmap_cam' / 'vlmaps_cam.h5df')
    vox = np.asarray(pcd_min, float) + np.asarray(grid_pos, float) * cs
    vox_w = (w_o[:3, :3] @ vox.T) + w_o[:3, 3:4]
    # float64: in float32 the squares of ~1e-20 components underflow to 0
    norms = np.linalg.norm(np.asarray(grid_feat, dtype=np.float64), axis=1)

    rows = []
    for t in targets:
        a = acc[t]
        r = np.concatenate(a['ranges']) if a['ranges'] else np.array([])
        sel = inside(vox_w, gt['instances'][t]['bounds'],
                     margin_xy=cs / 2, margin_top=cs / 2, raise_bottom=0.0)
        med = float(np.median(r)) if r.size else float('nan')
        rows.append({
            'scene': scene, 'instance': t,
            'positions': ','.join(sorted(
                p for p, v in gt['expected_nearest_instance'].items()
                if v['instance'] == t)),
            'frames_seen': a['frames'], 'frames_seen_any': a['frames_any'],
            'pixels': a['pixels'],
            'sampled_expected': round(a['pixels'] / DEPTH_SAMPLE_RATE, 1),
            'min_range_m': round(float(r.min()), 2) if r.size else '',
            'median_range_m': round(med, 2) if r.size else '',
            'alpha_median': (f'{math.exp(-med * med / 1.2):.2e}'
                             if r.size else ''),
            'map_voxels': int(sel.sum()),
            'map_weight_median': (f'{np.median(weight[sel]):.2e}'
                                  if sel.any() else ''),
            'map_feat_norm_median': (f'{np.median(norms[sel]):.2e}'
                                     if sel.any() else ''),
        })
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('scenes', nargs='+')
    parser.add_argument('--data-root', default=str(DATA))
    parser.add_argument('--frames-dir', default=str(FRAMES))
    parser.add_argument('--out', default=str(
        INDOOR / 'evaluation' / 'automation' / 'diagnostics'
        / 'vlmaps_coverage' / 'coverage.csv'))
    args = parser.parse_args()
    K = calib()
    rows = []
    for scene in args.scenes:
        data, frames_dir = Path(args.data_root), Path(args.frames_dir)
        if not (data / scene / 'vlmap_cam' / 'vlmaps_cam.h5df').exists():
            print(f'{scene}: sin mapa, se omite', flush=True)
            continue
        for row in scene_coverage(scene, K, data, frames_dir):
            rows.append(row)
            print(' '.join(f'{k}={v}' for k, v in row.items()), flush=True)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(out)


if __name__ == '__main__':
    main()
