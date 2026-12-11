#!/usr/bin/env python3
"""
Breakdown of the SELECTED VLMaps instances of one scene, from the output
of vlmaps_instance_attribution.py (instances.csv, instance_<i>_voxels_world.npy,
root_prims.yaml in --case-dir). Each voxel of a selected instance gets one
label, in this priority (last wins):

  floor          z <= 0.1 m
  wall           x >= --wall-x (the east wall of Simple_Warehouse is at
                 x = 9.41; only meaningful for props along that wall)
  high           z > 2.1 m and not wall
  <root prim>    inside the +-0.6 m footprint of a root-layer prim, 0.1 < z <= 2.1
  GT <instance>  inside a GT bbox of the target object (+0.05 m)
  rest           none of the above

and, per episode, the target point (median of the instance, as in the
fork's localize) in World with its 2D distance to each GT bbox.

Runs in the `vlmaps` env (world_from_odom imports vlmaps_coverage):

    python tools/analysis/vlmaps_instance_breakdown.py --scene chair_I0 \
        --case-dir <dir> --targets <targets yaml> --frames-dir <frames dir>
"""

import argparse
import csv
import sys
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vlmaps_coverage import world_from_odom  # noqa: E402

CONFIG = Path.home() / 'indoor' / 'evaluation' / 'config'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scene', required=True)
    ap.add_argument('--case-dir', required=True)
    ap.add_argument('--targets', required=True)
    ap.add_argument('--frames-dir', required=True)
    ap.add_argument('--wall-x', type=float, default=9.0)
    args = ap.parse_args()
    d = Path(args.case_dir)
    obj = args.scene.rsplit('_', 1)[0]
    with open(CONFIG / f'{obj}_ground_truth.yaml', encoding='utf-8') as f:
        gt = yaml.safe_load(f)['instances']
    with open(d / 'root_prims.yaml', encoding='utf-8') as f:
        prims = yaml.safe_load(f)['prims']
    with open(args.targets, encoding='utf-8') as f:
        tg = yaml.safe_load(f)
    w_o = world_from_odom(args.scene, Path(args.frames_dir))
    with open(d / 'instances.csv', newline='', encoding='utf-8') as f:
        insts = list(csv.DictReader(f))

    out = []
    print(f"{args.scene} query={tg['query']} positives={tg['positive_voxels']}"
          f" instances={len(insts)}")
    for r in insts:
        if not r['selected_by']:
            continue
        pw = np.load(d / f"instance_{r['instance']}_voxels_world.npy")
        n = len(pw)
        x, y, z = pw.T
        lab = np.array(['rest'] * n, dtype=object)
        lab[z <= 0.1] = 'floor'
        lab[x >= args.wall_x] = 'wall'
        lab[(z > 2.1) & (x < args.wall_x)] = 'high'
        for p in prims:
            b = p['world_bounds_xy']
            s = ((x >= b[0]) & (x <= b[2]) & (y >= b[1]) & (y <= b[3])
                 & (z > 0.1) & (z <= 2.1) & (lab == 'rest'))
            lab[s] = p['path'].split('/')[2]
        for k, g in gt.items():
            bb, mg = g['bounds'], 0.05
            s = ((x >= bb['xmin'] - mg) & (x <= bb['xmax'] + mg)
                 & (y >= bb['ymin'] - mg) & (y <= bb['ymax'] + mg)
                 & (z <= bb['zmax'] + mg))
            lab[s] = 'GT ' + k
        u, c = np.unique(lab, return_counts=True)
        print(f"instance {r['instance']} voxels={n} selected_by="
              f"{r['selected_by']} x[{x.min():.2f}, {x.max():.2f}] "
              f"y[{y.min():.2f}, {y.max():.2f}]")
        for name, cnt in sorted(zip(u, c), key=lambda t: -t[1]):
            print(f'  {name:28s} {cnt:5d} {100 * cnt / n:5.1f} %')
            out.append({'instance': r['instance'], 'label': name,
                        'voxels': int(cnt),
                        'percent': round(100 * cnt / n, 1)})
    with open(d / 'selected_breakdown.csv', 'w', newline='',
              encoding='utf-8') as f:
        wr = csv.DictWriter(f, fieldnames=list(out[0]))
        wr.writeheader()
        wr.writerows(out)

    ep = []
    for pk, e in sorted(tg['episodes'].items()):
        t = w_o @ np.array([e['target']['x'], e['target']['y'],
                            e['target']['z'], 1.0])
        row = {'position': pk, 'instance': e['selected_instance'],
               'target_world_x': round(float(t[0]), 2),
               'target_world_y': round(float(t[1]), 2),
               'target_world_z': round(float(t[2]), 2)}
        for k, g in gt.items():
            bb = g['bounds']
            dx = max(bb['xmin'] - t[0], 0, t[0] - bb['xmax'])
            dy = max(bb['ymin'] - t[1], 0, t[1] - bb['ymax'])
            row[f'dist2d_to_{k}_m'] = round(float(np.hypot(dx, dy)), 2)
        ep.append(row)
        print(' ', row)
    with open(d / 'selected_targets_world.csv', 'w', newline='',
              encoding='utf-8') as f:
        wr = csv.DictWriter(f, fieldnames=list(ep[0]))
        wr.writeheader()
        wr.writerows(ep)


if __name__ == '__main__':
    main()
