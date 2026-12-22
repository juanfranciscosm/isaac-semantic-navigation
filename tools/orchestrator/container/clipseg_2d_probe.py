#!/usr/bin/env python3
"""
CLIPSeg side of the 2D segmentation test (2026-12-02); companion of
tools/analysis/lseg_2d_probe.py. Runs in the ROS container with the CLIPSeg
venv (/opt/clipseg_venv/bin/python). Same inference as
clipseg_ros/clipseg_node.py: CIDAS/clipseg-rd64-refined, processor with
padding="max_length", fp16 autocast on CUDA (use_amp default True),
bilinear upsampling of the logits to the image size, sigmoid, and the
per-object prompt and threshold of evaluation/config/benchmark_prompts.yaml.
Reads frames.json of --out-dir; writes clipseg_<scene>_<frame>.png and
clipseg_2d.csv there.

    /opt/clipseg_venv/bin/python clipseg_2d_probe.py --out-dir D
"""

import argparse
import csv
import json
from contextlib import nullcontext
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn.functional as F
import yaml
from PIL import Image
from transformers import CLIPSegForImageSegmentation, CLIPSegProcessor

CONFIG = Path.home() / 'indoor' / 'evaluation' / 'config'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', required=True)
    args = ap.parse_args()
    out = Path(args.out_dir)
    frames = json.load(open(out / 'frames.json'))
    with open(CONFIG / 'benchmark_prompts.yaml') as f:
        prompts = yaml.safe_load(f)['objects']
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model_id = 'CIDAS/clipseg-rd64-refined'
    processor = CLIPSegProcessor.from_pretrained(model_id)
    model = CLIPSegForImageSegmentation.from_pretrained(model_id)
    model.to(device).eval()
    rows = []
    for fr in frames:
        p = prompts[fr['object']]
        bgr = cv2.imread(fr['rgb'])
        h, w = bgr.shape[:2]
        pil = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
        inputs = processor(text=[p['prompt']], images=[pil],
                           padding='max_length', return_tensors='pt')
        inputs = {k: v.to(device) for k, v in inputs.items()}
        amp = (torch.autocast(device_type='cuda', dtype=torch.float16)
               if device.type == 'cuda' else nullcontext())
        with torch.inference_mode(), amp:
            logits = model(**inputs).logits
            if logits.ndim == 2:
                logits = logits.unsqueeze(0)
            logits = F.interpolate(logits.unsqueeze(1), size=(h, w),
                                   mode='bilinear',
                                   align_corners=False).squeeze(1)
            prob = torch.sigmoid(logits[0]).float().cpu().numpy()
        pos = prob >= float(p['threshold'])
        gt = cv2.imread(fr['gt_png'], cv2.IMREAD_GRAYSCALE) > 0
        tag = f'{fr["scene"]}_{fr["frame"]:06d}'
        cv2.imwrite(str(out / f'clipseg_{tag}.png'),
                    pos.astype(np.uint8) * 255)
        row = {'scene': fr['scene'], 'frame': fr['frame'],
               'prompt': p['prompt'], 'threshold': p['threshold'],
               'clipseg_recall_pct': round(100 * (pos & gt).sum() / gt.sum(),
                                           1),
               'clipseg_image_pct': round(100 * pos.mean(), 1),
               'clipseg_precision_pct': (round(100 * (pos & gt).sum()
                                               / pos.sum(), 1)
                                         if pos.any() else ''),
               'clipseg_prob_median_in_gt': round(float(np.median(prob[gt])),
                                                  3),
               'device': device.type}
        rows.append(row)
        print(row, flush=True)
    with open(out / 'clipseg_2d.csv', 'w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)


if __name__ == '__main__':
    main()
