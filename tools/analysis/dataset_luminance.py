#!/usr/bin/env python3
"""
Mean luminance of the RGB frames of the VLMaps capture datasets
(~/vlmaps_data_benchmark/<object>_<cond>/rgb/*.png), read only.

Luminance = mean of the 8-bit grayscale image (PIL 'L', ITU-R 601:
0.299 R + 0.587 G + 0.114 B), first per frame, then over the frames of the
scene. Per object, the ratio of each illumination condition to I0, also
per frame (same mapping pose Mxxx, so the viewpoint is the same).

    python3 tools/analysis/dataset_luminance.py \
        [--conditions I0 I25 I50] [--out-dir evaluation/automation/diagnostics/luminance]
"""

import argparse
import csv
import statistics
from pathlib import Path

import numpy as np
from PIL import Image

DATA = Path.home() / 'vlmaps_data_benchmark'
INDOOR = Path.home() / 'indoor'
OBJECTS = ['boxes', 'cargo_vehicle', 'chair', 'computer',
           'cylindrical_container', 'door', 'drinks_machine',
           'electrical_panel', 'extinguisher', 'medical_bag']


def frame_luminance(scene_dir):
    out = {}
    for png in sorted((scene_dir / 'rgb').glob('*.png')):
        img = Image.open(png).convert('RGB').convert('L')
        out[png.stem] = float(np.asarray(img, dtype=np.float64).mean())
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--conditions', nargs='+',
                        default=['I0', 'I25', 'I50'])
    parser.add_argument('--out-dir', default=str(
        INDOOR / 'evaluation' / 'automation' / 'diagnostics' / 'luminance'))
    args = parser.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    per_frame_rows, scene_rows = [], []
    md = ['| Objeto | ' + ' | '.join(
        f'{c} (n)' for c in args.conditions) + ' | ' + ' | '.join(
        f'{c}/I0' for c in args.conditions if c != 'I0')
        + ' | ' + ' | '.join(f'{c}/I0 por frame (mediana [mín, máx])'
                             for c in args.conditions if c != 'I0') + ' |']
    md.append('|---' * (1 + 3 * len(args.conditions) - 2) + '|')
    for obj in OBJECTS:
        lum = {}
        for cond in args.conditions:
            d = DATA / f'{obj}_{cond}'
            if (d / 'rgb').is_dir():
                lum[cond] = frame_luminance(d)
        if not lum:
            continue
        means = {c: statistics.mean(v.values()) for c, v in lum.items() if v}
        for c, v in lum.items():
            scene_rows.append([obj, c, len(v), round(means[c], 3),
                               round(means[c] / means['I0'], 4)
                               if 'I0' in means else ''])
            for frame, value in v.items():
                ratio = (value / lum['I0'][frame]
                         if 'I0' in lum and frame in lum['I0']
                         and lum['I0'][frame] > 0 else None)
                per_frame_rows.append([obj, c, frame, round(value, 3),
                                       '' if ratio is None
                                       else round(ratio, 4)])
        cells = [f'{means[c]:.1f} ({len(lum[c])})' if c in means else '–'
                 for c in args.conditions]
        ratios, frame_ratios = [], []
        for c in args.conditions:
            if c == 'I0':
                continue
            if c in means and 'I0' in means:
                ratios.append(f'{means[c] / means["I0"]:.3f}')
                fr = [lum[c][k] / lum['I0'][k] for k in lum[c]
                      if k in lum['I0'] and lum['I0'][k] > 0]
                frame_ratios.append(
                    f'{statistics.median(fr):.3f} [{min(fr):.3f}, '
                    f'{max(fr):.3f}]')
            else:
                ratios.append('–')
                frame_ratios.append('–')
        md.append(f'| {obj} | ' + ' | '.join(cells + ratios + frame_ratios)
                  + ' |')

    with open(out_dir / 'luminance_scenes.csv', 'w', newline='',
              encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['object', 'condition', 'frames', 'mean_luminance',
                    'ratio_to_I0'])
        w.writerows(scene_rows)
    with open(out_dir / 'luminance_frames.csv', 'w', newline='',
              encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['object', 'condition', 'frame', 'luminance',
                    'ratio_to_I0_same_frame'])
        w.writerows(per_frame_rows)
    print('\n'.join(md))
    (out_dir / 'luminance_table.md').write_text('\n'.join(md) + '\n',
                                                encoding='utf-8')


if __name__ == '__main__':
    main()
