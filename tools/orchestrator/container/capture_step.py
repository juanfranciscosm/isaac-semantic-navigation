#!/usr/bin/env python3
"""
`capture` step, run inside the ROS 2 Jazzy container while Isaac plays the
scene.

Replicates tools/capture_vlmaps_scenario.sh without the interactive
`read`: same pre-checks (the 3 simulation_interfaces services), the same
recorder parameters (use_sim_time, capture_mode=trigger, camera_frame=
Camera, sync_slop_s=0.10), the same mapping_pose_runner arguments
(vlmaps_mapping_positions.yaml, all Mxxx in file order, settle 3.0 s,
capture timeout 10.0 s) and the same validation (RGB/depth/poses/
timestamps counts and max RGB-depth dt). Neither the recorder nor the
runner is modified. The only configurable items are:

    --global-frame   recorder global_frame (script: odom)
    --data-root      dataset root (script: ~/vlmaps_data_benchmark)

After the capture it measures, for every frame, the relation
World<-<global_frame> in two independent ways:

  (i)  nominal Mxxx base pose in World  o  (TF global->base_link at the
       frame TF stamp)^-1          [base-link based]
  (ii) nominal Mxxx base pose in World  o  T(base_link->Camera)
       o  (camera pose stored in poses.txt)^-1            [camera based]

If the recorder frame is consistent across the 24 frames, both must be
constant. Result: <frames-out> YAML.

--pose-source actual (frame acceptance rule of 2026-11-27, same for every
scene captured with it): while the runner works, /get_entity_state of the
robot is polled at 5 Hz and, at every saved_frame_count increment, the
last sample is stored as the actual World pose of that frame. The two
relations above are then computed with the actual pose instead of the
nominal Mxxx, and a frame is accepted iff
    (a) both relations agree with the per-scene median within
        --max-xy-m / --max-yaw-deg (consistency against the actual pose),
    (b) displacement actual - nominal < --max-displacement-m (xy), and
    (c) tilt of the actual pose < --max-tilt-deg (not tipped over).
mapping_pose_runner gets --pose-tolerance (its own check, unchanged code)
so it does not abort before the rule is applied. The displacement of every
pose is written to the frames YAML and to <frames-out stem>_poses.csv.
--pose-source nominal (default) keeps the previous behaviour.

Exit codes: 0 ok, 1 capture/validation failed, 3 relation inconsistent
or frame rejected by the acceptance rule, 4 Isaac not ready.
"""

import argparse
import csv
import math
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import rclpy
import yaml
from rclpy.duration import Duration
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.time import Time
from scipy.spatial.transform import Rotation
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from simulation_interfaces.srv import GetEntityState
from std_msgs.msg import UInt32
from tf2_ros import Buffer, TransformListener

HERE = Path(__file__).resolve().parent
INDOOR = Path.home() / 'indoor'
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(INDOOR / 'src' / 'vlmaps_goal_provider'))

import ros_checks  # noqa: E402
from vlmaps_goal_provider import frames  # noqa: E402

MAPPING_POSITIONS = INDOOR / 'evaluation' / 'config' / \
    'vlmaps_mapping_positions.yaml'
CAMERA_FRAME = 'Camera'
ROBOT_ENTITY = '/World/jackal_basic/base_link'   # mapping_pose_runner default


def log(msg):
    print(f'[capture_step] {msg}', flush=True)


class TfRecorder(Node):

    def __init__(self, track_actual_pose=False):
        super().__init__('benchmark_mapping_frame_logger')
        self.tf_buffer = Buffer(cache_time=Duration(seconds=3600))
        self.tf_listener = TransformListener(self.tf_buffer, self)
        # Actual World pose of the robot per saved frame (index -> sample).
        self.frame_poses = {}
        self.last_pose = None
        self.last_count = None
        self.pending = None
        if not track_actual_pose:
            return
        self.entity_client = self.create_client(
            GetEntityState, '/get_entity_state')
        qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                         durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(
            UInt32, '/vlmaps_dataset_recorder/saved_frame_count',
            self.on_count, qos)
        self.create_timer(0.2, self.poll_pose)

    def poll_pose(self):
        if self.pending is not None and not self.pending.done():
            return
        if not self.entity_client.service_is_ready():
            return
        request = GetEntityState.Request()
        request.entity = ROBOT_ENTITY
        self.pending = self.entity_client.call_async(request)
        self.pending.add_done_callback(self.on_pose)

    def on_pose(self, future):
        response = future.result()
        if response is None or response.result.result != 1:
            return
        p = response.state.pose
        self.last_pose = {
            'x': p.position.x, 'y': p.position.y, 'z': p.position.z,
            'qx': p.orientation.x, 'qy': p.orientation.y,
            'qz': p.orientation.z, 'qw': p.orientation.w,
            'monotonic': time.monotonic()}

    def on_count(self, msg):
        count = int(msg.data)
        if self.last_count is not None and count == self.last_count + 1 \
                and self.last_pose is not None:
            sample = dict(self.last_pose)
            sample['age_s'] = time.monotonic() - sample.pop('monotonic')
            self.frame_poses[count - 1] = sample
        self.last_count = count


# ---------------------------------------------------------------
# SE(3) helpers
# ---------------------------------------------------------------

def se3(t, q_xyzw):
    m = np.eye(4)
    m[:3, :3] = Rotation.from_quat(q_xyzw).as_matrix()
    m[:3, 3] = t
    return m


def tf_to_se3(transform):
    tr = transform.transform.translation
    rq = transform.transform.rotation
    return se3([tr.x, tr.y, tr.z], [rq.x, rq.y, rq.z, rq.w])


def planar(m):
    yaw = math.atan2(m[1, 0], m[0, 0])
    return frames.make_transform(m[0, 3], m[1, 3], m[2, 3], yaw)


def tilt_deg(m):
    """Angle between the transform z axis and the world z axis."""
    return math.degrees(math.acos(max(-1.0, min(1.0, m[2, 2]))))


# ---------------------------------------------------------------

def load_positions():
    with open(MAPPING_POSITIONS, 'r', encoding='utf-8') as f:
        positions = yaml.safe_load(f)['positions']
    return list(positions.items())


def read_timestamps(path):
    rows = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.startswith('#') or not line.strip():
                continue
            p = line.split()
            rows.append({'index': int(p[0]), 'tf_sec': int(p[5]),
                         'tf_nsec': int(p[6]), 'delta_s': float(p[7])})
    return rows


def validate(out_dir, expected):
    """Same checks as capture_vlmaps_scenario.sh."""
    rgb = len(list((out_dir / 'rgb').glob('*.png')))
    depth = len(list((out_dir / 'depth').glob('*.npy')))
    with open(out_dir / 'poses.txt', 'r', encoding='utf-8') as f:
        poses = sum(1 for _ in f)
    stamps = read_timestamps(out_dir / 'timestamps.txt')
    max_dt = max([r['delta_s'] for r in stamps] or [0.0])
    log('VALIDACION | esperado=%d rgb=%d depth=%d poses=%d timestamps=%d '
        'max_dt=%.9f s' % (expected, rgb, depth, poses, len(stamps), max_dt))
    ok = rgb == depth == poses == len(stamps) == expected
    log('DATASET VALIDO' if ok else 'DATASET INVALIDO')
    return ok, {'rgb': rgb, 'depth': depth, 'poses': poses,
                'timestamps': len(stamps), 'max_rgb_depth_dt_s': max_dt}


def quat_yaw(p):
    return math.atan2(2.0 * (p['qw'] * p['qz'] + p['qx'] * p['qy']),
                      1.0 - 2.0 * (p['qy'] ** 2 + p['qz'] ** 2))


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


def measure_frames(recorder, out_dir, global_frame, max_xy_m, max_yaw_deg,
                   pose_source='nominal', max_displacement_m=None,
                   max_tilt_deg=None):
    positions = load_positions()
    stamps = read_timestamps(out_dir / 'timestamps.txt')
    cam_poses = np.loadtxt(out_dir / 'poses.txt', ndmin=2)

    if not (len(positions) == len(stamps) == len(cam_poses)):
        raise RuntimeError('frames / poses / mapping positions mismatch')

    base_cam = tf_to_se3(recorder.tf_buffer.lookup_transform(
        'base_link', CAMERA_FRAME, Time(), timeout=Duration(seconds=2.0)))

    per_frame = []
    for (pid, p), row, cam in zip(positions, stamps, cam_poses):
        nominal = p
        actual = None
        if pose_source == 'actual':
            actual = recorder.frame_poses.get(row['index'])
            if actual is None or actual['age_s'] > 1.0:
                raise RuntimeError(
                    f'sin pose real válida para el frame {row["index"]} '
                    f'({pid}): {actual}')
            p = actual
        world_base = se3([p['x'], p['y'], p['z']],
                         [p['qx'], p['qy'], p['qz'], p['qw']])
        stamp = Time(seconds=row['tf_sec'], nanoseconds=row['tf_nsec'])

        g_base = tf_to_se3(recorder.tf_buffer.lookup_transform(
            global_frame, 'base_link', stamp, timeout=Duration(seconds=1.0)))
        g_cam_saved = se3(cam[:3], cam[3:7])

        try:
            tf_world_odom = planar(tf_to_se3(
                recorder.tf_buffer.lookup_transform(
                    'world', 'odom', stamp, timeout=Duration(seconds=1.0))))
        except Exception as error:  # world frame may not exist
            tf_world_odom = {'error': str(error)}

        w_g_base = world_base @ np.linalg.inv(g_base)
        w_g_cam = world_base @ base_cam @ np.linalg.inv(g_cam_saved)

        per_frame.append({
            'frame': f'{row["index"]:06d}',
            'mapping_pose': pid,
            'tf_stamp': {'sec': row['tf_sec'], 'nanosec': row['tf_nsec']},
            'world_from_frame_baselink': planar(w_g_base),
            'world_from_frame_camera': planar(w_g_cam),
            'tilt_deg_baselink': tilt_deg(w_g_base),
            'tilt_deg_camera': tilt_deg(w_g_cam),
            'tf_world_to_odom_published': tf_world_odom,
        })
        if actual is not None:
            disp_xy = math.hypot(actual['x'] - nominal['x'],
                                 actual['y'] - nominal['y'])
            disp_yaw = math.degrees(wrap(quat_yaw(actual)
                                         - quat_yaw(nominal)))
            tilt = tilt_deg(world_base)
            per_frame[-1].update({
                'actual_world_pose': {k: actual[k] for k in
                                      ('x', 'y', 'z', 'qx', 'qy', 'qz',
                                       'qw', 'age_s')},
                'actual_yaw_deg': math.degrees(quat_yaw(actual)),
                'displacement_xy_m': disp_xy,
                'displacement_yaw_deg': disp_yaw,
                'actual_tilt_deg': tilt,
                'displacement_ok': disp_xy < max_displacement_m,
                'tilt_ok': tilt < max_tilt_deg,
            })

    result = {'global_frame': global_frame,
              'base_link_to_camera': planar(base_cam)}
    consistent = True
    for method in ('baselink', 'camera'):
        key = f'world_from_frame_{method}'
        median = frames.median_transform([f[key] for f in per_frame])
        max_xy = max_yaw = 0.0
        for f in per_frame:
            dxy, dyaw = frames.transform_difference(f[key], median)
            f[f'deviation_xy_m_{method}'] = dxy
            f[f'deviation_yaw_deg_{method}'] = math.degrees(dyaw)
            max_xy = max(max_xy, dxy)
            max_yaw = max(max_yaw, math.degrees(dyaw))
        ok = max_xy <= max_xy_m and max_yaw <= max_yaw_deg
        consistent = consistent and ok
        for f in per_frame:
            f[f'consistent_{method}'] = (
                f[f'deviation_xy_m_{method}'] <= max_xy_m
                and abs(f[f'deviation_yaw_deg_{method}']) <= max_yaw_deg)
        result[method] = {
            'world_from_frame_median': median,
            'max_deviation_xy_m': max_xy,
            'max_deviation_yaw_deg': max_yaw,
            'consistent': ok,
        }

    result['world_from_odom'] = result['baselink']['world_from_frame_median']
    result['consistent'] = consistent
    result['tolerance_xy_m'] = max_xy_m
    result['tolerance_yaw_deg'] = max_yaw_deg
    result['pose_source'] = pose_source
    pose_text = ('nominal Mxxx World pose (vlmaps_mapping_positions.yaml)'
                 if pose_source == 'nominal' else
                 'actual World pose of the robot (/get_entity_state at the '
                 'saved_frame_count increment)')
    result['method'] = (
        f'{pose_text} combined '
        'with (i) TF <global_frame>->base_link at the frame TF stamp and '
        '(ii) the camera pose stored in poses.txt + TF base_link->Camera')
    if pose_source == 'actual':
        rejected = []
        for f in per_frame:
            f['accepted'] = bool(
                f['consistent_baselink'] and f['consistent_camera']
                and f['displacement_ok'] and f['tilt_ok'])
            if not f['accepted']:
                rejected.append(f['mapping_pose'])
        result['acceptance_rule'] = {
            'consistency_xy_m': max_xy_m,
            'consistency_yaw_deg': max_yaw_deg,
            'max_displacement_xy_m': max_displacement_m,
            'max_tilt_deg': max_tilt_deg,
            'rejected_poses': rejected,
            'accepted': not rejected,
        }
        result['max_displacement_xy_m'] = max(
            f['displacement_xy_m'] for f in per_frame)
    result['frames'] = per_frame
    return result


def write_pose_csv(frames_out, result):
    path = frames_out.with_name(f'{frames_out.stem}_poses.csv')
    cols = ['frame', 'mapping_pose', 'displacement_xy_m',
            'displacement_yaw_deg', 'actual_tilt_deg',
            'deviation_xy_m_baselink', 'deviation_yaw_deg_baselink',
            'deviation_xy_m_camera', 'deviation_yaw_deg_camera', 'accepted']
    with open(path, 'x', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(cols + ['actual_x', 'actual_y', 'actual_yaw_deg'])
        for fr in result['frames']:
            a = fr['actual_world_pose']
            w.writerow([fr[c] if not isinstance(fr[c], float)
                        else round(fr[c], 4) for c in cols]
                       + [round(a['x'], 4), round(a['y'], 4),
                          round(fr['actual_yaw_deg'], 2)])


def services_present(node_names):
    return all(s in node_names for s in ros_checks.REQUIRED_SERVICES)


def stop(proc, name):
    if proc.poll() is not None:
        return
    proc.send_signal(signal.SIGINT)
    try:
        proc.wait(timeout=20)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    log(f'{name} detenido')


def main():
    global MAPPING_POSITIONS
    parser = argparse.ArgumentParser()
    parser.add_argument('--object', required=True)
    parser.add_argument('--condition', required=True)
    parser.add_argument('--frames-out', required=True)
    parser.add_argument('--log-dir', required=True)
    parser.add_argument('--attempt', type=int, default=0,
                        help='Orchestrator attempt number: the recorder log '
                             'becomes <scene>_recorder_attempt_<n>.log. 0 '
                             'keeps the old name.')
    parser.add_argument('--global-frame', default='odom')
    parser.add_argument('--data-root',
                        default=str(Path.home() / 'vlmaps_data_benchmark'))
    parser.add_argument('--positions-file', default=str(MAPPING_POSITIONS),
                        help='Mapping poses (default: the 24 sparse24 '
                             'poses; dense: vlmaps_mapping_positions_'
                             'dense.yaml). All poses, in file order.')
    parser.add_argument('--ready-timeout', type=float, default=300.0)
    parser.add_argument('--max-xy-m', type=float, default=0.05)
    parser.add_argument('--max-yaw-deg', type=float, default=1.0)
    parser.add_argument('--pose-source', choices=['nominal', 'actual'],
                        default='nominal')
    parser.add_argument('--pose-tolerance', type=float, default=0.15,
                        help='mapping_pose_runner --pose-tolerance '
                             '(its default: 0.15)')
    parser.add_argument('--max-displacement-m', type=float, default=0.5)
    parser.add_argument('--max-tilt-deg', type=float, default=10.0)
    args = parser.parse_args()
    MAPPING_POSITIONS = Path(args.positions_file)

    scene = f'{args.object}_{args.condition}'
    out_dir = Path(args.data_root) / scene
    frames_out = Path(args.frames_out)
    log_dir = Path(args.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    for path in (out_dir, frames_out):
        if path.exists():
            log(f'ERROR: ya existe {path}; no se sobrescribe.')
            return 1

    ok, report = ros_checks.wait_until_ready(args.ready_timeout, log=log)
    if not ok:
        log(f'ERROR: Isaac no está listo: {report}')
        return 4

    positions = load_positions()
    map_ids = [pid for pid, _ in positions]
    expected = len(map_ids)

    rclpy.init()
    recorder_tf = TfRecorder(track_actual_pose=args.pose_source == 'actual')
    executor = SingleThreadedExecutor()
    executor.add_node(recorder_tf)
    threading.Thread(target=executor.spin, daemon=True).start()

    recorder = None
    try:
        # Same pre-check as the script (ros2 service list), allowing time
        # for DDS discovery of this fresh node.
        deadline = time.monotonic() + 15.0
        while True:
            names = {n for n, _ in recorder_tf.get_service_names_and_types()}
            if services_present(names):
                break
            if time.monotonic() > deadline:
                log('ERROR: faltan servicios de simulation_interfaces')
                return 1
            time.sleep(0.2)

        Path(args.data_root).mkdir(parents=True, exist_ok=True)
        rec_name = (f'{scene}_recorder_attempt_{args.attempt}.log'
                    if args.attempt else f'{scene}_recorder.log')
        rec_log = open(log_dir / rec_name, 'w', encoding='utf-8')
        recorder = subprocess.Popen(
            ['ros2', 'run', 'vlmaps_dataset_recorder',
             'vlmaps_dataset_recorder', '--ros-args',
             '-p', 'use_sim_time:=true',
             '-p', 'capture_mode:=trigger',
             '-p', f'output_dir:={out_dir}',
             '-p', f'global_frame:={args.global_frame}',
             '-p', f'camera_frame:={CAMERA_FRAME}',
             '-p', 'sync_slop_s:=0.10'],
            stdout=rec_log, stderr=subprocess.STDOUT)

        ready = False
        for _ in range(50):
            names = {n for n, _ in recorder_tf.get_service_names_and_types()}
            if '/vlmaps_dataset_recorder/capture' in names:
                ready = True
                break
            time.sleep(0.2)
        if not ready:
            log('ERROR: recorder no inició')
            return 1

        log(f'Capturando {expected} poses | global_frame='
            f'{args.global_frame} | output={out_dir}')
        t0 = time.monotonic()
        runner = subprocess.run(
            ['ros2', 'run', 'vlmaps_dataset_recorder', 'mapping_pose_runner',
             '--positions-file', str(MAPPING_POSITIONS),
             '--positions', *map_ids,
             '--settle-time', '3.0',
             '--capture-timeout', '10.0',
             '--pose-tolerance', str(args.pose_tolerance)])
        capture_s = time.monotonic() - t0
        log(f'mapping_pose_runner exit={runner.returncode} '
            f'({capture_s:.1f} s)')

        stop(recorder, 'recorder')
        rec_log.close()

        if runner.returncode != 0:
            return 1

        valid, counts = validate(out_dir, expected)
        if not valid:
            return 1

        result = measure_frames(recorder_tf, out_dir, args.global_frame,
                                args.max_xy_m, args.max_yaw_deg,
                                args.pose_source, args.max_displacement_m,
                                args.max_tilt_deg)
        result['scene'] = scene
        result['dataset_dir'] = str(out_dir)
        result['capture_wall_s'] = capture_s
        result['validation'] = counts

        frames_out.parent.mkdir(parents=True, exist_ok=True)
        with open(frames_out, 'x', encoding='utf-8') as f:
            yaml.safe_dump(result, f, sort_keys=False)

        if args.pose_source == 'actual':
            write_pose_csv(frames_out, result)
            for f in result['frames']:
                log(f'{f["mapping_pose"]}: desplazamiento '
                    f'{f["displacement_xy_m"]:.3f} m '
                    f'{f["displacement_yaw_deg"]:+.1f} deg, inclinación '
                    f'{f["actual_tilt_deg"]:.2f} deg, consistencia '
                    f'{f["deviation_xy_m_baselink"]:.4f} m / '
                    f'{f["deviation_yaw_deg_baselink"]:.3f} deg -> '
                    f'{"OK" if f["accepted"] else "RECHAZADO"}')
            rule = result['acceptance_rule']
            log(f'Regla de aceptación: '
                f'{"ACEPTADA" if rule["accepted"] else "RECHAZADA"} '
                f'(rechazadas: {rule["rejected_poses"]})')

        for method in ('baselink', 'camera'):
            r = result[method]
            w = r['world_from_frame_median']
            log(f'World<-{args.global_frame} [{method}] median=('
                f'{w["x"]:.4f}, {w["y"]:.4f}, '
                f'{math.degrees(w["yaw"]):.3f} deg) | max dev '
                f'xy={r["max_deviation_xy_m"]:.4f} m '
                f'yaw={r["max_deviation_yaw_deg"]:.3f} deg | '
                f'consistente={r["consistent"]}')

        if args.pose_source == 'actual':
            return 0 if result['acceptance_rule']['accepted'] else 3
        return 0 if result['consistent'] else 3

    finally:
        if recorder is not None:
            stop(recorder, 'recorder')
        executor.shutdown()
        recorder_tf.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    # The rclpy executor runs in a daemon thread; tearing it down at
    # interpreter exit can abort ("terminate called without an active
    # exception", exit 134) and mask the real result, so exit directly.
    code = main()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)
