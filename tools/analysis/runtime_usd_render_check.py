#!/usr/bin/env python3
"""
Render check of the runtime USD copies of the definitive run (2026-12-09).
Read only; inputs are the start-frame renders (640 px JPG, P1-P4) of
tools/orchestrator/start_frame_visibility.py under
evaluation/automation/diagnostics/start_frame_visibility/:

  labels    run_final/<obj>/<obj>_I0_* (labelled runtime copy) against the
            original USD rendered in an earlier session (<obj>/). Reference
            for the session-to-session variation of an identical scene:
            depth_pass/ vs first pass (same original USD, two sessions).
            GT pixels: run_final CSV vs labelled/ CSV (labels in memory).
  lightfix  luminance (PIL 'L' mean) of run_lightfix/<obj>/<scene>_P*
            over <obj>_I0_P* of the same position; expected value: the
            same ratio in every other scene of that condition (I25 or I50).

    python3 tools/analysis/runtime_usd_render_check.py [--out FILE.md]
"""

import argparse
import csv
import statistics
from pathlib import Path

import numpy as np
from PIL import Image

SFV = (Path.home() / 'indoor' / 'evaluation' / 'automation' / 'diagnostics'
       / 'start_frame_visibility')
LABELLED = ['chair', 'computer', 'door', 'drinks_machine', 'medical_bag']
LIGHTFIX = {'electrical_panel_I25': 'I25', 'cargo_vehicle_I50': 'I50'}
OBJECTS = ['boxes', 'cargo_vehicle', 'chair', 'computer',
           'cylindrical_container', 'door', 'drinks_machine',
           'electrical_panel', 'extinguisher', 'medical_bag']
POS = ['P1', 'P2', 'P3', 'P4']


def img(path):
    return np.asarray(Image.open(path).convert('RGB'), dtype=np.float64)


def lum(path):
    return float(np.asarray(Image.open(path).convert('L'),
                            dtype=np.float64).mean())


def pair_stats(a, b):
    x, y = img(a), img(b)
    d = np.abs(x - y)
    return d.mean(), float((d.max(axis=2) > 10).mean() * 100), \
        lum(a), lum(b)


def gt_px(csv_path):
    if not csv_path.is_file():
        return {}
    with open(csv_path, newline='') as f:
        return {r['position_id']: int(r['px_any']) for r in
                csv.DictReader(f)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=None)
    args = ap.parse_args()
    L = ['# Verificación de las copias runtime (renders del primer frame)',
         '']

    # session-to-session reference: same original USD, two sessions
    ref = []
    for obj in OBJECTS:
        for cond in ('I25', 'I50', 'O20', 'O50', 'O80'):
            for p in POS:
                a = SFV / obj / f'{obj}_{cond}_{p}_rgb.jpg'
                b = SFV / 'depth_pass' / obj / f'{obj}_{cond}_{p}_rgb.jpg'
                if a.is_file() and b.is_file():
                    ref.append(pair_stats(a, b))
    L += ['## Etiquetas semánticas (copia `labels/` vs USD original)', '',
          'Referencia: el mismo USD original renderizado en dos sesiones '
          f'(n = {len(ref)} imágenes): diferencia media '
          f'{statistics.mean(r[0] for r in ref):.2f} (máx. por imagen '
          f'{max(r[0] for r in ref):.2f}) en 8 bits; píxeles con diferencia '
          f'> 10: {statistics.mean(r[1] for r in ref):.2f} % (máx. '
          f'{max(r[1] for r in ref):.2f} %); |Δ luminancia| máx. '
          f'{max(abs(r[2] - r[3]) for r in ref):.2f}.', '',
          '| Escena | Pos | dif. media | % px > 10 | lum. original | '
          'lum. copia | px GT copia | px GT etiquetas en memoria |',
          '|---|---|---|---|---|---|---|---|']
    for obj in LABELLED:
        new = gt_px(SFV / 'run_final' / obj / f'{obj}_I0_start_frames.csv')
        mem = gt_px(SFV / 'labelled' / obj / f'{obj}_I0_start_frames.csv')
        for p in POS:
            a = SFV / obj / f'{obj}_I0_{p}_rgb.jpg'
            b = SFV / 'run_final' / obj / f'{obj}_I0_{p}_rgb.jpg'
            if not (a.is_file() and b.is_file()):
                L.append(f'| {obj}_I0 | {p} | falta render | | | | | |')
                continue
            m, frac, la, lb = pair_stats(a, b)
            L.append(f'| {obj}_I0 | {p} | {m:.2f} | {frac:.2f} | {la:.2f} | '
                     f'{lb:.2f} | {new.get(p, "–")} | {mem.get(p, "–")} |')

    L += ['', '## Lightfix (luminancia respecto a I0, misma posición)', '',
          '| Escena | Pos | I0 | original | lightfix | original / I0 | '
          'lightfix / I0 |', '|---|---|---|---|---|---|---|']
    for scene, cond in LIGHTFIX.items():
        obj = scene.rsplit('_', 1)[0]
        for p in POS:
            i0 = SFV / obj / f'{obj}_I0_{p}_rgb.jpg'
            orig = SFV / obj / f'{scene}_{p}_rgb.jpg'
            fix = SFV / 'run_lightfix' / obj / f'{scene}_{p}_rgb.jpg'
            if not (i0.is_file() and orig.is_file() and fix.is_file()):
                L.append(f'| {scene} | {p} | falta render | | | | |')
                continue
            a, b, c = lum(i0), lum(orig), lum(fix)
            L.append(f'| {scene} | {p} | {a:.2f} | {b:.2f} | {c:.2f} | '
                     f'{b / a:.3f} | {c / a:.3f} |')
        others = []
        for o in OBJECTS:
            if f'{o}_{cond}' in LIGHTFIX:
                continue
            for p in POS:
                i0 = SFV / o / f'{o}_I0_{p}_rgb.jpg'
                x = SFV / o / f'{o}_{cond}_{p}_rgb.jpg'
                if i0.is_file() and x.is_file():
                    others.append(lum(x) / lum(i0))
        if others:
            L.append(f'| *resto de {cond}* | n = {len(others)} | | | | | '
                     f'mediana {statistics.median(others):.3f} '
                     f'[{min(others):.3f}, {max(others):.3f}] |')
    L += ['', 'Referencia de las capturas S24 (24 frames, '
              '`luminance_table.md`): I25/I0 ≈ 0.87, I50/I0 ≈ 0.71.', '']
    text = '\n'.join(L)
    print(text)
    if args.out:
        Path(args.out).write_text(text, encoding='utf-8')


if __name__ == '__main__':
    main()
