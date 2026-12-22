#!/usr/bin/env python3
"""
2D test of LSeg (and CLIPSeg) on dense frames (2026-12-02): does the
open-vocabulary segmenter label the object's pixels, independently of the
3D map? Separates "LSeg does not recognise the object" from "the map
pipeline loses it".

Modes (run in the `vlmaps` env, cwd = the fork repo):

  select   for each object, the I0 dense dataset: GT pixels of every frame
           (depth back-projected with the camera pose and the World<-odom of
           the mapping session, a pixel is GT if its 3D point lies inside a
           GT bbox of the object; 2 cm margin, 3 cm above the bbox floor to
           drop the floor). Picks the N frames with the object in view
           (>= --min-gt-px GT pixels) whose GT pixels are closest (median
           depth). Writes frames.json and gt_<scene>_<frame>.png.
  lseg     LSeg pixel features of those frames with the fork's own
           get_lseg_feat (same model, checkpoint, 520/480 sizes as the map
           builder) and the fork's get_lseg_score:
             two-class  [query, other], protocols A and B (the map scoring)
             vocab      mp3dcat[1:-1] + benchmark names + other
                        (evaluation/config/vlmaps_vocabulary.yaml), argmax
                        = B name
           Per frame: % of GT pixels labelled as the object, % of the
           image labelled as the object, precision (positive pixels that
           are GT), winning vocabulary label inside the GT pixels.
           NOTE (2026-12-02): this depth + bbox GT also takes whatever
           else lies in the bbox (forklift in front of the shelf, wall and
           conduit around the fuse box, bag next to the door). The reported
           2D test uses tools/orchestrator/dense_pose_render.py instead
           (same dense views re-rendered, GT from /instance_segmentation)
           and runs `lseg` / `compose` on its out dir; the first
           selection is kept in diagnostics/lseg_2d/ for reference.
  compose  after container/clipseg_2d_probe.py: one panel per frame
           (RGB + GT outline | LSeg A | LSeg B | LSeg vocab | CLIPSeg).

    python ~/indoor/tools/analysis/lseg_2d_probe.py select --out-dir D
    python ~/indoor/tools/analysis/lseg_2d_probe.py lseg --out-dir D
    python ~/indoor/tools/analysis/lseg_2d_probe.py compose --out-dir D
"""

import argparse
import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import yaml

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.home() / 'indoor' / 'tools' / 'analysis'))
from vlmaps.utils.mapping_utils import (  # noqa: E402
    cvt_pose_vec2tf, depth2pc, load_depth_npy)
from vlmaps_coverage import calib, inside, world_from_odom  # noqa: E402

EV = Path.home() / 'indoor' / 'evaluation'
DATA = Path.home() / 'vlmaps_data_benchmark_dense'
FRAMES = EV / 'automation' / 'dense' / 'frames'
OBJECTS = ['boxes', 'cargo_vehicle', 'chair', 'computer',
           'cylindrical_container', 'door', 'drinks_machine',
           'electrical_panel', 'extinguisher', 'medical_bag']


def gt_mask(depth, pose, w_o, K, bounds_list):
    h, w = depth.shape
    pc, valid = depth2pc(depth, intr_mat=K, min_depth=0.1, max_depth=1e9)
    tf = w_o @ cvt_pose_vec2tf(pose)
    pw = tf[:3, :3] @ pc + tf[:3, 3:4]
    m = np.zeros(pc.shape[1], bool)
    for b in bounds_list:
        m |= inside(pw, b, margin_xy=0.02, margin_top=0.02,
                    raise_bottom=0.03)
    m &= valid & np.isfinite(pc[2])
    return m.reshape(h, w), pc[2].reshape(h, w)


def queries():
    with open(EV / 'config' / 'benchmark_prompts.yaml') as f:
        a = {k: v['prompt'] for k, v in yaml.safe_load(f)['objects'].items()}
    with open(EV / 'config' / 'vlmaps_protocols.yaml') as f:
        b = {k: v['query'] for k, v in
             yaml.safe_load(f)['protocols']['B']['queries'].items()}
    return a, b


def do_select(args):
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    K = calib()
    chosen = []
    stats_rows = []
    objects = args.objects.split(',') if args.objects else OBJECTS
    for obj in objects:
        scene = f'{obj}_I0'
        d = DATA / scene
        with open(EV / 'config' / f'{obj}_ground_truth.yaml') as f:
            gt = yaml.safe_load(f)
        bounds = [v['bounds'] for v in gt['instances'].values()]
        w_o = world_from_odom(scene, FRAMES)
        poses = np.loadtxt(d / 'poses.txt', ndmin=2)
        depths = sorted((d / 'depth').glob('*.npy'))
        cand = []
        for k, (pose, dp) in enumerate(zip(poses, depths)):
            m, z = gt_mask(load_depth_npy(dp.as_posix()), pose, w_o, K,
                           bounds)
            n = int(m.sum())
            if n >= args.min_gt_px:
                cand.append((float(np.median(z[m])), k, n))
        cand.sort()
        stats_rows.append({'scene': scene, 'frames': len(depths),
                           'frames_in_view': len(cand)})
        for med, k, n in cand[:args.n_frames]:
            m, _ = gt_mask(load_depth_npy(depths[k].as_posix()), poses[k],
                           w_o, K, bounds)
            png = out / f'gt_{scene}_{k:06d}.png'
            cv2.imwrite(str(png), m.astype(np.uint8) * 255)
            chosen.append({'object': obj, 'scene': scene, 'frame': k,
                           'rgb': str(sorted((d / 'rgb').glob('*.png'))[k]),
                           'gt_png': str(png), 'gt_px': n,
                           'gt_median_depth_m': round(med, 2)})
            print(chosen[-1], flush=True)
    with open(out / 'frames.json', 'w') as f:
        json.dump(chosen, f, indent=1)
    with open(out / 'frames_in_view.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(stats_rows[0]))
        w.writeheader()
        w.writerows(stats_rows)


def do_lseg(args):
    import torch
    import vlmaps.utils.clip_utils as clip_utils
    import clip
    from vlmaps.map.vlmap_builder_cam import VLMapBuilderCam
    from vlmaps.utils.index_utils import get_lseg_score
    from vlmaps.utils.lseg_utils import get_lseg_feat

    out = Path(args.out_dir)
    frames = json.load(open(out / 'frames.json'))
    a_q, b_q = queries()
    with open(EV / 'config' / 'vlmaps_vocabulary.yaml') as f:
        vocab = list(yaml.safe_load(f)['categories'])

    # same LSeg initialisation as the map builder (device from it)
    builder = VLMapBuilderCam.__new__(VLMapBuilderCam)
    model, transform, crop, base, mean, std = builder._init_lseg()
    device = builder.device
    clip_model, _ = clip.load('ViT-B/32', device=device)
    clip_model.eval()
    if device == 'cpu':
        def text_cpu(in_text, clip_model, clip_feat_dim, batch_size=64):
            tok = clip.tokenize(in_text)
            res = np.zeros((len(in_text), clip_feat_dim), np.float32)
            with torch.no_grad():
                f = clip_model.encode_text(tok).float()
            f /= f.norm(dim=-1, keepdim=True)
            res[:] = f.numpy()
            return res
        clip_utils.get_text_feats = text_cpu

    rows = []
    for fr in frames:
        bgr = cv2.imread(fr['rgb'])
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        H, W = rgb.shape[:2]
        gt = cv2.imread(fr['gt_png'], cv2.IMREAD_GRAYSCALE) > 0
        feats = get_lseg_feat(model, rgb, ['example'], transform, device,
                              crop, base, mean, std)   # 1, D, h, w
        _, D, h, w = feats.shape
        flat = feats[0].reshape(D, -1).T
        obj = fr['object']
        res = {}
        for name, labels, qi in (
                ('A', [a_q[obj]], 0), ('B', [b_q[obj]], 0),
                ('vocab', vocab, vocab.index(b_q[obj]))):
            sc = get_lseg_score(clip_model, labels, flat, D,
                                use_multiple_templates=True, add_other=True)
            lab = np.argmax(sc, axis=1).reshape(h, w)
            lab_full = cv2.resize(lab.astype(np.int32).astype(np.float32),
                                  (W, H), interpolation=cv2.INTER_NEAREST
                                  ).astype(np.int32)
            pos = lab_full == qi
            cv2.imwrite(str(out / f'lseg_{name}_{fr["scene"]}_'
                                  f'{fr["frame"]:06d}.png'),
                        pos.astype(np.uint8) * 255)
            res[name] = pos
            if name == 'vocab':
                names = vocab + ['other']
                ids, cnt = np.unique(lab_full[gt], return_counts=True)
                top = sorted(zip(cnt, ids), reverse=True)[:3]
                res['vocab_top'] = '; '.join(
                    f'{names[i]} {100 * c / gt.sum():.0f} %' for c, i in top)
        row = {k: fr[k] for k in ('object', 'scene', 'frame', 'gt_px',
                                  'gt_median_depth_m')}
        row['query_A'] = a_q[obj]
        row['query_B'] = b_q[obj]
        for name in ('A', 'B', 'vocab'):
            pos = res[name]
            row[f'lseg_{name}_recall_pct'] = round(
                100 * (pos & gt).sum() / gt.sum(), 1)
            row[f'lseg_{name}_image_pct'] = round(100 * pos.mean(), 1)
            row[f'lseg_{name}_precision_pct'] = (
                round(100 * (pos & gt).sum() / pos.sum(), 1)
                if pos.any() else '')
        row['lseg_vocab_top_in_gt'] = res['vocab_top']
        rows.append(row)
        print(row, flush=True)
    with open(out / 'lseg_2d.csv', 'w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)


def do_compose(args):
    out = Path(args.out_dir)
    frames = json.load(open(out / 'frames.json'))
    (out / 'panels').mkdir(exist_ok=True)
    for fr in frames:
        tag = f'{fr["scene"]}_{fr["frame"]:06d}'
        rgb = cv2.imread(fr['rgb'])
        gt = cv2.imread(fr['gt_png'], cv2.IMREAD_GRAYSCALE)
        tiles = []
        base = rgb.copy()
        cnts, _ = cv2.findContours(gt, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(base, cnts, -1, (0, 255, 255), 4)
        tiles.append(('RGB + GT', base))
        for name, f in (('LSeg A', f'lseg_A_{tag}.png'),
                        ('LSeg B', f'lseg_B_{tag}.png'),
                        ('LSeg vocab', f'lseg_vocab_{tag}.png'),
                        ('CLIPSeg', f'clipseg_{tag}.png')):
            p = out / f
            t = rgb.copy()
            if p.exists():
                m = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE) > 0
                t[m] = (0.45 * t[m] + 0.55 * np.array([0, 0, 255])
                        ).astype(np.uint8)
            cv2.drawContours(t, cnts, -1, (0, 255, 255), 3)
            tiles.append((name, t))
        small = []
        for name, t in tiles:
            s = cv2.resize(t, (480, 270))
            cv2.putText(s, name, (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                        (255, 255, 255), 2, cv2.LINE_AA)
            small.append(s)
        small.append(np.zeros_like(small[0]))
        panel = np.vstack([np.hstack(small[0:3]), np.hstack(small[3:6])])
        cv2.imwrite(str(out / 'panels' / f'{tag}.jpg'), panel,
                    [cv2.IMWRITE_JPEG_QUALITY, 85])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['select', 'lseg', 'compose'])
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--n-frames', type=int, default=3)
    ap.add_argument('--min-gt-px', type=int, default=1000)
    ap.add_argument('--objects', default=None,
                    help='comma list (select); default all ten')
    args = ap.parse_args()
    {'select': do_select, 'lseg': do_lseg, 'compose': do_compose}[
        args.mode](args)


if __name__ == '__main__':
    main()
