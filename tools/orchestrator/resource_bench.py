#!/usr/bin/env python3
"""
Controlled resource measurement of the definitive run, step (c)
(2026-12-09; checklist §4, minimal version). One scene, same PC and GPU,
nothing else running (fails if Isaac 5.1 is up), warm-up first:

  lseg      LSeg per-frame latency + peak VRAM (tools/analysis/
            lseg_latency_bench.py, `vlmaps` conda env), on the 24 sparse24
            RGB frames of the scene, 5 warm-up frames, 5 passes.
  clipseg   CLIPSeg per-frame latency + peak VRAM (container/
            clipseg_latency_bench.py, ROS container), same frames, same
            warm-up and passes, threshold --clipseg-threshold.
  build     1 warm-up S24 build (not recorded), then --reps S24 builds and
            --reps Dense builds of the scene, each on a fresh full copy of
            its dataset (without vlmap_cam/) in ~/vlmaps_bench_resources/;
            wall time, map size and 1 Hz peaks (VRAM per process, RSS) of
            resource_monitor. The copy is deleted after its build; the
            original datasets and maps are only read.

Outputs in --out (default evaluation/automation/final/resources_bench/):
builds.csv, lseg/ and clipseg/ (frame CSV + summary JSON), monitor CSVs,
summary.csv and bench.log. Resumable: what exists is not repeated.
--deadline HH:MM: an item is not started if its estimate ends after it.

    python3 tools/orchestrator/resource_bench.py --scene boxes_I0 \
        [--reps 5] [--deadline 08:45]
"""

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import config  # noqa: E402
import resource_monitor  # noqa: E402
import ros_container  # noqa: E402
from isaac_session import isaac51_processes  # noqa: E402
from steps import clean_host_env  # noqa: E402

# Bench processes are classified in THIS process only (the GROUPS of the
# benchmark runs are not changed).
resource_monitor.GROUPS = dict(resource_monitor.GROUPS)
resource_monitor.GROUPS['lseg_bench'] = ['lseg_latency_bench.py']
resource_monitor.GROUPS['clipseg_bench'] = ['clipseg_latency_bench.py']

BENCH_DATA = config.HOME / 'vlmaps_bench_resources'
ESTIMATE_S = {'lseg': 600, 'clipseg': 600, 'sparse24': 120, 'dense': 900}
BUILD_FIELDS = ['protocol', 'rep', 'warmup', 'started_at', 'wall_s',
                'map_size_bytes', 'frames', 'vlmaps_build_vram_peak_mib',
                'vlmaps_build_rss_peak_mib', 'gpu_total_used_peak_mib',
                'gpu_total_used_idle_mib', 'monitor_csv', 'exit']


def log(out, text):
    line = f'[{time.strftime("%F %T")}] {text}'
    print(line, flush=True)
    with open(out / 'bench.log', 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def deadline_epoch(text):
    if not text:
        return None
    hh, mm = (int(x) for x in text.split(':'))
    now = time.localtime()
    target = time.mktime((now.tm_year, now.tm_mon, now.tm_mday, hh, mm, 0,
                          0, 0, -1))
    return target + 86400 if target <= time.time() else target


class Stop(Exception):
    pass


def guard(out, deadline, item, estimate_s):
    if isaac51_processes():
        raise Stop('Isaac 5.1 está corriendo: no se mide con Isaac activo')
    if deadline and time.time() + estimate_s > deadline:
        raise Stop(f'{item}: estimado {estimate_s / 60:.0f} min, no termina '
                   'antes del corte')
    log(out, f'inicio {item}')


def monitored(path, fn):
    mon = resource_monitor.ResourceMonitor(path)
    mon.start()
    try:
        result = fn()
    finally:
        peaks = mon.stop()
    return result, peaks


def conda_cmd(script_args):
    base = config.HOME / 'miniconda3'
    return ['bash', '-c',
            f'source "{base}/etc/profile.d/conda.sh" && conda activate '
            f'{config.VLMAPS_ENV} && cd "{config.VLMAPS_REPO}" && '
            + ' '.join(f"'{a}'" for a in script_args)]


def bench_lseg(out, frames_dir):
    target = out / 'lseg'
    if (target / 'lseg_latency_summary.json').exists():
        return
    cmd = conda_cmd(['python', str(config.INDOOR / 'tools' / 'analysis'
                                   / 'lseg_latency_bench.py'),
                     '--frames-dir', str(frames_dir),
                     '--out-dir', str(target)])
    with open(out / 'lseg.log', 'ab') as lg:
        code, peaks = monitored(
            out / 'monitor_lseg.csv',
            lambda: subprocess.run(cmd, stdout=lg, stderr=subprocess.STDOUT,
                                   env=clean_host_env(),
                                   timeout=3600).returncode)
    with open(out / 'monitor_lseg_peaks.json', 'w') as f:
        json.dump(peaks, f, indent=1)
    if code != 0:
        raise RuntimeError(f'lseg_latency_bench exit={code}')


def bench_clipseg(out, frames_dir, obj, threshold):
    target = out / 'clipseg'
    if (target / 'clipseg_latency_summary.json').exists():
        return
    cmd = ['/opt/clipseg_venv/bin/python',
           str(HERE / 'container' / 'clipseg_latency_bench.py'),
           '--frames-dir', str(frames_dir), '--object', obj,
           '--threshold', f'{threshold:.2f}', '--out-dir', str(target)]
    code, peaks = monitored(
        out / 'monitor_clipseg.csv',
        lambda: ros_container.run_in_container(
            'clipsegbench', 'bench', cmd, out / 'clipseg.log', 3600))
    with open(out / 'monitor_clipseg_peaks.json', 'w') as f:
        json.dump(peaks, f, indent=1)
    if code != 0:
        raise RuntimeError(f'clipseg_latency_bench exit={code}')


def done_builds(path):
    if not path.exists():
        return set()
    with open(path, encoding='utf-8', newline='') as f:
        return {(r['protocol'], r['rep']) for r in csv.DictReader(f)
                if r['exit'] == '0'}


def bench_build(out, scene, protocol, rep, warmup):
    src = (config.HOME / ('vlmaps_data_benchmark' if protocol == 'sparse24'
                          else 'vlmaps_data_benchmark_dense') / scene)
    if not (src / 'rgb').is_dir():
        raise RuntimeError(f'No existe el dataset {src}')
    work = BENCH_DATA / f'{protocol}_rep{rep}'
    copy = work / scene
    if work.exists():
        # only ever a leftover of this same bench (its own directory)
        shutil.rmtree(work)
    work.mkdir(parents=True)
    shutil.copytree(src, copy, ignore=shutil.ignore_patterns('vlmap_cam'))
    frames = len(list((copy / 'rgb').glob('*.png')))
    idle = resource_monitor.gpu_total_used()
    started = time.strftime('%Y-%m-%dT%H:%M:%S')
    mon_csv = out / f'monitor_build_{protocol}_rep{rep}.csv'
    t0 = time.monotonic()
    with open(out / f'build_{protocol}_rep{rep}.log', 'ab') as lg:
        code, peaks = monitored(mon_csv, lambda: subprocess.run(
            ['bash', str(HERE / 'vlmaps_build_dataset.sh'), str(copy)],
            stdout=lg, stderr=subprocess.STDOUT, cwd=str(config.VLMAPS_REPO),
            env=clean_host_env(), timeout=3 * 3600).returncode)
    wall = time.monotonic() - t0
    map_file = copy / 'vlmap_cam' / 'vlmaps_cam.h5df'
    size = map_file.stat().st_size if map_file.is_file() else ''
    shutil.rmtree(work)
    row = {'protocol': protocol, 'rep': rep, 'warmup': int(warmup),
           'started_at': started, 'wall_s': round(wall, 1),
           'map_size_bytes': size, 'frames': frames,
           'vlmaps_build_vram_peak_mib': peaks.get(
               'vlmaps_build_vram_peak_mib', ''),
           'vlmaps_build_rss_peak_mib': peaks.get(
               'vlmaps_build_rss_peak_mib', ''),
           'gpu_total_used_peak_mib': peaks.get('gpu_total_used_peak_mib',
                                                ''),
           'gpu_total_used_idle_mib': idle, 'monitor_csv': mon_csv.name,
           'exit': code}
    path = out / 'builds.csv'
    new = not path.exists()
    with open(path, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=BUILD_FIELDS)
        if new:
            writer.writeheader()
        writer.writerow(row)
    if code != 0 or not size:
        raise RuntimeError(f'build {protocol} rep {rep} exit={code}')
    return row


def summarize(out, scene, threshold):
    import statistics
    rows = [('metric', 'value', 'unit', 'n', 'notes')]
    for name in ('lseg', 'clipseg'):
        s = out / name / f'{name}_latency_summary.json'
        if not s.exists():
            continue
        d = json.load(open(s))
        peaks = json.load(open(out / f'monitor_{name}_peaks.json'))
        n = d['frames'] * d['reps']
        rows += [
            (f'{name}_latency_ms_mean', d['latency_ms_mean'], 'ms', n,
             f'{d["frames"]} frames x {d["reps"]} pasadas, '
             f'{d["warmup_frames"]} de calentamiento'),
            (f'{name}_latency_ms_median', d['latency_ms_median'], 'ms', n,
             ''),
            (f'{name}_latency_ms_p95', d['latency_ms_p95'], 'ms', n, ''),
            (f'{name}_torch_max_allocated_mib',
             d['torch_max_allocated_mib'], 'MiB', 1, 'torch'),
            (f'{name}_vram_peak_mib_nvidia_smi',
             peaks.get(f'{name}_bench_vram_peak_mib', ''), 'MiB', 1,
             'proceso, nvidia-smi 1 Hz (incluye contexto CUDA)')]
    path = out / 'builds.csv'
    if path.exists():
        builds = [r for r in csv.DictReader(open(path))
                  if r['exit'] == '0' and r['warmup'] == '0']
        for proto in ('sparse24', 'dense'):
            sel = [r for r in builds if r['protocol'] == proto]
            if not sel:
                continue
            walls = [float(r['wall_s']) for r in sel]
            vram = [float(r['vlmaps_build_vram_peak_mib']) for r in sel
                    if r['vlmaps_build_vram_peak_mib']]
            rows += [
                (f'build_{proto}_wall_s_mean', round(statistics.mean(walls),
                                                    1), 's', len(walls),
                 f'{sel[0]["frames"]} frames; mín {min(walls)} máx '
                 f'{max(walls)}'),
                (f'build_{proto}_wall_s_sd',
                 round(statistics.stdev(walls), 1) if len(walls) > 1 else '',
                 's', len(walls), ''),
                (f'build_{proto}_vram_peak_mib', max(vram) if vram else '',
                 'MiB', len(vram), 'create_map.py, nvidia-smi 1 Hz'),
                (f'build_{proto}_map_size_bytes', sel[0]['map_size_bytes'],
                 'B', 1, '')]
    driver = subprocess.run(['nvidia-smi', '--query-gpu=name,driver_version',
                             '--format=csv,noheader'], capture_output=True,
                            text=True).stdout.strip()
    rows.append(('context', f'escena {scene}; umbral CLIPSeg {threshold}; '
                 f'{driver}', '', '', time.strftime('%F %T')))
    with open(out / 'summary.csv', 'w', newline='', encoding='utf-8') as f:
        csv.writer(f).writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scene', default='boxes_I0')
    ap.add_argument('--reps', type=int, default=5)
    ap.add_argument('--clipseg-threshold', type=float, default=0.50)
    ap.add_argument('--out', default=str(config.AUTOMATION / 'final'
                                         / 'resources_bench'))
    ap.add_argument('--deadline', default=None)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    deadline = deadline_epoch(args.deadline)
    obj = args.scene.rsplit('_', 1)[0]
    frames_dir = config.HOME / 'vlmaps_data_benchmark' / args.scene / 'rgb'
    try:
        guard(out, deadline, 'lseg', ESTIMATE_S['lseg'])
        bench_lseg(out, frames_dir)
        guard(out, deadline, 'clipseg', ESTIMATE_S['clipseg'])
        bench_clipseg(out, frames_dir, obj, args.clipseg_threshold)
        done = done_builds(out / 'builds.csv')
        plan = [('sparse24', 0, True)] + \
            [('sparse24', k, False) for k in range(1, args.reps + 1)] + \
            [('dense', k, False) for k in range(1, args.reps + 1)]
        for proto, rep, warmup in plan:
            if (proto, str(rep)) in done:
                continue
            guard(out, deadline, f'build {proto} rep {rep}',
                  ESTIMATE_S[proto])
            row = bench_build(out, args.scene, proto, rep, warmup)
            log(out, f'build {proto} rep {rep}: {row["wall_s"]} s, '
                     f'VRAM pico {row["vlmaps_build_vram_peak_mib"]} MiB')
    except Stop as stop:
        log(out, f'CORTE: {stop}')
        summarize(out, args.scene, args.clipseg_threshold)
        return 3
    summarize(out, args.scene, args.clipseg_threshold)
    log(out, f'terminado; resumen en {out / "summary.csv"}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
