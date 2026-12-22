"""
1 Hz resource sampling on the host (processes inside the ROS container are
visible from the host with their host PIDs, so nvidia-smi and psutil see
them directly).

Process groups are identified by command-line patterns:

    isaac            Isaac Sim 5.1 Kit process
    clipseg_node     CLIPSeg ROS node
    semantic_localizer
    vlmaps_provider  vlmaps_goal_provider
    vlmaps_recorder  vlmaps_dataset_recorder (capture)
    mapping_pose_runner  teleport/trigger client (capture)
    vlmaps_build     application/create_map.py (LSeg + map construction)
    vlmaps_query     tools/localize_vlmaps_target.py (CLIP + index_map)

For every group and sample: summed RSS (children included) and summed GPU
memory reported by `nvidia-smi --query-compute-apps`. Also the total GPU
memory used. Samples go to
evaluation/automation/resources/<scene>_<step>.csv and the per-group peaks
are returned as metrics.
"""

import csv
import subprocess
import threading
import time
from contextlib import contextmanager

import psutil

import config

GROUPS = {
    'isaac': ['isaacsim_5.1/kit/kit'],
    'clipseg_node': ['clipseg_ros/clipseg_node', 'lib/clipseg_ros/clipseg_node'],
    'semantic_localizer': ['semantic_localizer_node'],
    'vlmaps_provider': ['vlmaps_goal_provider/vlmaps_goal_provider'],
    'vlmaps_recorder': ['vlmaps_dataset_recorder/vlmaps_dataset_recorder'],
    'mapping_pose_runner': ['vlmaps_dataset_recorder/mapping_pose_runner'],
    'vlmaps_build': ['application/create_map.py'],
    'vlmaps_query': ['tools/localize_vlmaps_target.py',
                     'orchestrator/vlmaps_localize.py',
                     'vlmaps_query_timing.py'],
}


def classify(cmdline):
    for group, patterns in GROUPS.items():
        if any(p in cmdline for p in patterns):
            return group
    return None


def gpu_process_memory():
    """{pid: MiB} from nvidia-smi compute apps."""
    try:
        out = subprocess.run(
            ['nvidia-smi', '--query-compute-apps=pid,used_memory',
             '--format=csv,noheader,nounits'],
            capture_output=True, text=True, timeout=5).stdout
    except Exception:
        return {}
    result = {}
    for line in out.strip().splitlines():
        parts = [p.strip() for p in line.split(',')]
        if len(parts) == 2 and parts[0].isdigit():
            try:
                result[int(parts[0])] = float(parts[1])
            except ValueError:
                pass
    return result


def gpu_total_used():
    try:
        out = subprocess.run(
            ['nvidia-smi', '--query-gpu=memory.used',
             '--format=csv,noheader,nounits'],
            capture_output=True, text=True, timeout=5).stdout
        return float(out.strip().splitlines()[0])
    except Exception:
        return float('nan')


class ResourceMonitor:

    def __init__(self, csv_path, period_s=1.0):
        self.csv_path = csv_path
        self.period_s = period_s
        self.stop_event = threading.Event()
        self.thread = None
        self.peaks = {}
        self.samples = 0

    def sample(self):
        gpu = gpu_process_memory()
        rss = {g: 0.0 for g in GROUPS}
        vram = {g: 0.0 for g in GROUPS}
        for proc in psutil.process_iter(['pid', 'cmdline', 'memory_info']):
            try:
                cmd = ' '.join(proc.info['cmdline'] or [])
                group = classify(cmd)
                if group is None:
                    continue
                rss[group] += proc.info['memory_info'].rss / 2**20
                vram[group] += gpu.get(proc.info['pid'], 0.0)
            except (psutil.NoSuchProcess, psutil.AccessDenied, TypeError):
                continue
        return rss, vram, gpu_total_used()

    def run(self):
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            header = ['t_wall', 'gpu_total_used_mib']
            for g in GROUPS:
                header += [f'{g}_rss_mib', f'{g}_vram_mib']
            writer.writerow(header)
            t0 = time.time()
            while not self.stop_event.is_set():
                rss, vram, total = self.sample()
                row = [round(time.time() - t0, 2), total]
                for g in GROUPS:
                    row += [round(rss[g], 1), round(vram[g], 1)]
                    for key, value in ((f'{g}_rss_peak_mib', rss[g]),
                                       (f'{g}_vram_peak_mib', vram[g])):
                        self.peaks[key] = max(self.peaks.get(key, 0.0), value)
                self.peaks['gpu_total_used_peak_mib'] = max(
                    self.peaks.get('gpu_total_used_peak_mib', 0.0), total)
                writer.writerow(row)
                f.flush()
                self.samples += 1
                self.stop_event.wait(self.period_s)

    def start(self):
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=10)
        return {k: round(v, 1) for k, v in self.peaks.items() if v > 0}


@contextmanager
def monitored(ctx, scene, step):
    path = config.RESOURCES_DIR / f'{scene.name}_{step}.csv'
    monitor = ResourceMonitor(path)
    monitor.start()
    try:
        yield monitor
    finally:
        peaks = monitor.stop()
        for key, value in peaks.items():
            ctx.metrics(scene, step, key, value)
