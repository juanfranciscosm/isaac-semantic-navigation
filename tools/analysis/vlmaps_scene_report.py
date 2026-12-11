#!/usr/bin/env python3
"""
Per-scene report of a VLMaps run (CHECKPOINT B and later audits).

    python3 tools/analysis/vlmaps_scene_report.py boxes_I0 --protocol A \
        [--runner-csv X] [--targets Y]

For each episode:
  * VLMaps target (mapping odom, evaluation/vlmaps_targets/<P>/<scene>.yaml)
    taken to Isaac World with World<-odom of the mapping session
    (evaluation/automation/frames/<scene>_mapping_world_odom.yaml).
    This is independent of the runner.
  * Distance to the centre and to the bbox of every GT instance, nearest
    instance by centre, expected instance (expected_nearest_instance), and
    whether the target is inside the expected bbox + target_margin_m.
  * The runner row (target_world, target_correct, navigation...).

Stage costs come from evaluation/automation/metrics.csv (same 1 Hz
sampler for every step and method).
"""

import argparse
import csv
import glob
import math
import sys
from pathlib import Path

import yaml

INDOOR = Path.home() / 'indoor'
sys.path.insert(0, str(INDOOR / 'src' / 'vlmaps_goal_provider'))
from vlmaps_goal_provider import frames  # noqa: E402


def bbox_distance(p, b):
    dx = max(b['xmin'] - p[0], 0.0, p[0] - b['xmax'])
    dy = max(b['ymin'] - p[1], 0.0, p[1] - b['ymax'])
    dz = max(b['zmin'] - p[2], 0.0, p[2] - b['zmax'])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def inside(p, b, margin):
    return (b['xmin'] - margin <= p[0] <= b['xmax'] + margin
            and b['ymin'] - margin <= p[1] <= b['ymax'] + margin
            and b['zmin'] - margin <= p[2] <= b['zmax'] + margin)


def load_yaml(path):
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('scene')
    parser.add_argument('--protocol', choices=['A', 'B'], default='A')
    parser.add_argument('--runner-csv', default=None)
    parser.add_argument('--targets', default=None)
    args = parser.parse_args()

    scene = args.scene
    obj, cond = scene.rsplit('_', 1)
    P = args.protocol
    targets = load_yaml(args.targets or (
        INDOOR / 'evaluation' / 'vlmaps_targets' / P / f'{scene}.yaml'))
    mapping = load_yaml(INDOOR / 'evaluation' / 'automation' / 'frames'
                        / f'{scene}_mapping_world_odom.yaml')
    gt = load_yaml(INDOOR / 'evaluation' / 'config'
                   / f'{obj}_ground_truth.yaml')
    w_o = mapping['world_from_odom']
    margin = float(gt.get('target_margin_m', 0.0))

    runner_csv = args.runner_csv
    if runner_csv is None:
        found = sorted(glob.glob(str(
            INDOOR / 'evaluation' / 'vlmaps_results' / P / obj / cond
            / 'csv' / f'{scene}_vlmaps_{P}_*.csv')))
        found = [f for f in found
                 if not f.endswith(('_world_odom.csv', '_provider.csv'))]
        runner_csv = found[-1] if found else None
    runner = {}
    if runner_csv:
        with open(runner_csv, 'r', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                runner[row['position_id']] = row

    print(f'# {scene} (protocolo {P})')
    print(f'query: {targets.get("query")!r}  positive_voxels='
          f'{targets.get("positive_voxels")}  instances='
          f'{targets.get("instance_count")}')
    print(f'World<-odom_map: ({w_o["x"]:.3f}, {w_o["y"]:.3f}, '
          f'{math.degrees(w_o["yaw"]):.2f} deg)  dev_max='
          f'{mapping["baselink"]["max_deviation_xy_m"] * 1000:.1f} mm / '
          f'{mapping["baselink"]["max_deviation_yaw_deg"]:.3f} deg')
    print(f'runner csv: {runner_csv}')
    print()

    header = ('| P | target World (VLMaps) | instancia más cercana '
              '(d centro / d bbox) | esperada | dentro bbox+margen | '
              'runner target_world | runner err centro | target_correct | '
              'nav | goal_region | fallo |')
    print(header)
    print('|' + '---|' * 11)
    episodes = targets.get('episodes') or {}
    for pid in sorted(set(episodes) | set(runner)
                      | set(gt.get('expected_nearest_instance', {}))):
        ep = episodes.get(pid)
        expected = gt.get('expected_nearest_instance', {}).get(
            pid, {}).get('instance', '')
        row = runner.get(pid, {})
        if ep is None:
            cells = ['sin objetivo', '-', expected, '-']
        else:
            t = ep['target']
            tw = frames.apply_point(
                w_o, float(t['x']), float(t['y']), float(t['z']))
            dists = []
            for name, inst in gt['instances'].items():
                c = inst['center']
                dc = math.dist(tw, (c['x'], c['y'], c['z']))
                dists.append((dc, bbox_distance(tw, inst['bounds']), name))
            dists.sort()
            dc, db, nearest = dists[0]
            ok = (expected in gt['instances']
                  and inside(tw, gt['instances'][expected]['bounds'], margin))
            cells = [f'({tw[0]:.3f}, {tw[1]:.3f}, {tw[2]:.3f})',
                     f'{nearest} ({dc:.3f} / {db:.3f} m)'
                     + ('' if nearest == expected else ' ≠ esperada'),
                     expected, 'sí' if ok else 'no']
        if row:
            cells += [
                f'({float(row["target_world_x"]):.3f}, '
                f'{float(row["target_world_y"]):.3f}, '
                f'{float(row["target_world_z"]):.3f})'
                if row.get('target_world_x') else '-',
                row.get('localization_error_3d_center_m') or '-',
                row.get('target_correct') or '-',
                row.get('navigation_status') or '-',
                row.get('goal_region_reached') or '-',
                row.get('failure_reason') or '-',
            ]
        else:
            cells += ['-'] * 6
        print(f'| {pid} | ' + ' | '.join(cells) + ' |')

    metrics_csv = INDOOR / 'evaluation' / 'automation' / 'metrics.csv'
    if metrics_csv.exists():
        latest = {}
        with open(metrics_csv, 'r', encoding='utf-8') as f:
            for r in csv.DictReader(f):
                if r['scene'] == scene:
                    latest[(r['step'], r['metric'])] = r['value']
        print()
        print('| paso | métrica | valor |')
        print('|---|---|---|')
        for (step, metric), value in sorted(latest.items()):
            print(f'| {step} | {metric} | {value} |')


if __name__ == '__main__':
    main()
