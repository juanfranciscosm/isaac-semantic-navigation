#!/usr/bin/env python3
"""
Geometric visibility of the target in the first camera frame of each
episode (2026-12-02, fairness review point 4a).

Five objects (chair, computer, door, drinks_machine, medical_bag) carry no
semantic label in their USD, so /instance_segmentation has no pixels for
them (the runner's own mask_* fields are empty for them too). For every
saved start frame (<scene>_<P>_{depth.npz,camera.json}, written by
container/start_frame_probe.py --save-depth-dir) this script counts the
pixels whose depth back-projects (K of /camera_info, World<-Camera =
World<-base_link . (odom<-base_link)^-1 . odom<-Camera) inside a GT bbox of
the object: 2 cm margin, 3 cm above the bbox floor (same `inside` as
vlmaps_coverage.py). Anything else that lies inside the bbox counts too, so
it is an upper bound; for the 5 labelled objects it is compared with the
instance-segmentation count of the start-frame CSV.

    python3 tools/analysis/start_frame_geometric.py [--frames-dir D ...]
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import yaml
from scipy.spatial.transform import Rotation

EV = Path(__file__).resolve().parents[2] / 'evaluation'
SFV = EV / 'automation' / 'diagnostics' / 'start_frame_visibility'


def inside(points, b, margin_xy, margin_top, raise_bottom):
    """Same test as vlmaps_coverage.inside (copied: that module imports
    the fork, which needs the vlmaps env)."""
    x, y, z = points
    return ((x >= b['xmin'] - margin_xy) & (x <= b['xmax'] + margin_xy)
            & (y >= b['ymin'] - margin_xy) & (y <= b['ymax'] + margin_xy)
            & (z >= b['zmin'] + raise_bottom) & (z <= b['zmax'] + margin_top))


def mat(d):
    T = np.eye(4)
    T[:3, :3] = Rotation.from_quat(d['xyzw']).as_matrix()
    T[:3, 3] = d['xyz']
    return T


def count(depth_npz, cam_json, gt):
    c = json.load(open(cam_json))
    dep = np.load(depth_npz)['depth']
    H, W = dep.shape
    K = np.array(c['K']).reshape(3, 3)
    w_cam = (mat(c['world_base_link'])
             @ np.linalg.inv(mat(c['tf_odom_base_link']))
             @ mat(c['tf_odom_camera']))
    v, u = np.mgrid[0:H, 0:W]
    z = dep.reshape(-1)
    ok = np.isfinite(z) & (z > 0.1)
    x = (u.reshape(-1) - K[0, 2]) * z / K[0, 0]
    y = (v.reshape(-1) - K[1, 2]) * z / K[1, 1]
    pw = w_cam[:3, :3] @ np.stack([x, y, z]) + w_cam[:3, 3:4]
    res = {}
    any_m = np.zeros(z.shape, bool)
    for name, inst in gt['instances'].items():
        m = inside(pw, inst['bounds'], margin_xy=0.02, margin_top=0.02,
                   raise_bottom=0.03) & ok
        res[name] = int(m.sum())
        any_m |= m
    res['_any'] = int(any_m.sum())
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frames-dir', nargs='+', default=[
        str(Path.home() / 'vlmaps_data_diagnostics' / 'start_frames')])
    ap.add_argument('--out', default=str(SFV / 'start_frames_geometric.csv'))
    args = ap.parse_args()
    rows = []
    for csv_path in sorted(SFV.glob('*/*_start_frames.csv')):
        for r in csv.DictReader(open(csv_path)):
            scene = f'{r["object"]}_{r["condition"]}'
            pid = r['position_id']
            files = [(Path(d) / f'{scene}_{pid}_depth.npz',
                      Path(d) / f'{scene}_{pid}_camera.json')
                     for d in args.frames_dir]
            files = [f for f in files if f[0].exists() and f[1].exists()]
            gt = yaml.safe_load(open(EV / 'config'
                                     / f'{r["object"]}_ground_truth.yaml'))
            row = {'object': r['object'], 'condition': r['condition'],
                   'position_id': pid,
                   'expected_instance': r['expected_instance'],
                   'seg_px_expected': int(r['px_expected']),
                   'seg_px_any': int(r['px_any'])}
            if files:
                g = count(*files[0], gt)
                row['geo_px_expected'] = g[r['expected_instance']]
                row['geo_px_any'] = g['_any']
            else:
                row['geo_px_expected'] = row['geo_px_any'] = ''
            rows.append(row)
    with open(args.out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        if r['geo_px_any'] != '':
            print(r)
    print(f'Saved: {args.out}')


if __name__ == '__main__':
    main()
