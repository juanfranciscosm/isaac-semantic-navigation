#!/usr/bin/env python3
"""
Offline: final distance of the robot to the GT bounding box (Isaac World,
2D footprint, 0 when inside), for CLIPSeg and VLMaps episodes alike.

The runner stores the final robot position in the episode odom frame. It
is taken to World with the World<-odom the runner froze at the start of
the episode:

  * runs of this machine: <csv stem>_world_odom.csv written by eval_step
    (parsed from the runner's 'Transformación GT congelada' line);
  * CSVs without sidecar (the author's benchmark_clipseg_results.csv):
    derived from the row itself. The localizer goal points from the robot
    (at the start pose Pk, known in World) to the target, and the target
    is given in odom and in World, so
        yaw = atan2(target_W - Pk_W) - atan2(target_O - goal_O)
        t   = target_W - R(yaw) target_O.
    Validated on the CHECKPOINT A rerun against the logged values: <= 3 mm
    and 0.01 deg.
  NO_DETECTION episodes do not move: the start pose Pk is used.

    python3 tools/analysis/final_distance_to_bbox.py \
        --run CLIPSeg_author evaluation/benchmark_clipseg_results/benchmark_clipseg_results.csv \
        --run VLMaps_A 'evaluation/vlmaps_results/A/*/*/csv/*_vlmaps_A_*.csv' \
        --out evaluation/vlmaps_results/analysis/final_distance_to_bbox.csv

Each --run is LABEL and a file or glob; per scene the newest CSV is used.
"""

import argparse
import csv
import glob
import math
import statistics
from collections import defaultdict
from pathlib import Path

import yaml

INDOOR = Path.home() / 'indoor'
CONFIG = INDOOR / 'evaluation' / 'config'


def quat_yaw(p):
    return math.atan2(2.0 * (p['qw'] * p['qz'] + p['qx'] * p['qy']),
                      1.0 - 2.0 * (p['qy'] ** 2 + p['qz'] ** 2))


def bbox_dist_2d(x, y, b):
    dx = max(b['xmin'] - x, 0.0, x - b['xmax'])
    dy = max(b['ymin'] - y, 0.0, y - b['ymax'])
    return math.hypot(dx, dy)


def to_world(wo, x, y):
    c, s = math.cos(wo[2]), math.sin(wo[2])
    return wo[0] + c * x - s * y, wo[1] + s * x + c * y


def derive_world_odom(row, start_w):
    to = (float(row['target_x']), float(row['target_y']))
    tw = (float(row['target_world_x']), float(row['target_world_y']))
    g = (float(row['goal_x']), float(row['goal_y']))
    yaw = (math.atan2(tw[1] - start_w[1], tw[0] - start_w[0])
           - math.atan2(to[1] - g[1], to[0] - g[0]))
    c, s = math.cos(yaw), math.sin(yaw)
    return (tw[0] - (c * to[0] - s * to[1]),
            tw[1] - (s * to[0] + c * to[1]), yaw)


_cache = {}


def object_config(obj):
    if obj not in _cache:
        with open(CONFIG / f'{obj}_positions.yaml', encoding='utf-8') as f:
            pos = yaml.safe_load(f)['positions']
        with open(CONFIG / f'{obj}_ground_truth.yaml', encoding='utf-8') as f:
            gt = yaml.safe_load(f)
        _cache[obj] = (pos, gt)
    return _cache[obj]


def input_files(spec):
    files = sorted({str(Path(f).resolve())
                    for f in glob.glob(str(INDOOR / spec)) + glob.glob(spec)})
    files = [f for f in files
             if not f.endswith(('_world_odom.csv', '_provider.csv',
                                '_latency.csv', '_latency_summary.csv'))]
    latest = {}
    for f in files:
        with open(f, encoding='utf-8', newline='') as fh:
            reader = csv.DictReader(fh)
            scenes = {(r['object'], r['condition']) for r in reader}
        if len(scenes) > 1:
            latest[('ALL', f)] = f       # aggregated file: use as is
        else:
            latest[next(iter(scenes), ('?', f))] = f   # sorted: newest wins
    return list(latest.values())


def sidecar(path):
    p = Path(path)
    side = p.with_name(f'{p.stem}_world_odom.csv')
    if not side.is_file():
        return {}
    with open(side, encoding='utf-8', newline='') as f:
        return {r['position_id']: (float(r['world_odom_x']),
                                   float(r['world_odom_y']),
                                   math.radians(float(r['world_odom_yaw_deg'])))
                for r in csv.DictReader(f)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', nargs=2, action='append', required=True,
                        metavar=('LABEL', 'CSV_OR_GLOB'))
    parser.add_argument('--out', required=True)
    args = parser.parse_args()

    out_rows = []
    for label, spec in args.run:
        for path in input_files(spec):
            frozen = sidecar(path)
            with open(path, encoding='utf-8', newline='') as f:
                rows = list(csv.DictReader(f))
            for r in rows:
                obj, pid = r['object'], r['position_id']
                pos, gt = object_config(obj)
                p = pos[pid]
                start_w = (float(p['x']), float(p['y']))
                expected = gt['expected_nearest_instance'][pid]['instance']
                bbox = gt['instances'][expected]['bounds']

                source, fx, fy = '', None, None
                if r['navigation_status'] == 'NO_DETECTION' or \
                        not r.get('final_robot_x'):
                    source, (fx, fy) = 'start_pose', start_w
                else:
                    if pid in frozen:
                        wo, source = frozen[pid], 'runner_log'
                    else:
                        wo, source = derive_world_odom(r, start_w), 'derived'
                    fx, fy = to_world(wo, float(r['final_robot_x']),
                                      float(r['final_robot_y']))
                d_exp = bbox_dist_2d(fx, fy, bbox)
                d_any = min(bbox_dist_2d(fx, fy, inst['bounds'])
                            for inst in gt['instances'].values())
                out_rows.append({
                    'method': label,
                    'scenario': r['scenario'],
                    'object': obj, 'condition': r['condition'],
                    'position_id': pid,
                    'detection_success': r['detection_success'],
                    'target_correct': r['target_correct'],
                    'navigation_status': r['navigation_status'],
                    'goal_region_reached': r['goal_region_reached'],
                    'world_odom_source': source,
                    'final_world_x': round(fx, 3),
                    'final_world_y': round(fy, 3),
                    'start_dist_expected_bbox_2d_m': round(
                        bbox_dist_2d(*start_w, bbox), 3),
                    'final_dist_expected_bbox_2d_m': round(d_exp, 3),
                    'final_dist_any_bbox_2d_m': round(d_any, 3),
                })

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(out_rows[0]))
        writer.writeheader()
        writer.writerows(out_rows)

    groups = defaultdict(list)
    for r in out_rows:
        if r['navigation_status'] == 'SUCCEEDED':
            groups[r['method']].append(r['final_dist_expected_bbox_2d_m'])
    print(f'{out}: {len(out_rows)} episodios')
    print('| método | n SUCCEEDED | mediana (m) | media (m) | min | max |')
    print('|---|---|---|---|---|---|')
    for label, values in groups.items():
        print(f'| {label} | {len(values)} | {statistics.median(values):.3f} '
              f'| {statistics.mean(values):.3f} | {min(values):.3f} '
              f'| {max(values):.3f} |')


if __name__ == '__main__':
    main()
