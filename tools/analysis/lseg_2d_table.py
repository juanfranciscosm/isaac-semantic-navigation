#!/usr/bin/env python3
"""
Fairness review point 3 (2026-12-02): per-object table of the 2D test.

Reads lseg_2d.csv (lseg_2d_probe.py lseg) and clipseg_2d.csv
(container/clipseg_2d_probe.py) of --out-dir, computed on the exact-GT
renders of dense mapping views (dense_pose_render.py). Recall = % of the
GT pixels of the object (all its instances) labelled as the object.
Per object: the 3 per-frame recalls and the pixel-weighted recall
(sum of hits / sum of GT pixels). Writes LSEG_2D.md in --out-dir.

    python3 tools/analysis/lseg_2d_table.py \
        --out-dir evaluation/automation/diagnostics/lseg_2d_exact
"""

import argparse
import csv
from collections import defaultdict
from pathlib import Path

COLS = [('lseg_A', 'LSeg A [consulta, other]'),
        ('lseg_B', 'LSeg B [nombre corto, other]'),
        ('lseg_vocab', 'LSeg mp3dcat + nombres'),
        ('clipseg', 'CLIPSeg (prompt y umbral)')]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', required=True)
    out = Path(ap.parse_args().out_dir)
    lseg = list(csv.DictReader(open(out / 'lseg_2d.csv')))
    clip = {(r['scene'], r['frame']): r
            for r in csv.DictReader(open(out / 'clipseg_2d.csv'))}
    per = defaultdict(list)
    for r in lseg:
        c = clip[(r['scene'], r['frame'])]
        rec = {'lseg_A': float(r['lseg_A_recall_pct']),
               'lseg_B': float(r['lseg_B_recall_pct']),
               'lseg_vocab': float(r['lseg_vocab_recall_pct']),
               'clipseg': float(c['clipseg_recall_pct'])}
        per[r['object']].append((r, c, rec))
    md = ['# Test 2D: LSeg frente a CLIPSeg con GT exacto', '',
          'Para cada objeto se toman 3 vistas del mapeo dense de la escena '
          'I0, re-renderizadas en Isaac con la misma pose. Son las vistas '
          'con al menos 2000 px de GT y menor profundidad mediana del '
          'objeto. El GT sale de `/instance_segmentation`, con las '
          'instancias del objeto etiquetadas en memoria cuando el USD no '
          'trae etiqueta.', '',
          'Celdas: % de los píxeles GT del objeto etiquetados como el '
          'objeto, en las 3 vistas, separados por " / ". Entre corchetes, '
          'el recall ponderado por píxeles.', '',
          '| objeto | ' + ' | '.join(t for _, t in COLS) + ' |',
          '|---|' + '---|' * len(COLS)]
    for obj in sorted(per):
        cells = []
        for k, _ in COLS:
            v = [rec[k] for _, _, rec in per[obj]]
            gt = [int(r['gt_px']) for r, _, _ in per[obj]]
            w = sum(a * g for a, g in zip(v, gt)) / sum(gt)
            cells.append(' / '.join(f'{a:.0f}' for a in v) + f' [{w:.0f}]')
        md.append(f'| {obj} | ' + ' | '.join(cells) + ' |')
    md += ['', '## Detalle por vista', '',
           '| objeto | frame | px GT | prof. mediana (m) | consulta A | '
           'consulta B | LSeg vocab: clases en el GT | CLIPSeg prompt '
           '(umbral) | p mediana CLIPSeg en GT |',
           '|---|---|---|---|---|---|---|---|---|']
    for obj in sorted(per):
        for r, c, _ in per[obj]:
            md.append(f'| {obj} | {r["frame"]} | {r["gt_px"]} | '
                      f'{r["gt_median_depth_m"]} | {r["query_A"]} | '
                      f'{r["query_B"]} | {r["lseg_vocab_top_in_gt"]} | '
                      f'{c["prompt"]} ({c["threshold"]}) | '
                      f'{c["clipseg_prob_median_in_gt"]} |')
    (out / 'LSEG_2D.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    print('\n'.join(md[:20]))


if __name__ == '__main__':
    main()
