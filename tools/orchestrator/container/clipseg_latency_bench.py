#!/usr/bin/env python3
"""
Per-frame latency and peak GPU memory of CLIPSeg (definitive run, resource
measurement (c), 2026-12-09); companion of tools/analysis/
lseg_latency_bench.py, same frames and format. Same inference as
clipseg_ros/clipseg_node.py: CIDAS/clipseg-rd64-refined, processor with
padding="max_length", fp16 autocast on CUDA, bilinear upsampling of the
logits to the image size, sigmoid and threshold. Timed per frame from the
RGB array to the binary mask on the CPU (what the node publishes), with
torch.cuda.synchronize(). Runs in the ROS container:

    docker/ros_jazzy/run.sh /opt/clipseg_venv/bin/python \
        tools/orchestrator/container/clipseg_latency_bench.py \
        --frames-dir ~/vlmaps_data_benchmark/boxes_I0/rgb --object boxes \
        --threshold 0.50 --out-dir D
"""

import argparse
import csv
import json
import statistics
import time
from pathlib import Path

import cv2
import torch
import torch.nn.functional as F
import yaml
from PIL import Image
from transformers import CLIPSegForImageSegmentation, CLIPSegProcessor

CONFIG = Path.home() / 'indoor' / 'evaluation' / 'config'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frames-dir', required=True)
    ap.add_argument('--object', required=True)
    ap.add_argument('--threshold', type=float, required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--warmup', type=int, default=5)
    ap.add_argument('--reps', type=int, default=5)
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    frames_csv = out / 'clipseg_latency_frames.csv'
    summary_json = out / 'clipseg_latency_summary.json'
    if frames_csv.exists() or summary_json.exists():
        raise SystemExit(f'{out} ya tiene resultados: no se sobrescriben')
    if not torch.cuda.is_available():
        raise SystemExit('CLIPSeg sin CUDA: la medición no es comparable')
    with open(CONFIG / 'benchmark_prompts.yaml') as f:
        prompt = yaml.safe_load(f)['objects'][args.object]['prompt']

    device = torch.device('cuda')
    model_id = 'CIDAS/clipseg-rd64-refined'
    processor = CLIPSegProcessor.from_pretrained(model_id)
    model = CLIPSegForImageSegmentation.from_pretrained(model_id)
    model.to(device).eval()
    frames = sorted(Path(args.frames_dir).glob('*.png'))
    images = [Image.fromarray(cv2.cvtColor(cv2.imread(str(p)),
                                           cv2.COLOR_BGR2RGB))
              for p in frames]

    def run(pil):
        w, h = pil.size
        torch.cuda.synchronize()
        t0 = time.perf_counter()
        inputs = processor(text=[prompt], images=[pil],
                           padding='max_length', return_tensors='pt')
        inputs = {k: v.to(device) for k, v in inputs.items()}
        with torch.inference_mode(), torch.autocast(
                device_type='cuda', dtype=torch.float16):
            logits = model(**inputs).logits
            if logits.ndim == 2:
                logits = logits.unsqueeze(0)
            logits = F.interpolate(logits.unsqueeze(1), size=(h, w),
                                   mode='bilinear',
                                   align_corners=False).squeeze(1)
            prob = torch.sigmoid(logits[0]).float()
        mask = (prob >= args.threshold).cpu().numpy()
        torch.cuda.synchronize()
        del mask
        return time.perf_counter() - t0

    for i in range(args.warmup):
        run(images[i % len(images)])
    torch.cuda.reset_peak_memory_stats()
    rows = []
    for rep in range(1, args.reps + 1):
        for path, pil in zip(frames, images):
            rows.append({'rep': rep, 'frame': path.name,
                         'latency_ms': round(1000 * run(pil), 2)})
    with open(frames_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['rep', 'frame', 'latency_ms'])
        writer.writeheader()
        writer.writerows(rows)
    lat = [r['latency_ms'] for r in rows]
    per_rep = [statistics.mean(r['latency_ms'] for r in rows
                               if r['rep'] == k)
               for k in range(1, args.reps + 1)]
    summary = {
        'model': f'{model_id}, fp16 autocast', 'prompt': prompt,
        'threshold': args.threshold,
        'frames': len(frames), 'frames_dir': str(args.frames_dir),
        'image_size': [images[0].size[1], images[0].size[0]],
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
