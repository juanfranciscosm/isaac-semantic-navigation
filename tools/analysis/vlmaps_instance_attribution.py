#!/usr/bin/env python3
"""
Diagnostic: what lies under each VLMaps instance of a localize result.

Recomputes, on CPU, exactly the localization of vlmaps_localize.py
([query, "other"] indexing with the fork's VLMap.index_map, the fork's
connected_components + merge_components) for one scene and query, so that
ALL instances are available (the targets YAML keeps only the selected
ones), and checks that the positive-voxel count equals the one of the
targets YAML. Then, per instance:

  - World extent (mapping World<-odom of the session), voxels inside the
    GT bbox of the target object, voxels inside the footprint of every
    prim placed in the ROOT layer of the scene USD (pxr.Sdf only: no
    composition, so no asset resolution and no Omniverse cache use);
  - the dataset frame that sees most of its voxels (projection with the
    camera pose of poses.txt, z-test against the depth image), saved as a
    PNG with the visible voxels drawn on the RGB.

Runs in the `vlmaps` env with cwd = the fork repo, CPU only:

    CUDA_VISIBLE_DEVICES= python ~/indoor/tools/analysis/vlmaps_instance_attribution.py \
        --scene boxes_I0 --query box --data-root ~/vlmaps_data_benchmark_dense \
        --frames-dir ~/indoor/evaluation/automation/dense/frames \
        --targets ~/indoor/evaluation/vlmaps_targets_dense/B/boxes_I0.yaml \
        --root-prims <yaml from usd_root_prims.py> --out-dir <dir>
"""

import argparse
import csv
import sys
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.cwd() / 'tools'))
sys.path.insert(0, str(Path.home() / 'indoor' / 'tools' / 'analysis'))
import clip  # noqa: E402
import localize_vlmaps_target as fork  # noqa: E402
import vlmaps.utils.clip_utils as clip_utils  # noqa: E402
from vlmaps.map.vlmap import VLMap  # noqa: E402
from vlmaps.utils.mapping_utils import (  # noqa: E402
    cvt_pose_vec2tf, load_depth_npy)
from vlmaps_coverage import calib, inside, world_from_odom  # noqa: E402
import cv2  # noqa: E402
cv2.setNumThreads(0)
import torch  # noqa: E402

CONFIG = Path.home() / 'indoor' / 'evaluation' / 'config'


def get_text_feats_cpu(in_text, clip_model, clip_feat_dim, batch_size=64):
    """clip_utils.get_text_feats has no CPU branch; same code on CPU."""
    tokens = clip.tokenize(in_text)
    out = np.zeros((len(in_text), clip_feat_dim), dtype=np.float32)
    for i in range(0, len(tokens), batch_size):
        with torch.no_grad():
            f = clip_model.encode_text(tokens[i:i + batch_size]).float()
        f /= f.norm(dim=-1, keepdim=True)
        out[i:i + len(f)] = np.float32(f.cpu())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scene', required=True)
    ap.add_argument('--query', required=True)
    ap.add_argument('--data-root', required=True)
    ap.add_argument('--frames-dir', required=True)
    ap.add_argument('--targets', required=True)
    ap.add_argument('--root-prims', required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--merge-distance', type=float, default=2.0)
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    clip_utils.get_text_feats = get_text_feats_cpu

    d = Path(args.data_root) / args.scene
    cfg = fork.load_config(Path.cwd())
    vlmap = VLMap(cfg.map_config, data_dir=d)
    vlmap.load_map(d)
    vlmap._init_clip()
    mask = np.asarray(vlmap.index_map(args.query, with_init_cat=False))
    positive = np.flatnonzero(mask.reshape(-1))
    with open(args.targets, encoding='utf-8') as f:
        targets = yaml.safe_load(f)
    print(f'positive voxels CPU={len(positive)} '
          f'targets YAML={targets["positive_voxels"]}')

    grid = np.asarray(vlmap.grid_pos[positive], dtype=np.int32)
    metric = (np.asarray(vlmap.pcd_min, float)
              + grid.astype(float) * float(vlmap.cs))
    comps = fork.connected_components(metric, grid)
    insts = fork.merge_components(comps, args.merge_distance)
    print(f'components={len(comps)} instances={len(insts)} '
          f'(YAML {targets["component_count"]}/{targets["instance_count"]})')

    w_o = world_from_odom(args.scene, Path(args.frames_dir))
    obj = args.scene.rsplit('_', 1)[0]
    with open(CONFIG / f'{obj}_ground_truth.yaml', encoding='utf-8') as f:
        gt = yaml.safe_load(f)
    with open(args.root_prims, encoding='utf-8') as f:
        prims = yaml.safe_load(f)['prims']

    K = calib()
    poses = np.loadtxt(d / 'poses.txt', ndmin=2)
    depths = sorted((d / 'depth').glob('*.npy'))
    rgbs = sorted((d / 'rgb').glob('*.png'))
    rows = []
    for iid, inst in enumerate(insts):
        pts = inst['points']
        pw = (w_o[:3, :3] @ pts.T + w_o[:3, 3:4])
        np.save(out / f'instance_{iid}_voxels_world.npy', pw.T)
        row = {
            'instance': iid, 'voxels': len(pts),
            'selected_by': ','.join(sorted(
                p for p, e in targets['episodes'].items()
                if e['selected_instance'] == iid)),
            'world_center': [round(float(v), 2)
                             for v in np.median(pw, axis=1)],
            'world_min': [round(float(v), 2) for v in pw.min(axis=1)],
            'world_max': [round(float(v), 2) for v in pw.max(axis=1)],
        }
        for name, inst_gt in gt['instances'].items():
            row[f'in_gt_{name}'] = int(inside(
                pw, inst_gt['bounds'], margin_xy=vlmap.cs / 2,
                margin_top=vlmap.cs / 2, raise_bottom=0.0).sum())
        hits = []
        for p in prims:
            b = p['world_bounds_xy']
            sel = ((pw[0] >= b[0]) & (pw[0] <= b[2])
                   & (pw[1] >= b[1]) & (pw[1] <= b[3]))
            if sel.any():
                hits.append((int(sel.sum()), p['path']))
        row['root_prims_hit'] = '; '.join(
            f'{p} {n}' for n, p in sorted(hits, reverse=True)[:5])

        # best frame: most voxels in front, inside the image, z-test 10 cm
        homog = np.vstack([pts.T, np.ones(len(pts))])
        best = (0, None, None)
        for k, (pose, dp) in enumerate(zip(poses, depths)):
            cam = np.linalg.inv(cvt_pose_vec2tf(pose)) @ homog
            z = cam[2]
            front = z > 0.1
            if not front.any():
                continue
            uv = (K @ cam[:3, front]) / z[front]
            u, v = uv[0].round().astype(int), uv[1].round().astype(int)
            ok = (u >= 0) & (u < 1280) & (v >= 0) & (v < 720)
            if ok.sum() <= best[0]:
                continue
            depth = load_depth_npy(dp.as_posix())
            h, w = depth.shape
            ok &= (u < w) & (v < h)
            zz = z[front][ok]
            dd = depth[v[ok], u[ok]]
            vis = np.abs(dd - zz) < 0.10
            if vis.sum() > best[0]:
                best = (int(vis.sum()), k, (u[ok][vis], v[ok][vis]))
        row['best_frame'] = best[1]
        row['best_frame_visible_voxels'] = best[0]
        if best[1] is not None:
            img = cv2.imread(rgbs[best[1]].as_posix())
            over = img.copy()
            for uu, vv in zip(*best[2]):
                cv2.circle(over, (int(uu), int(vv)), 4, (0, 0, 255), -1)
            img = cv2.addWeighted(over, 0.55, img, 0.45, 0)
            name = out / f'instance_{iid}_frame_{best[1]:06d}.png'
            cv2.imwrite(name.as_posix(), img)
            cv2.imwrite((out / f'instance_{iid}_frame_{best[1]:06d}_raw.png')
                        .as_posix(), cv2.imread(rgbs[best[1]].as_posix()))
            row['image'] = name.name
        rows.append(row)
        print(row, flush=True)

    with open(out / 'instances.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(
            dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)
    print(out / 'instances.csv')


if __name__ == '__main__':
    main()
