#!/usr/bin/env python3
"""
Diagnostic (no effect on the benchmark): for fixed VLMaps queries, the
per-voxel cosine margin score(query) - score("other") of the published
index_map (multiple templates, add_other) inside the GT bboxes (+10 cm,
mapping World<-odom) and elsewhere, plus the feature norm. Runs in the
`vlmaps` conda env with cwd = fork repo:

    python vlmaps_query_margins.py "scene:query1|query2" ...

Only the protocol A/B queries are meant to be passed (no name tuning).
"""

import math
import sys
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, 'tools')
import localize_vlmaps_target as fork
from vlmaps.map.vlmap import VLMap
from vlmaps.utils.index_utils import get_lseg_score
IND = Path.home()/'indoor'
cfg = fork.load_config(Path.cwd())
first = True
for scene, obj, queries in [(a.split(':')[0], a.split(':')[0].rsplit('_',1)[0], a.split(':')[1].split('|')) for a in sys.argv[1:]]:
    d = Path.home()/'vlmaps_data_benchmark'/scene
    vm = VLMap(cfg.map_config, data_dir=d); vm.load_map(d)
    if first: vm._init_clip(); clip = vm.clip_model; dim = vm.clip_feat_dim; first=False
    m = yaml.safe_load(open(IND/'evaluation/automation/frames'/f'{scene}_mapping_world_odom.yaml'))['world_from_odom']
    gt = yaml.safe_load(open(IND/'evaluation/config'/f'{obj}_ground_truth.yaml'))
    pos = np.asarray(vm.pcd_min, float) + np.asarray(vm.grid_pos, float)*float(vm.cs)
    c, s = math.cos(m['yaw']), math.sin(m['yaw'])
    wx = m['x'] + c*pos[:,0] - s*pos[:,1]; wy = m['y'] + s*pos[:,0] + c*pos[:,1]; wz = pos[:,2]
    inside = np.zeros(len(pos), bool)
    for inst in gt['instances'].values():
        b = inst['bounds']; mg = 0.10
        inside |= (wx>=b['xmin']-mg)&(wx<=b['xmax']+mg)&(wy>=b['ymin']-mg)&(wy<=b['ymax']+mg)&(wz>=b['zmin']-mg)&(wz<=b['zmax']+mg)
    feat = np.asarray(vm.grid_feat)
    norms = np.linalg.norm(feat, axis=1)
    feat = feat / np.maximum(norms, 1e-30)[:, None]
    print(f'== {scene}: voxels={len(pos)} in_gt={inside.sum()} feat_norm median={np.median(norms):.3g} in_gt={np.median(norms[inside]) if inside.any() else float("nan"):.3g}')
    for q in queries:
        sc = get_lseg_score(clip, [q], feat, dim, use_multiple_templates=True, add_other=True)
        mar = sc[:,0]-sc[:,1]
        pos_n = int((np.argmax(sc,1)==0).sum()); pin = int(((np.argmax(sc,1)==0)&inside).sum())
        print(f'  {q!r}: positives={pos_n} (in_gt {pin}) margin max={mar.max():.4f} | in_gt median={np.median(mar[inside]) if inside.any() else float("nan"):.4f} max={mar[inside].max() if inside.any() else float("nan"):.4f} | out_gt median={np.median(mar[~inside]):.4f} p99={np.percentile(mar[~inside],99):.4f}')
