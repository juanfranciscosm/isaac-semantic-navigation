#!/usr/bin/env python3
"""
Diagnostic for b): which category wins the argmax in the map voxels that
lie inside the GT bbox of the target instance(s), with the vocabulary
indexing of the published VLMaps (get_lseg_score over
vlmaps_vocabulary.yaml + "other", multiple templates, like
VLMap.init_categories) and, for reference, the fork's [query, "other"].

Runs in the `vlmaps` env with cwd = the fork repo (same functions as
vlmaps_localize.py; only CLIP text features are computed):

    python ~/indoor/tools/analysis/vlmaps_vocabulary_labels.py boxes_I0 ...

Output: evaluation/automation/diagnostics/vlmaps_vocabulary/
bbox_labels.csv (one row per scene and instance).
"""

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.cwd() / 'tools'))
sys.path.insert(0, str(Path.home() / 'indoor' / 'tools' / 'analysis'))
import localize_vlmaps_target as fork  # noqa: E402
from vlmaps.map.vlmap import VLMap  # noqa: E402
from vlmaps.utils.clip_utils import get_lseg_score  # noqa: E402
from vlmaps_coverage import inside, world_from_odom  # noqa: E402

INDOOR = Path.home() / 'indoor'
DATA = Path.home() / 'vlmaps_data_benchmark'
CONFIG = INDOOR / 'evaluation' / 'config'
OUT = (INDOOR / 'evaluation' / 'automation' / 'diagnostics'
       / 'vlmaps_vocabulary' / 'bbox_labels.csv')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('scenes', nargs='+')
    parser.add_argument('--data-root', default=str(DATA))
    parser.add_argument('--frames-dir', default=None)
    parser.add_argument('--out', default=str(OUT))
    parser.add_argument('--protocol', default='B', choices=['A', 'B'],
                        help='Query of the [query, other] columns: B short '
                             'name (default) or A exact CLIPSeg prompt. '
                             'Vocabulary columns do not depend on it.')
    args = parser.parse_args()
    frames_dir = Path(args.frames_dir) if args.frames_dir else None
    out = Path(args.out)
    with open(CONFIG / 'vlmaps_vocabulary.yaml', encoding='utf-8') as f:
        vocab = list(yaml.safe_load(f)['categories'])
    with open(CONFIG / 'vlmaps_protocols.yaml', encoding='utf-8') as f:
        protos = yaml.safe_load(f)['protocols']
    labels = vocab + ['other']
    with open(CONFIG / 'benchmark_prompts.yaml', encoding='utf-8') as f:
        prompts = yaml.safe_load(f)['objects']

    cfg = fork.load_config(Path.cwd()).map_config   # same as localize
    rows = []
    clip = None
    for scene in args.scenes:
        obj = scene.rsplit('_', 1)[0]
        if args.protocol == 'A':
            query = prompts[obj]['prompt']
        else:
            query = protos['B']['queries'][obj]['query']
        with open(CONFIG / f'{obj}_ground_truth.yaml', encoding='utf-8') as f:
            gt = yaml.safe_load(f)
        d = Path(args.data_root) / scene
        vlmap = VLMap(cfg, data_dir=d)
        vlmap.load_map(d)
        if clip is None:
            vlmap._init_clip()
            clip = (vlmap.clip_model, vlmap.clip_feat_dim)
        vlmap.clip_model, vlmap.clip_feat_dim = clip
        feats = np.asarray(vlmap.grid_feat, dtype=np.float32)
        voc = get_lseg_score(vlmap.clip_model, vocab, feats,
                             vlmap.clip_feat_dim,
                             use_multiple_templates=True, add_other=True)
        two = get_lseg_score(vlmap.clip_model, [query], feats,
                             vlmap.clip_feat_dim,
                             use_multiple_templates=True, add_other=True)
        voc_lab = np.argmax(voc, axis=1)
        two_pos = np.argmax(two, axis=1) == 0
        # an A prompt is not a vocabulary category: no rank / wins then
        qid = vocab.index(query) if query in vocab else None
        # rank of the query (0 = best) per voxel
        q_rank = ((voc > voc[:, [qid]]).sum(axis=1)
                  if qid is not None else None)

        w_o = world_from_odom(scene, frames_dir)
        vox = (np.asarray(vlmap.pcd_min, float)
               + np.asarray(vlmap.grid_pos, float) * vlmap.cs)
        vox_w = (w_o[:3, :3] @ vox.T) + w_o[:3, 3:4]
        glob = Counter(labels[i] for i in voc_lab)
        for inst in sorted({v['instance'] for v in
                            gt['expected_nearest_instance'].values()}):
            sel = inside(vox_w, gt['instances'][inst]['bounds'],
                         margin_xy=vlmap.cs / 2, margin_top=vlmap.cs / 2,
                         raise_bottom=0.0)
            n = int(sel.sum())
            top = Counter(labels[i] for i in voc_lab[sel]).most_common(4)
            row = {
                'scene': scene, 'instance': inst, 'query': query,
                'bbox_voxels': n,
                'vocab_query_wins': (int((voc_lab[sel] == qid).sum())
                                     if qid is not None else ''),
                'vocab_top_labels': '; '.join(
                    f'{k} {100 * v / n:.0f}%' for k, v in top) if n else '',
                'query_rank_median': (float(np.median(q_rank[sel]))
                                      if n and qid is not None else ''),
                'twoclass_positive_in_bbox': int(two_pos[sel].sum()),
                'twoclass_positive_map': int(two_pos.sum()),
                'vocab_query_positive_map': (int((voc_lab == qid).sum())
                                             if qid is not None else ''),
                'map_top_labels': '; '.join(
                    f'{k} {100 * v / len(voc_lab):.0f}%'
                    for k, v in glob.most_common(4)),
            }
            rows.append(row)
            print(' | '.join(f'{k}={v}' for k, v in row.items()), flush=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(out)


if __name__ == '__main__':
    main()
