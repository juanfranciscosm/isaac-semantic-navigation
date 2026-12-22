"""
Implementation of the orchestrator steps.

Every step function receives (ctx, scene, attempt) and returns a short
detail string on success or raises StepError / TimeoutError. Steps never
overwrite an existing dataset, map or targets file; a failed attempt may
only remove what that same attempt created (README_VLMAPS_60_MAPS §19).
"""

import csv
import math
import os
import shutil
import subprocess
import sys
import re
import time
from pathlib import Path

import yaml

import config
import ros_container
import scenes as scenes_mod
from isaac_session import IsaacSession, isaac51_processes

sys.path.insert(0, str(config.INDOOR / 'src' / 'vlmaps_goal_provider'))
from vlmaps_goal_provider import frames  # noqa: E402


class StepError(RuntimeError):
    pass


class SkipStep(Exception):
    """Step not applicable (e.g. missing scene USD)."""


class NoRetry(StepError):
    """Deterministic failure: the step is marked failed without a retry."""


class UsdOverride:
    """Scene proxy whose .usd is another file (same name and paths)."""

    def __init__(self, scene, usd):
        self._scene = scene
        self.usd = Path(usd)

    def __getattr__(self, item):
        return getattr(self._scene, item)


def scene_log(scene, step):
    return config.LOG_DIR / scene.name / f'{step}.log'


def clean_host_env():
    """Environment without any sourced ROS / conda Python paths."""
    env = os.environ.copy()
    for var in ('PYTHONPATH', 'AMENT_PREFIX_PATH', 'COLCON_PREFIX_PATH',
                'CMAKE_PREFIX_PATH', 'ROS_DISTRO', 'ROS_VERSION',
                'ROS_PYTHON_VERSION', 'ROS_LOCALHOST_ONLY',
                'CONDA_PREFIX', 'CONDA_DEFAULT_ENV', 'CONDA_SHLVL',
                'VIRTUAL_ENV'):
        env.pop(var, None)
    conda_bin = str(Path.home() / 'miniconda3' / 'bin')
    if conda_bin not in env.get('PATH', ''):
        env['PATH'] = conda_bin + ':' + env.get('PATH', '')
    return env


def append_log(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'a', encoding='utf-8') as f:
        f.write(text)


def run_host(cmd, log_path, timeout_s, cwd=None, env=None):
    append_log(log_path, f'\n===== {time.ctime()} {" ".join(cmd)}\n')
    with open(log_path, 'ab') as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, cwd=cwd, env=env,
                                start_new_session=True)
        try:
            return proc.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            os.killpg(os.getpgid(proc.pid), 15)
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                os.killpg(os.getpgid(proc.pid), 9)
            raise TimeoutError(f'{cmd[0]} excedió {timeout_s} s')


def require_usd(scene):
    if scene.usd is None:
        raise SkipStep('MISSING_SCENE: no existe USD (ni snapshot ni src)')
    return scene.usd


def with_isaac(ctx, scene, step, body, usd=None):
    """Fresh Isaac instance for the duration of `body()`."""
    require_usd(scene)
    session = IsaacSession(UsdOverride(scene, usd) if usd else scene,
                           scene_log(scene, f'{step}_isaac'),
                           headless=not ctx.gui)
    t0 = time.monotonic()
    try:
        status = session.start()
        ctx.metrics(scene, step, 'isaac_boot_wall_s',
                    round(time.monotonic() - t0, 1))
        ctx.metrics(scene, step, 'isaac_stage_load_s',
                    round(status.get('load_time_s', 0.0), 1))
        ctx.current_isaac_pid = session.pid
        return body()
    finally:
        ctx.current_isaac_pid = None
        session.stop()


# -----------------------------------------------------------------
# capture
# -----------------------------------------------------------------

def capture_usd_copy(scene):
    """Byte-identical copy of the scene USD outside scene/ (payload
    ./rover/graphs_diff_drive.usd unresolved); md5 checked."""
    src = scene.usd
    dst = config.CAPTURE_USD_DIR / scene.name / src.name
    if (dst.parent / config.CAPTURE_UNRESOLVED_PAYLOAD).exists():
        raise NoRetry(f'{dst.parent} contiene rover/: el payload resolvería')
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    if scenes_mod.md5sum(dst) != scenes_mod.md5sum(src):
        raise NoRetry(f'md5 distinto entre {src} y {dst}')
    if scene.name in config.CAPTURE_ROBOT_OVERRIDE_SCENES:
        return capture_usd_robot_override(scene, dst)
    return dst


def capture_usd_robot_override(scene, byte_copy):
    """Capture-only copy with the /World/jackal_basic subtree as in the I0
    USD of the family (config.CAPTURE_ROBOT_OVERRIDE_SCENES). Rebuilt from
    the byte copy on every attempt, in its own directory; verified by
    usd_capture_override.py (only robot attributes change)."""
    reference = scenes_mod.Scene(scene.object_name, 'I0').original_usd
    if reference is None:
        raise NoRetry(f'No existe la I0 de {scene.object_name}')
    out_dir = config.CAPTURE_USD_DIR / f'{scene.name}_robot_override'
    dst = out_dir / byte_copy.name
    report = out_dir / 'override_report.json'
    if (out_dir / config.CAPTURE_UNRESOLVED_PAYLOAD).exists():
        raise NoRetry(f'{out_dir} contiene rover/: el payload resolvería')
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in (dst, report):
        if f.exists():
            f.unlink()
    shutil.copyfile(byte_copy, dst)
    env = clean_host_env()
    lib = str(config.ISAAC_USD_LIBS)
    env['PYTHONPATH'] = lib
    env['LD_LIBRARY_PATH'] = f'{lib}/bin:{lib}/lib'
    log = scene_log(scene, 'capture')
    code = run_host(
        ['bash', str(config.ISAAC_PYTHON),
         str(config.CAPTURE_ROBOT_OVERRIDE_TOOL), '--src', str(scene.usd),
         '--reference', str(reference), '--dst', str(dst),
         '--report', str(report)],
        log, 600, cwd=str(out_dir), env=env)
    if code != 0:
        raise NoRetry(f'override del robot falló (exit {code}, {report})')
    append_log(log, f'\n[orchestrator] override del robot para la captura: '
               f'{dst} (referencia {reference}; informe {report})\n')
    return dst


def check_payload_unresolved(scene, usd_copy, offset):
    """The Isaac log of this attempt (from byte `offset`; the log is
    appended across attempts) must report the unresolved payload."""
    log_path = scene_log(scene, 'capture_isaac')
    expected = str(usd_copy.parent / 'rover' / 'graphs_diff_drive.usd')
    with open(log_path, 'r', encoding='utf-8', errors='replace') as f:
        f.seek(offset)
        for line in f:
            if 'Could not open asset' in line and expected in line:
                return line.strip()
    return None


def reject_capture(scene):
    """Dataset rejected by the acceptance rule: moved (not deleted) out of
    ~/vlmaps_data_benchmark so it is never built."""
    stamp = time.strftime('%Y%m%d_%H%M%S')
    dst = config.REJECTED_CAPTURES / f'{scene.name}_{stamp}'
    dst.mkdir(parents=True)
    if scene.dataset_dir.exists():
        shutil.move(str(scene.dataset_dir), str(dst / 'dataset'))
    for f in scene.mapping_frames_file.parent.glob(
            f'{scene.mapping_frames_file.stem}*'):
        shutil.move(str(f), str(dst / f.name))
    return dst


def step_capture(ctx, scene, attempt):
    require_usd(scene)
    dataset = scene.dataset_dir
    frames_file = scene.mapping_frames_file
    usd_copy = capture_usd_copy(scene)

    if dataset.exists():
        raise StepError(
            f'Ya existe {dataset}; no se sobrescribe un dataset existente.')
    if frames_file.exists():
        raise StepError(f'Ya existe {frames_file}; no se sobrescribe.')

    log_dir = config.LOG_DIR / scene.name

    def body():
        with ctx.monitor(scene, 'capture'):
            return _capture_container()

    def _capture_container():
        code = ros_container.run_in_container(
            'capture', scene.name,
            ['python3', str(config.CONTAINER_TOOLS / 'capture_step.py'),
             '--object', scene.object_name,
             '--condition', scene.condition,
             '--frames-out', str(frames_file),
             '--global-frame', 'odom',
             '--data-root', str(config.VLMAPS_DATA),
             '--log-dir', str(log_dir),
             '--attempt', str(attempt),
             '--max-xy-m', str(config.MAPPING_FRAME_MAX_XY_M),
             '--max-yaw-deg', str(config.MAPPING_FRAME_MAX_YAW_DEG),
             '--pose-source', config.CAPTURE_POSE_SOURCE,
             '--pose-tolerance', str(config.CAPTURE_RUNNER_POSE_TOLERANCE_M),
             '--max-displacement-m', str(config.CAPTURE_MAX_DISPLACEMENT_M),
             '--max-tilt-deg', str(config.CAPTURE_MAX_TILT_DEG)]
            + ([] if config.MAPPING_PROTOCOL == 'sparse24' else
               ['--positions-file', str(config.MAPPING_POSITIONS)]),
            scene_log(scene, 'capture'),
            config.TIMEOUTS['capture'])
        return code

    created_by_us = not dataset.exists()
    isaac_log = scene_log(scene, 'capture_isaac')
    log_offset = isaac_log.stat().st_size if isaac_log.exists() else 0
    cap_log = scene_log(scene, 'capture')
    cap_offset = cap_log.stat().st_size if cap_log.exists() else 0
    t0 = time.monotonic()
    try:
        code = with_isaac(ctx, scene, 'capture', body, usd=usd_copy)
    except BaseException:
        if created_by_us:
            discard_failed_capture(scene)
        raise

    unresolved = check_payload_unresolved(scene, usd_copy, log_offset)
    append_log(scene_log(scene, 'capture'),
               f'\n[orchestrator] USD de captura {usd_copy} '
               f'(md5 {scenes_mod.md5sum(usd_copy)}); payload sin resolver: '
               f'{bool(unresolved)}\n')
    if not unresolved:
        if created_by_us:
            discard_failed_capture(scene)
        raise NoRetry('el log de Isaac no muestra "Could not open asset" '
                      f'para {config.CAPTURE_UNRESOLVED_PAYLOAD}')

    if code == 3 and config.CAPTURE_POSE_SOURCE == 'actual':
        info = {}
        if frames_file.exists():
            with open(frames_file, 'r', encoding='utf-8') as f:
                info = yaml.safe_load(f)
        rule = info.get('acceptance_rule', {})
        moved = reject_capture(scene)
        raise NoRetry(
            f'regla de aceptación: rechazadas {rule.get("rejected_poses")} '
            f'(dataset movido a {moved})')

    if code == 3:
        # The dataset itself is valid, but World<-odom is not constant:
        # keep everything for inspection and stop the pipeline.
        ctx.fatal = (
            f'{scene.name}: World<-odom inconsistente en el mapeo '
            f'(ver {frames_file}). Revisión manual necesaria.')
        raise StepError(ctx.fatal)

    if code != 0 and config.CAPTURE_POSE_SOURCE == 'actual':
        # mapping_pose_runner aborts by itself when a settled pose is
        # farther than --pose-tolerance (= CAPTURE_MAX_DISPLACEMENT_M) from
        # the nominal one: that is a rejection by the acceptance rule, not
        # an infrastructure failure -> no retry, partial dataset kept.
        with open(cap_log, 'rb') as f:
            f.seek(cap_offset)
            tail = f.read().decode('utf-8', 'replace')
        m = re.search(r'RuntimeError: ([A-Z]\d+) pose error too large: '
                      r'([0-9.]+) m', tail)
        if m:
            moved = reject_capture(scene)
            raise NoRetry(
                f'regla de aceptación: {m.group(1)} desplazada '
                f'{m.group(2)} m > {config.CAPTURE_MAX_DISPLACEMENT_M} m '
                f'(mapping_pose_runner abortó; dataset parcial movido a '
                f'{moved})')

    if code != 0:
        if created_by_us:
            discard_failed_capture(scene)
        raise StepError(f'capture_step.py exit={code}')

    with open(frames_file, 'r', encoding='utf-8') as f:
        info = yaml.safe_load(f)
    ctx.metrics(scene, 'capture', 'capture_wall_s',
                round(info['capture_wall_s'], 1))
    ctx.metrics(scene, 'capture', 'capture_step_wall_s',
                round(time.monotonic() - t0, 1))
    size = sum(f.stat().st_size for f in dataset.rglob('*') if f.is_file())
    ctx.metrics(scene, 'capture', 'dataset_size_bytes', size)
    dev = info['baselink']
    detail = (f'dev_xy={dev["max_deviation_xy_m"]:.4f}m '
              f'dev_yaw={dev["max_deviation_yaw_deg"]:.3f}deg')
    if 'max_displacement_xy_m' in info:
        ctx.metrics(scene, 'capture', 'max_pose_displacement_m',
                    round(info['max_displacement_xy_m'], 3))
        detail += (f' max_disp={info["max_displacement_xy_m"]:.3f}m '
                   'payload=unresolved')
    return detail


def discard_failed_capture(scene):
    """README §19: remove ONLY the incomplete dataset of this scenario."""
    dataset = scene.dataset_dir
    if dataset.exists():
        assert dataset.parent == config.VLMAPS_DATA and \
            dataset.name == scene.name
        shutil.rmtree(dataset)
    if scene.mapping_frames_file.exists():
        scene.mapping_frames_file.unlink()


# -----------------------------------------------------------------
# build
# -----------------------------------------------------------------

def step_build(ctx, scene, attempt):
    require_usd(scene)
    if not scene.dataset_dir.is_dir():
        raise StepError(f'No existe dataset {scene.dataset_dir}')
    if scene.map_file.exists():
        raise StepError(f'Ya existe {scene.map_file}; no se sobrescribe.')
    running = isaac51_processes()
    if running:
        raise StepError(
            'Isaac 5.1 está corriendo; no se construyen mapas en paralelo '
            '(contaminaría las mediciones).')

    map_dir = scene.map_file.parent
    map_dir_existed = map_dir.exists()

    t0 = time.monotonic()
    try:
        with ctx.monitor(scene, 'build'):
            if config.MAPPING_PROTOCOL == 'sparse24' and \
                    config.RUN_TAG is None:
                cmd = ['bash', str(config.VLMAPS_REPO / 'tools'
                                   / 'build_vlmaps_scene_map.sh'), scene.name]
            else:
                # same commands as the fork script, dataset as argument
                cmd = ['bash', str(config.INDOOR / 'tools' / 'orchestrator'
                                   / 'vlmaps_build_dataset.sh'),
                       str(scene.dataset_dir)]
            code = run_host(
                cmd,
                scene_log(scene, 'build'), config.TIMEOUTS['build'],
                cwd=str(config.VLMAPS_REPO), env=clean_host_env())
    except BaseException:
        if not map_dir_existed and map_dir.exists():
            shutil.rmtree(map_dir)
        raise
    wall = time.monotonic() - t0

    if code != 0 or not scene.map_file.is_file() or \
            scene.map_file.stat().st_size == 0:
        if not map_dir_existed and map_dir.exists():
            shutil.rmtree(map_dir)
        raise StepError(f'build_vlmaps_scene_map.sh exit={code}')

    size = scene.map_file.stat().st_size
    ctx.metrics(scene, 'build', 'build_wall_s', round(wall, 1))
    ctx.metrics(scene, 'build', 'map_size_bytes', size)
    return f'{wall:.0f}s map={size / 1e6:.1f}MB'


# -----------------------------------------------------------------
# localize
# -----------------------------------------------------------------

def write_mapodom_positions(scene):
    with open(scene.mapping_frames_file, 'r', encoding='utf-8') as f:
        mapping = yaml.safe_load(f)
    w_o_map = mapping['world_from_odom']
    map_from_world = frames.inverse(w_o_map)

    with open(scene.positions_file, 'r', encoding='utf-8') as f:
        world_positions = yaml.safe_load(f)

    out = {
        'object': world_positions.get('object'),
        'frame': 'odom (mapping session)',
        'source_file': str(scene.positions_file),
        'world_from_odom_mapping': w_o_map,
        'note': (
            'P1-P4 of <object>_positions.yaml (Isaac World) expressed in '
            'the mapping odom frame of the VLMap, so that '
            'localize_vlmaps_target.py selects the nearest instance and '
            'orients the goal in the same frame as the map.'),
        'positions': {},
    }

    for pid, p in world_positions['positions'].items():
        yaw_w = frames.quaternion_to_yaw(
            float(p['qx']), float(p['qy']), float(p['qz']), float(p['qw']))
        x, y, yaw = frames.apply_pose2d(
            map_from_world, float(p['x']), float(p['y']), yaw_w)
        _, _, z = frames.apply_point(map_from_world, 0.0, 0.0, float(p['z']))
        out['positions'][pid] = {
            'x': x, 'y': y, 'z': z,
            'qx': 0.0, 'qy': 0.0,
            'qz': math.sin(yaw / 2.0), 'qw': math.cos(yaw / 2.0),
            'world_x': float(p['x']), 'world_y': float(p['y']),
        }

    path = scene.mapodom_positions_file
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    with open(tmp, 'w', encoding='utf-8') as f:
        yaml.safe_dump(out, f, sort_keys=False)
    os.replace(tmp, path)
    return path


def step_localize(ctx, scene, attempt, protocol):
    """
    VLMaps query of protocol A (exact CLIPSeg prompt) or B (short category
    name) on the scene map. tools/orchestrator/vlmaps_localize.py reproduces
    the fork's localize_vlmaps_target.py with its own functions and also
    exports the instance points needed for the nearest-point goal.
    """
    require_usd(scene)
    step = f'localize_{protocol}'
    out = scene.targets_file(protocol)
    if out.exists():
        raise StepError(f'Ya existe {out}; no se sobrescribe.')
    if not scene.map_file.is_file():
        raise StepError(f'No existe mapa {scene.map_file}')
    if not scene.mapping_frames_file.is_file():
        raise StepError(f'No existe {scene.mapping_frames_file}')

    positions = write_mapodom_positions(scene)
    query, same_as_a = scenes_mod.vlmaps_query(
        scene.object_name, protocol, ctx.prompts)

    env = clean_host_env()
    env['PYTHONPATH'] = str(config.VLMAPS_REPO)
    # OpenCV 4.1.2 (pinned by the fork) segfaults in the parallel
    # cv2.connectedComponentsWithStats with 20 threads on this machine
    # (reproduced standalone with the boxes_I0 'box' mask; fine with <= 8
    # threads). One thread = the sequential reference algorithm, same
    # components.
    env['OPENCV_FOR_THREADS_NUM'] = '1'
    python = str(Path.home() / 'miniconda3' / 'envs' / config.VLMAPS_ENV
                 / 'bin' / 'python')
    tmp_out = config.RUNTIME_DIR / scene.name / f'{scene.name}_{step}.yaml'
    tmp_out.parent.mkdir(parents=True, exist_ok=True)
    if tmp_out.exists():
        tmp_out.unlink()

    log_path = scene_log(scene, step)
    t0 = time.monotonic()
    with ctx.monitor(scene, step):
        code = run_host(
            [python, str(config.VLMAPS_LOCALIZE),
             '--scenario', scene.name,
             '--query', query,
             '--positions-file', str(positions),
             '--output', str(tmp_out),
             # always explicit: under a run tag the sparse24 maps live in
             # vlmaps_data_benchmark_<tag>, not in the script's default
             '--data-root', str(config.VLMAPS_DATA)]
            + ([] if config.POSTPROCESS != 'fov' else
               ['--frames-dir', str(config.FRAMES_DIR),
                '--start-frames-dir', str(config.START_FRAMES_DIR)]),
            log_path, config.TIMEOUTS[step],
            cwd=str(config.VLMAPS_REPO), env=env)
    wall = time.monotonic() - t0
    ctx.metrics(scene, step, 'localize_wall_s', round(wall, 1))

    if code != 0 or not tmp_out.is_file():
        raise StepError(f'vlmaps_localize.py exit={code}')

    with open(tmp_out, 'r', encoding='utf-8') as f:
        result = yaml.safe_load(f)
    for key, value in (result.get('timings_s') or {}).items():
        ctx.metrics(scene, step, f'query_{key}', value)
    ctx.metrics(scene, step, 'positive_voxels', result['positive_voxels'])
    ctx.metrics(scene, step, 'instance_count', result['instance_count'])

    write_targets(out, result, positions, protocol, query, same_as_a)
    tmp_out.unlink()
    if result['positive_voxels'] == 0:
        return f'query={query!r} NO_SEMANTIC_VOXELS'
    return (f'query={query!r} voxels={result["positive_voxels"]} '
            f'instances={result["instance_count"]}')


def write_targets(out, result, positions_file, protocol, query, same_as_a):
    result = dict(result)
    result['generated_by'] = {
        'tool': (('tools/orchestrator/vlmaps_localize.py (fork functions of '
                  'tools/localize_vlmaps_target.py, unchanged)')
                 if config.POSTPROCESS == 'merge2m' else
                 (f'tools/orchestrator/{config.VLMAPS_LOCALIZE.name} (fork '
                  'get_pos / get_nearest_pos, unchanged)')),
        'postprocess': config.POSTPROCESS,
        'protocol': protocol,
        'query': query,
        'query_same_as_protocol_a': bool(same_as_a),
        'protocols_file': 'evaluation/config/vlmaps_protocols.yaml',
        'positions_file': str(positions_file),
        'positions_frame': 'odom (mapping session)',
        'generated_at': time.strftime('%Y-%m-%dT%H:%M:%S'),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive create: never overwrite.
    with open(out, 'x', encoding='utf-8') as f:
        yaml.safe_dump(result, f, sort_keys=False)


# -----------------------------------------------------------------
# eval
# -----------------------------------------------------------------

def step_eval(ctx, scene, attempt, method, protocol=None):
    require_usd(scene)
    log_dir = config.LOG_DIR / scene.name
    stamp = time.strftime('%Y%m%d_%H%M%S')
    extra = []

    if method == 'vlmaps':
        step = f'eval_vlmaps_{protocol}'
        targets = scene.targets_file(protocol)
        if not targets.is_file():
            raise StepError(f'No existe {targets}')
        if not scene.mapping_frames_file.is_file():
            raise StepError(f'No existe {scene.mapping_frames_file}')
        out_dir = scene.vlmaps_results_dir(protocol)
        label = (f'{scene.name}_vlmaps_{protocol}'
                 if config.MAPPING_PROTOCOL == 'sparse24' else
                 f'{scene.name}_vlmaps_{config.MAPPING_PROTOCOL}_{protocol}')
        if config.POSTPROCESS != 'merge2m':
            label = f'{label}_{config.POSTPROCESS}'
        episode_log = log_dir / f'{label}_provider_{stamp}.csv'
        extra = ['--episode-log', str(episode_log),
                 '--launch-arg', f'targets_file:={targets}',
                 # always explicit: the launch default is the untagged
                 # evaluation/automation/frames/ (same file without a tag)
                 '--launch-arg', 'mapping_world_odom_file:='
                 f'{scene.mapping_frames_file}']
    else:
        step = 'eval_clipseg'
        out_dir = (config.CLIPSEG_RERUN_RESULTS / scene.object_name
                   / scene.condition / 'csv')
        label = (f'{scene.name}_clipseg_{config.RUN_TAG}' if config.RUN_TAG
                 else f'{scene.name}_clipseg_rerun')
        latency_csv = out_dir / f'{label}_{stamp}_latency.csv'
        extra = ['--latency-probe', str(latency_csv)]
        if config.CLIPSEG_THRESHOLD is not None:
            extra += ['--launch-arg',
                      f'threshold:={config.CLIPSEG_THRESHOLD:.2f}']
    overlay_dir = None
    if config.OVERLAYS:
        overlay_dir = config.OVERLAYS_DIR / f'{label}_{stamp}'
        extra += ['--overlay-dir', str(overlay_dir)]

    def body():
        with ctx.monitor(scene, step):
            return ros_container.run_in_container(
                step, scene.name,
                ['python3', str(config.CONTAINER_TOOLS / 'eval_step.py'),
                 '--method', method,
                 '--object', scene.object_name,
                 '--condition', scene.condition,
                 '--scenario-label', label,
                 '--out-dir', str(out_dir),
                 '--log-dir', str(log_dir),
                 '--attempt', str(attempt),
                 '--position-filter', ctx.position_filter] + extra,
                scene_log(scene, step),
                config.TIMEOUTS[step])

    t0 = time.monotonic()
    code = with_isaac(ctx, scene, step, body)
    ctx.metrics(scene, step, 'eval_wall_s', round(time.monotonic() - t0, 1))
    if method == 'clipseg':
        summary = latency_csv.with_name(f'{latency_csv.stem}_summary.csv')
        if summary.is_file():
            with open(summary, encoding='utf-8', newline='') as f:
                for key, value in next(csv.DictReader(f)).items():
                    ctx.metrics(scene, step, f'clipseg_{key}', value)
    if code != 0:
        raise StepError(f'eval_step.py exit={code}')
    if config.RUN_TAG:
        write_run_meta(ctx, scene, method, protocol, out_dir, label, stamp,
                       overlay_dir)
    return f'csv in {out_dir}'


def _cmd_out(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True,
                              timeout=60).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ''


def write_run_meta(ctx, scene, method, protocol, out_dir, label, stamp,
                   overlay_dir):
    """<label>_<stamp>_meta.json next to the runner CSV: what the CSV does
    not record (threshold, prompt, USD actually opened, commit, driver)."""
    import json
    prompts = ctx.prompts[scene.object_name]
    if method == 'clipseg':
        threshold = (config.CLIPSEG_THRESHOLD
                     if config.CLIPSEG_THRESHOLD is not None
                     else prompts['threshold'])
        query = prompts['prompt']
    else:
        threshold = None
        query = scenes_mod.vlmaps_query(scene.object_name, protocol,
                                        ctx.prompts)[0]
    kind = config.runtime_usd_kind(scene.name, scene.object_name)
    isaac_version = config.HOME / 'isaacsim_5.1' / 'VERSION'
    meta = {
        'scene': scene.name, 'method': method, 'protocol': protocol,
        'run_tag': config.RUN_TAG, 'label': label, 'stamp': stamp,
        'mapping_protocol': config.MAPPING_PROTOCOL,
        'postprocess': config.POSTPROCESS,
        'prompt': query, 'threshold': threshold,
        'max_rate_hz': prompts['max_rate_hz'] if method == 'clipseg'
        else None,
        'usd': str(scene.usd), 'usd_md5': scenes_mod.md5sum(scene.usd),
        'usd_runtime_kind': kind,
        'usd_original': str(scene.original_usd),
        'usd_original_md5': scenes_mod.md5sum(scene.original_usd),
        'git_commit': _cmd_out(['git', '-C', str(config.INDOOR),
                                'rev-parse', 'HEAD']),
        'git_dirty_files': _cmd_out(['git', '-C', str(config.INDOOR),
                                     'status', '--porcelain',
                                     '--untracked-files=no']).splitlines(),
        'nvidia_driver': _cmd_out(['nvidia-smi',
                                   '--query-gpu=driver_version',
                                   '--format=csv,noheader']),
        'isaac_sim': (isaac_version.read_text().strip()
                      if isaac_version.is_file() else ''),
        'overlay_dir': str(overlay_dir) if overlay_dir else None,
    }
    runner_csvs = sorted(
        (p for p in out_dir.glob(f'{label}_*.csv')
         if re.fullmatch(rf'{re.escape(label)}_\d{{8}}_\d{{6}}', p.stem)),
        key=lambda p: p.stat().st_mtime)
    meta['runner_csv'] = str(runner_csvs[-1]) if runner_csvs else ''
    path = out_dir / f'{label}_{stamp}_meta.json'
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(meta, f, indent=1)


STEP_FUNCTIONS = {
    'capture': step_capture,
    'build': step_build,
    'localize_A': lambda ctx, s, a: step_localize(ctx, s, a, 'A'),
    'localize_B': lambda ctx, s, a: step_localize(ctx, s, a, 'B'),
    'eval_vlmaps_A': lambda ctx, s, a: step_eval(ctx, s, a, 'vlmaps', 'A'),
    'eval_vlmaps_B': lambda ctx, s, a: step_eval(ctx, s, a, 'vlmaps', 'B'),
    'eval_clipseg': lambda ctx, s, a: step_eval(ctx, s, a, 'clipseg'),
}
