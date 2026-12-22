#!/usr/bin/env python3
"""
Diagnostic: does the robot start where the runner thinks it does?

The evaluation_runner teleports /World/jackal_basic/base_link to the
nominal Pk pose (set_entity_state) and then freezes World<-odom ASSUMING
the robot is exactly at that nominal pose (it never reads the actual
pose). This runs the normal CLIPSeg evaluation (eval_step.py, same launch,
same runner, unmodified) for ONE position of ONE scene, with a passive
logger (eval_start_pose_logger.py) polling the actual World pose at 10 Hz,
and reports the displacement from the nominal pose after the teleport.

Outputs (never in the official results folders):
  evaluation/automation/diagnostics/eval_start_pose/<scene>/

    python3 tools/analysis/eval_start_pose_diag.py computer_I50 --position P1
"""

import argparse
import csv
import math
import sys
import time
from pathlib import Path

import yaml

INDOOR = Path.home() / 'indoor'
sys.path.insert(0, str(INDOOR / 'tools' / 'orchestrator'))
import config  # noqa: E402
import ros_container  # noqa: E402
import scenes as scenes_mod  # noqa: E402
from isaac_session import IsaacSession  # noqa: E402

OUT = INDOOR / 'evaluation' / 'automation' / 'diagnostics' / 'eval_start_pose'


def quat_yaw(p):
    return math.degrees(math.atan2(
        2 * (p['qw'] * p['qz'] + p['qx'] * p['qy']),
        1 - 2 * (p['qy'] ** 2 + p['qz'] ** 2)))


def analyse(scene, position, pose_csv):
    with open(INDOOR / 'evaluation' / 'config'
              / f'{scene.object_name}_positions.yaml', encoding='utf-8') as f:
        nominal = yaml.safe_load(f)['positions'][position]
    rows = list(csv.DictReader(open(pose_csv, encoding='utf-8')))
    if not rows:
        return {'error': 'sin muestras'}
    nyaw = quat_yaw(nominal)

    def disp(r):
        dx = float(r['x']) - nominal['x']
        dy = float(r['y']) - nominal['y']
        dyaw = (float(r['yaw_deg']) - nyaw + 180) % 360 - 180
        return math.hypot(dx, dy), dyaw

    i_tp = next((i for i, r in enumerate(rows)
                 if 'Robot colocado' in r['event']), None)
    i_fr = next((i for i, r in enumerate(rows)
                 if 'congelada' in r['event']), None)
    res = {'scene': scene.name, 'position': position,
           'nominal': {k: nominal[k] for k in ('x', 'y', 'z')},
           'nominal_yaw_deg': round(nyaw, 3),
           'initial_pose_before_teleport': {
               k: float(rows[0][k]) for k in ('x', 'y', 'z', 'yaw_deg',
                                               'tilt_deg')}}
    for name, idx in (('after_teleport', i_tp), ('at_world_odom_freeze',
                                                  i_fr)):
        if idx is None:
            continue
        # first sample logged after the event, and 1 s / 3 s (wall) later
        t = float(rows[idx]['wall_s'])
        for lag in (0.0, 1.0, 3.0):
            r = next((r for r in rows[idx:] if float(r['wall_s']) >= t + lag),
                     None)
            if r is None:
                continue
            d, dyaw = disp(r)
            res[f'{name}+{lag:.0f}s'] = {
                'x': float(r['x']), 'y': float(r['y']), 'z': float(r['z']),
                'yaw_deg': float(r['yaw_deg']),
                'tilt_deg': float(r['tilt_deg']),
                'displacement_xy_m': round(d, 4),
                'displacement_yaw_deg': round(dyaw, 3)}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('scenes', nargs='+')
    ap.add_argument('--position', default='P1')
    args = ap.parse_args()
    by_name = {s.name: s for s in scenes_mod.all_scenes()}
    for name in args.scenes:
        scene = by_name[name]
        out = OUT / name
        out.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime('%Y%m%d_%H%M%S')
        pose_csv = out / f'{name}_{args.position}_{stamp}_actual_pose.csv'
        label = f'{name}_startpose_diag'
        cmd = ['bash', '-c',
               f'python3 {INDOOR}/tools/analysis/eval_start_pose_logger.py '
               f'--out {pose_csv} & L=$!; '
               f'python3 {config.CONTAINER_TOOLS}/eval_step.py --method clipseg '
               f'--object {scene.object_name} --condition {scene.condition} '
               f'--scenario-label {label} --out-dir {out} --log-dir {out} '
               f'--position-filter {args.position}; C=$?; '
               f'kill -INT $L; wait $L; exit $C']
        session = IsaacSession(scene, out / f'isaac_{stamp}.log')
        try:
            session.start()
            code = ros_container.run_in_container(
                'startpose', name, cmd, out / f'container_{stamp}.log',
                config.TIMEOUTS['eval_clipseg'])
        finally:
            session.stop()
        res = analyse(scene, args.position, pose_csv)
        res['eval_exit'] = code
        with open(out / f'{name}_{args.position}_{stamp}_summary.yaml', 'w',
                  encoding='utf-8') as f:
            yaml.safe_dump(res, f, sort_keys=False)
        print(yaml.safe_dump(res, sort_keys=False), flush=True)


if __name__ == '__main__':
    main()
