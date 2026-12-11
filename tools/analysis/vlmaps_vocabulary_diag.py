#!/usr/bin/env python3
"""
Diagnostic (not an official run): VLMaps target localization with the
indexing of the published VLMaps, init_categories(<fixed vocabulary>) +
argmax over vocabulary + "other", instead of the fork's [query, "other"].

Vocabulary: evaluation/config/vlmaps_vocabulary.yaml (mp3dcat[1:-1] + the
protocol-B names; identical for every scene). Query: the protocol-B name
of the object. Same map, same mapping-odom positions, same clustering and
instance selection as localize_A/B (tools/orchestrator/vlmaps_localize.py
--vocabulary). Needs the GPU (CLIP): run it with Isaac and builds stopped.

    python3 tools/analysis/vlmaps_vocabulary_diag.py run boxes_I0 ...
    python3 tools/analysis/vlmaps_vocabulary_diag.py report

Targets: evaluation/automation/diagnostics/vlmaps_vocabulary/targets/
(never overwritten). The report takes every target to Isaac World with the
World<-odom of the mapping session and compares it with the GT instances,
like tools/analysis/vlmaps_scene_report.py, next to protocol A/B
(evaluation/vlmaps_targets/<P>/).
"""

import argparse
import csv
import math
import os
import statistics
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import yaml

INDOOR = Path.home() / 'indoor'
sys.path.insert(0, str(INDOOR / 'tools' / 'orchestrator'))
sys.path.insert(0, str(INDOOR / 'tools' / 'analysis'))
sys.path.insert(0, str(INDOOR / 'src' / 'vlmaps_goal_provider'))
import config  # noqa: E402
from vlmaps_goal_provider import frames  # noqa: E402
from vlmaps_scene_report import bbox_distance, inside  # noqa: E402

OUT = INDOOR / 'evaluation' / 'automation' / 'diagnostics' / 'vlmaps_vocabulary'
VOCAB = INDOOR / 'evaluation' / 'config' / 'vlmaps_vocabulary.yaml'
FRAMES = INDOOR / 'evaluation' / 'automation' / 'frames'
CONFIG = INDOOR / 'evaluation' / 'config'
TARGETS = INDOOR / 'evaluation' / 'vlmaps_targets'


def b_query(obj):
    with open(CONFIG / 'vlmaps_protocols.yaml', encoding='utf-8') as f:
        return yaml.safe_load(f)['protocols']['B']['queries'][obj]['query']


def run(scenes):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(('ROS_', 'AMENT_', 'COLCON_'))
           and k not in ('PYTHONPATH', 'CMAKE_PREFIX_PATH')}
    env['PYTHONPATH'] = str(config.VLMAPS_REPO)
    env['OPENCV_FOR_THREADS_NUM'] = '1'   # same as steps.step_localize
    python = str(Path.home() / 'miniconda3' / 'envs' / config.VLMAPS_ENV
                 / 'bin' / 'python')
    (OUT / 'targets').mkdir(parents=True, exist_ok=True)
    (OUT / 'logs').mkdir(parents=True, exist_ok=True)
    for scene in scenes:
        obj = scene.rsplit('_', 1)[0]
        out = OUT / 'targets' / f'{scene}.yaml'
        if out.exists():
            print(f'{scene}: ya existe {out}, se omite')
            continue
        positions = FRAMES / f'{scene}_positions_mapodom.yaml'
        with open(OUT / 'logs' / f'{scene}.log', 'w') as log:
            code = subprocess.call(
                [python, str(config.VLMAPS_LOCALIZE),
                 '--scenario', scene, '--query', b_query(obj),
                 '--positions-file', str(positions),
                 '--output', str(out), '--vocabulary', str(VOCAB)],
                stdout=log, stderr=subprocess.STDOUT,
                cwd=str(config.VLMAPS_REPO), env=env)
        print(f'{scene}: exit={code}', flush=True)


def load(path):
    with open(path, encoding='utf-8') as f:
        return yaml.safe_load(f)


def episodes(targets_file, scene):
    """Per episode: positives, selected instance, target in World, the
    nearest GT instance, the expected one and the distance to its bbox."""
    t = load(targets_file)
    obj = scene.rsplit('_', 1)[0]
    gt = load(CONFIG / f'{obj}_ground_truth.yaml')
    w_o = load(FRAMES / f'{scene}_mapping_world_odom.yaml')['world_from_odom']
    margin = float(gt.get('target_margin_m', 0.0))
    rows = []
    for pid in ['P1', 'P2', 'P3', 'P4']:
        ep = (t.get('episodes') or {}).get(pid)
        row = {'scene': scene, 'object': obj, 'position_id': pid,
               'query': t.get('query'),
               'positive_voxels': t.get('positive_voxels'),
               'instance_count': t.get('instance_count'),
               'expected_instance':
                   gt['expected_nearest_instance'][pid]['instance']}
        if ep is None:
            row.update(detected=0)
            rows.append(row)
            continue
        # same transform as vlmaps_scene_report.py
        p = tuple(frames.apply_point(w_o, ep['target']['x'],
                                     ep['target']['y'], ep['target']['z']))
        best = min(gt['instances'].items(), key=lambda kv: math.dist(
            p[:2], ((kv[1]['bounds']['xmin'] + kv[1]['bounds']['xmax']) / 2,
                    (kv[1]['bounds']['ymin'] + kv[1]['bounds']['ymax']) / 2)))
        exp_b = gt['instances'][row['expected_instance']]['bounds']
        b2 = dict(exp_b, zmin=-1e9, zmax=1e9)
        row.update(
            detected=1, selected_instance=ep['selected_instance'],
            instance_voxels=(t['instances'].get(ep['selected_instance'])
                             or t['instances'].get(
                                 str(ep['selected_instance'])) or {}
                             ).get('voxels'),
            target_world_x=round(p[0], 3), target_world_y=round(p[1], 3),
            target_world_z=round(p[2], 3),
            nearest_gt_instance=best[0],
            dist_expected_bbox_3d_m=round(bbox_distance(p, exp_b), 3),
            dist_expected_bbox_2d_m=round(bbox_distance(p, b2), 3),
            inside_expected_bbox_margin=int(inside(p, exp_b, margin)),
            target_margin_m=margin)
        rows.append(row)
    return rows


def report():
    rows = []
    for f in sorted((OUT / 'targets').glob('*.yaml')):
        rows += episodes(f, f.stem)
    if not rows:
        raise SystemExit('Sin targets')
    cols = ['scene', 'object', 'position_id', 'query', 'positive_voxels',
            'instance_count', 'detected', 'selected_instance',
            'instance_voxels', 'expected_instance', 'nearest_gt_instance',
            'inside_expected_bbox_margin', 'dist_expected_bbox_3d_m',
            'dist_expected_bbox_2d_m', 'target_world_x', 'target_world_y',
            'target_world_z', 'target_margin_m']
    with open(OUT / 'vocabulary_episodes.csv', 'w', newline='',
              encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, '') for c in cols})

    # A/B on the same scenes, for reference
    ref = {}
    for P in ('A', 'B'):
        for scene in {r['scene'] for r in rows}:
            f = TARGETS / P / f'{scene}.yaml'
            if f.exists():
                ref[(P, scene)] = load(f).get('positive_voxels')

    by_obj = defaultdict(list)
    for r in rows:
        by_obj[r['object']].append(r)
    md = ['| Objeto | Consulta | Escenas | Vóxeles positivos por escena '
          '(mediana [mín, máx]) | Vóxeles A / B (mediana) | Episodios con '
          'target | Dentro del bbox esperado + margen | Instancia más '
          'cercana = esperada | Distancia 2D al bbox esperado, mediana (m) |',
          '|---|---|---|---|---|---|---|---|---|']
    for obj, rs in sorted(by_obj.items()):
        scenes = sorted({r['scene'] for r in rs})
        vox = [next(r['positive_voxels'] for r in rs if r['scene'] == s)
               for s in scenes]
        det = [r for r in rs if r.get('detected')]
        a = [ref.get(('A', s)) for s in scenes if ref.get(('A', s)) is not None]
        b = [ref.get(('B', s)) for s in scenes if ref.get(('B', s)) is not None]
        d2 = [r['dist_expected_bbox_2d_m'] for r in det]
        md.append(
            f'| {obj} | {rs[0]["query"]} | {len(scenes)} | '
            f'{statistics.median(vox):.0f} [{min(vox)}, {max(vox)}] | '
            f'{statistics.median(a) if a else "–"} / '
            f'{statistics.median(b) if b else "– (= A)"} | '
            f'{len(det)}/{len(rs)} | '
            f'{sum(r["inside_expected_bbox_margin"] for r in det)}/{len(rs)} | '
            f'{sum(r["nearest_gt_instance"] == r["expected_instance"] for r in det)}/{len(rs)} | '
            f'{statistics.median(d2):.2f} |' if d2 else
            f'| {obj} | {rs[0]["query"]} | {len(scenes)} | '
            f'{statistics.median(vox):.0f} [{min(vox)}, {max(vox)}] | '
            f'{statistics.median(a) if a else "–"} / '
            f'{statistics.median(b) if b else "– (= A)"} | 0/{len(rs)} | – | – | – |')
    text = '\n'.join(md)
    (OUT / 'vocabulary_summary.md').write_text(text + '\n', encoding='utf-8')
    print(text)


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('scenes', nargs='+')
    sub.add_parser('report')
    args = parser.parse_args()
    if args.cmd == 'run':
        run(args.scenes)
    else:
        report()


if __name__ == '__main__':
    main()
