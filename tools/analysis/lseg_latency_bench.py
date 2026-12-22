#!/usr/bin/env python3
"""
Per-frame latency and peak GPU memory of LSeg (definitive run, resource
measurement (c), 2026-12-09). Same model, checkpoint and feature call as
the map builder: VLMapBuilderCam._init_lseg + vlmaps.utils.lseg_utils
.get_lseg_feat (what create_map.py runs once per frame). Run in the
`vlmaps` conda env with cwd = the fork repo:

    (cd ~/vlmaps_ws/vlmaps && conda activate vlmaps && \
     python ~/indoor/tools/analysis/lseg_latency_bench.py \
        --frames-dir ~/vlmaps_data_benchmark/boxes_I0/rgb --out-dir D)

Warm-up: --warmup frames (not recorded). Then --reps passes over every
frame of --frames-dir; each frame is timed with torch.cuda.synchronize()
before and after. Writes lseg_latency_frames.csv and
lseg_latency_summary.json in --out-dir (refuses to overwrite).
"""

import argparse
import csv
import json
import statistics
import sys
import time
from pathlib import Path

import cv2

sys.path.insert(0, str(Path.cwd()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frames-dir', required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--warmup', type=int, default=5)
    ap.add_argument('--reps', type=int, default=5)
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    frames_csv = out / 'lseg_latency_frames.csv'
    summary_json = out / 'lseg_latency_summary.json'
    if frames_csv.exists() or summary_json.exists():
        raise SystemExit(f'{out} ya tiene resultados: no se sobrescriben')

    import torch
    from vlmaps.map.vlmap_builder_cam import VLMapBuilderCam
    from vlmaps.utils.lseg_utils import get_lseg_feat

    builder = VLMapBuilderCam.__new__(VLMapBuilderCam)
    model, transform, crop, base, mean, std = builder._init_lseg()
    device = builder.device
    if str(device) == 'cpu':
        raise SystemExit('LSeg en CPU: la medición no es comparable')
    frames = sorted(Path(args.frames_dir).glob('*.png'))
    images = [cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB)
              for p in frames]

    def run(img):
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        get_lseg_feat(model, img, ['example'], transform, device, crop,
                      base, mean, std)
        torch.cuda.synchronize()
        return time.perf_counter() - t0

    for i in range(args.warmup):
        run(images[i % len(images)])
    torch.cuda.reset_peak_memory_stats()
    rows = []
    for rep in range(1, args.reps + 1):
        for path, img in zip(frames, images):
            rows.append({'rep': rep, 'frame': path.name,
                         'latency_ms': round(1000 * run(img), 2)})
    with open(frames_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['rep', 'frame', 'latency_ms'])
        writer.writeheader()
        writer.writerows(rows)
    lat = [r['latency_ms'] for r in rows]
    per_rep = [statistics.mean(r['latency_ms'] for r in rows
                               if r['rep'] == k)
               for k in range(1, args.reps + 1)]
    summary = {
        'model': 'LSeg (vlmaps fork, demo_e200.ckpt), get_lseg_feat',
        'frames': len(frames), 'frames_dir': str(args.frames_dir),
        'image_size': list(images[0].shape[:2]),
        'warmup_frames': args.warmup, 'reps': args.reps,
        'latency_ms_mean': round(statistics.mean(lat), 2),
        'latency_ms_median': round(statistics.median(lat), 2),
        'latency_ms_p95': round(sorted(lat)[int(0.95 * (len(lat) - 1))], 2),
        'latency_ms_mean_per_rep': [round(x, 2) for x in per_rep],
        'torch_max_allocated_mib': round(
            torch.cuda.max_memory_allocated() / 2**20, 1),
        'torch_max_reserved_mib': round(
            torch.cuda.max_memory_reserved() / 2**20, 1),
        'torch': torch.__version__, 'gpu': torch.cuda.get_device_name(0),
    }
    with open(summary_json, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
