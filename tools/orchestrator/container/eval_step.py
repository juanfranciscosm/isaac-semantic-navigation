#!/usr/bin/env python3
"""
`eval_vlmaps` / `eval_clipseg` steps, run inside the ROS 2 Jazzy container
while Isaac plays the scene.

1. Waits until Isaac is ready.
2. Starts <method>_eval.launch.py with start_runner:=false (Nav2 +
   perception block + semantic_navigator).
3. Waits until the stack is ready for the runner: Nav2 lifecycle nodes
   active and /navigate_to_pose available, /semantic_object/reset_target,
   /semantic_navigator/set_parameters and the costmap clear services
   present and, for CLIPSeg, clipseg_node already publishing masks (the
   author started CLIPSeg before the runner, so the model load never ate
   into the 40 s detection timeout).
4. Runs evaluation_runner (unchanged) with the same parameters as the
   CLIPSeg benchmark and copies its CSV to --out-dir, together with
   <csv stem>_world_odom.csv (World<-odom frozen by the runner in each
   episode, parsed from its 'Transformación GT congelada' log line; same
   for both methods) and, for VLMaps, <csv stem>_provider.csv (per-episode
   record of vlmaps_goal_provider).
5. Shuts the stack down (SIGINT to the launch process group, then
   SIGTERM/SIGKILL).

Exit codes: 0 ok (CSV with one row per position), 1 runner/CSV problem,
4 Isaac not ready, 5 stack not ready.
"""

import argparse
import csv
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import rclpy
from lifecycle_msgs.srv import GetState
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

HERE = Path(__file__).resolve().parent
INDOOR = Path.home() / 'indoor'
sys.path.insert(0, str(HERE))

import ros_checks  # noqa: E402

NAV2_LIFECYCLE_NODES = [
    'controller_server',
    'planner_server',
    'behavior_server',
    'bt_navigator',
    'velocity_smoother',
    'collision_monitor',
]

RUNNER_SERVICES = [
    '/local_costmap/clear_entirely_local_costmap',
    '/global_costmap/clear_entirely_global_costmap',
    '/semantic_object/reset_target',
    '/semantic_navigator/set_parameters',
    '/navigate_to_pose/_action/cancel_goal',
]


def log(msg):
    print(f'[eval_step] {msg}', flush=True)


class StackProbe(Node):

    def __init__(self, wait_clipseg):
        super().__init__('benchmark_stack_probe')
        self.nav_client = ActionClient(self, NavigateToPose,
                                       '/navigate_to_pose')
        self.mask_count = 0
        if wait_clipseg:
            self.create_subscription(
                Image, '/clipseg/mask', self.on_mask,
                qos_profile_sensor_data)

    def on_mask(self, _msg):
        self.mask_count += 1

    def lifecycle_active(self, name):
        client = self.create_client(GetState, f'/{name}/get_state')
        try:
            if not client.wait_for_service(timeout_sec=0.5):
                return False
            future = client.call_async(GetState.Request())
            rclpy.spin_until_future_complete(self, future, timeout_sec=2.0)
            result = future.result()
            return bool(result) and result.current_state.label == 'active'
        finally:
            self.destroy_client(client)


def wait_stack(wait_clipseg, timeout_s):
    rclpy.init()
    probe = StackProbe(wait_clipseg)
    start = time.monotonic()
    last_log = 0.0
    try:
        while time.monotonic() - start < timeout_s:
            rclpy.spin_once(probe, timeout_sec=0.2)
            services = {n for n, _ in probe.get_service_names_and_types()}
            missing_services = [s for s in RUNNER_SERVICES
                                if s not in services]
            inactive = [n for n in NAV2_LIFECYCLE_NODES
                        if not probe.lifecycle_active(n)]
            action_ok = probe.nav_client.server_is_ready()
            clipseg_ok = (not wait_clipseg) or probe.mask_count >= 3
            if not missing_services and not inactive and action_ok \
                    and clipseg_ok:
                log(f'Stack listo en {time.monotonic() - start:.1f} s')
                return True
            if time.monotonic() - last_log > 10.0:
                last_log = time.monotonic()
                log(f'[waiting] services={missing_services} '
                    f'inactive={inactive} action={action_ok} '
                    f'clipseg_masks={probe.mask_count}')
        return False
    finally:
        probe.destroy_node()
        rclpy.shutdown()


def stop_group(proc, name, int_s=20, term_s=15):
    if proc is None or proc.poll() is not None:
        return
    for sig, wait_s in ((signal.SIGINT, int_s), (signal.SIGTERM, term_s),
                        (signal.SIGKILL, 10)):
        try:
            os.killpg(os.getpgid(proc.pid), sig)
        except ProcessLookupError:
            return
        try:
            proc.wait(timeout=wait_s)
            log(f'{name} detenido con {sig.name}')
            return
        except subprocess.TimeoutExpired:
            continue


def count_rows(path):
    with open(path, 'r', encoding='utf-8', newline='') as f:
        return sum(1 for _ in csv.DictReader(f))


FROZEN_RE = re.compile(
    r'Transformación GT congelada \| (P\d+) \| '
    r'base_world=\(([-\d.]+), ([-\d.]+), ([-\d.]+) deg\) \| '
    r'base_odom=\(([-\d.]+), ([-\d.]+), ([-\d.]+) deg\) \| '
    r'world<-odom=\(([-\d.]+), ([-\d.]+), ([-\d.]+) deg\)')

FROZEN_FIELDS = [
    'position_id',
    'base_world_x', 'base_world_y', 'base_world_yaw_deg',
    'base_odom_x', 'base_odom_y', 'base_odom_yaw_deg',
    'world_odom_x', 'world_odom_y', 'world_odom_yaw_deg',
]


def parse_frozen_world_odom(runner_log_path):
    """Last frozen World<-odom per position in this runner log."""
    frozen = {}
    with open(runner_log_path, 'r', encoding='utf-8',
              errors='replace') as f:
        for line in f:
            m = FROZEN_RE.search(line)
            if m:
                frozen[m.group(1)] = [m.group(1)] + [
                    float(v) for v in m.groups()[1:]]
    return [frozen[k] for k in sorted(frozen)]


def write_frozen_world_odom(path, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(FROZEN_FIELDS)
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--method', choices=['vlmaps', 'clipseg'],
                        required=True)
    parser.add_argument('--object', required=True)
    parser.add_argument('--condition', required=True)
    parser.add_argument('--scenario-label', required=True)
    parser.add_argument('--out-dir', required=True)
    parser.add_argument('--log-dir', required=True)
    parser.add_argument('--position-filter', default='ALL')
    parser.add_argument('--launch-arg', action='append', default=[],
                        help='Extra name:=value for the eval launch '
                             '(diagnostics only; the benchmark uses none).')
    parser.add_argument('--episode-log', default='',
                        help='VLMaps: per-episode CSV of the goal provider.')
    parser.add_argument('--latency-probe', default='',
                        help='CLIPSeg: CSV for clipseg_latency_probe.py '
                             '(/rgb -> /clipseg/mask).')
    parser.add_argument('--attempt', type=int, default=0,
                        help='Orchestrator attempt number: the runner log '
                             'becomes <label>_runner_attempt_<n>.log (never '
                             'overwritten). 0 keeps the old name.')
    parser.add_argument('--overlay-dir', default='',
                        help='Definitive run: per-episode overlays '
                             '(overlay_recorder.py) in this directory.')
    parser.add_argument('--ready-timeout', type=float, default=300.0)
    parser.add_argument('--stack-timeout', type=float, default=300.0)
    parser.add_argument('--runner-timeout', type=float, default=4000.0)
    args = parser.parse_args()

    scene = f'{args.object}_{args.condition}'
    cfg = INDOOR / 'evaluation' / 'config'
    positions_file = cfg / f'{args.object}_positions.yaml'
    ground_truth_file = cfg / f'{args.object}_ground_truth.yaml'
    log_dir = Path(args.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    ok, report = ros_checks.wait_until_ready(args.ready_timeout, log=log)
    if not ok:
        log(f'ERROR: Isaac no está listo: {report}')
        return 4

    launch_log = open(log_dir / f'{scene}_{args.method}_stack.log', 'ab')
    launch_log.write(f'\n===== {time.ctime()} {args.scenario_label} '
                     f'attempt {args.attempt}\n'.encode())
    launch_log.flush()
    launch = subprocess.Popen(
        ['ros2', 'launch', 'semantic_nav_benchmark_launch',
         f'{args.method}_eval.launch.py',
         f'object_name:={args.object}',
         f'condition:={args.condition}',
         'start_runner:=false']
        + ([f'episode_log_file:={args.episode_log}']
           if args.episode_log else [])
        + list(args.launch_arg),
        stdout=launch_log, stderr=subprocess.STDOUT,
        start_new_session=True, cwd=str(INDOOR))

    probe = None
    if args.latency_probe:
        probe_log = open(log_dir / f'{scene}_{args.method}_latency.log', 'ab')
        probe = subprocess.Popen(
            ['python3', str(HERE / 'clipseg_latency_probe.py'),
             '--out', args.latency_probe],
            stdout=probe_log, stderr=subprocess.STDOUT,
            start_new_session=True, cwd=str(INDOOR))

    runner = None
    recorder = None
    try:
        if not wait_stack(args.method == 'clipseg', args.stack_timeout):
            log('ERROR: el stack no quedó listo')
            return 5

        if args.overlay_dir:
            rec_log = open(log_dir / f'{args.scenario_label}_overlays.log',
                           'ab')
            recorder = subprocess.Popen(
                ['python3', str(HERE / 'overlay_recorder.py'),
                 '--out-dir', args.overlay_dir,
                 '--scene', scene, '--method', args.method],
                stdout=rec_log, stderr=subprocess.STDOUT,
                start_new_session=True, cwd=str(INDOOR))
            time.sleep(3.0)

        runner_cmd = [
            'ros2', 'run', 'semantic_nav_evaluation', 'evaluation_runner',
            '--ros-args',
            '-p', 'use_sim_time:=true',
            '-p', f'scenario:={args.scenario_label}',
            '-p', f'object_name:={args.object}',
            '-p', f'condition:={args.condition}',
            '-p', f'position_filter:={args.position_filter}',
            '-p', f'positions_file:={positions_file}',
            '-p', f'ground_truth_file:={ground_truth_file}',
        ]
        log('Runner: ' + ' '.join(runner_cmd))

        if args.attempt:
            runner_log_path = (log_dir / f'{args.scenario_label}_runner_'
                                         f'attempt_{args.attempt}.log')
        else:
            runner_log_path = log_dir / f'{scene}_{args.method}_runner.log'
        csv_path = None
        t0 = time.monotonic()
        with open(runner_log_path, 'w', encoding='utf-8') as runner_log:
            runner = subprocess.Popen(
                runner_cmd, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True,
                start_new_session=True, cwd=str(INDOOR), bufsize=1)
            for line in runner.stdout:
                runner_log.write(line)
                runner_log.flush()
                match = re.search(r'Resultados: (\S+\.csv)', line)
                if match:
                    csv_path = Path(match.group(1))
                if time.monotonic() - t0 > args.runner_timeout:
                    log('ERROR: timeout del runner')
                    break
            stop_group(runner, 'runner', int_s=10)
        log(f'Runner terminado ({time.monotonic() - t0:.1f} s), '
            f'CSV={csv_path}')

        if csv_path is None or not csv_path.is_file():
            log('ERROR: el runner no reportó CSV')
            return 1

        expected = 4 if args.position_filter == 'ALL' else 1
        rows = count_rows(csv_path)
        out_dir = Path(args.out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(csv_path, out_dir / csv_path.name)
        log(f'CSV copiado a {out_dir / csv_path.name} ({rows} filas)')

        frozen = parse_frozen_world_odom(runner_log_path)
        sidecar = out_dir / f'{csv_path.stem}_world_odom.csv'
        write_frozen_world_odom(sidecar, frozen)
        log(f'World<-odom por episodio ({len(frozen)}) en {sidecar}')
        if args.episode_log and Path(args.episode_log).is_file():
            shutil.copy2(args.episode_log,
                         out_dir / f'{csv_path.stem}_provider.csv')

        if rows != expected:
            log(f'ERROR: {rows} filas, se esperaban {expected}')
            return 1
        return 0

    finally:
        stop_group(runner, 'runner')
        stop_group(recorder, 'overlay_recorder')
        stop_group(probe, 'latency_probe')
        stop_group(launch, 'launch')
        launch_log.close()


if __name__ == '__main__':
    sys.exit(main())
