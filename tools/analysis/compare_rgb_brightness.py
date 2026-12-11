#!/usr/bin/env python3
"""
Headless vs GUI render check: compares the RGB frames of two captures of the
same scene taken at the same 24 mapping poses.

    python3 tools/analysis/compare_rgb_brightness.py \
        ~/vlmaps_data_benchmark/boxes_I0 ~/vlmaps_data_diagnostics/gui/boxes_I0

Per frame: mean luminance (Rec. 601) of each capture, difference, mean
absolute pixel difference, and the correlation of the 64-bin luminance
histograms. Also image sizes.
"""

import argparse
from pathlib import Path

import cv2
import numpy as np


def luminance(img_bgr):
    b, g, r = [img_bgr[..., i].astype(np.float64) for i in range(3)]
    return 0.299 * r + 0.587 * g + 0.114 * b


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('headless')
    parser.add_argument('gui')
    args = parser.parse_args()

    a_dir = Path(args.headless).expanduser() / 'rgb'
    b_dir = Path(args.gui).expanduser() / 'rgb'
    names = sorted(p.name for p in a_dir.iterdir())

    rows = []
    for name in names:
        a = cv2.imread(str(a_dir / name))
        b = cv2.imread(str(b_dir / name))
        if a is None or b is None:
            print(f'{name}: falta en una de las capturas')
            continue
        if a.shape != b.shape:
            print(f'{name}: tamaños distintos {a.shape} vs {b.shape}')
            continue
        la, lb = luminance(a), luminance(b)
        ha = np.histogram(la, bins=64, range=(0, 256))[0].astype(float)
        hb = np.histogram(lb, bins=64, range=(0, 256))[0].astype(float)
        corr = float(np.corrcoef(ha, hb)[0, 1])
        mad = float(np.mean(np.abs(a.astype(float) - b.astype(float))))
        rows.append((name, la.mean(), lb.mean(), lb.mean() - la.mean(),
                     mad, corr, a.shape))

    print('| frame | lum headless | lum GUI | Δ | MAD px | corr hist |')
    print('|---|---|---|---|---|---|')
    for name, ma, mb, d, mad, corr, _ in rows:
        print(f'| {name} | {ma:.2f} | {mb:.2f} | {d:+.2f} | {mad:.2f} '
              f'| {corr:.4f} |')
    if rows:
        d = np.array([r[3] for r in rows])
        mad = np.array([r[4] for r in rows])
        corr = np.array([r[5] for r in rows])
        print()
        print(f'frames={len(rows)} tamaño={rows[0][6]}')
        print(f'Δ luminancia media={d.mean():+.3f} (min {d.min():+.3f}, '
              f'max {d.max():+.3f}) sobre 255')
        print(f'MAD px media={mad.mean():.3f} (max {mad.max():.3f})')
        print(f'corr histograma min={corr.min():.4f} media={corr.mean():.4f}')


if __name__ == '__main__':
    main()
