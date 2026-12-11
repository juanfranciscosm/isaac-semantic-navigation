#!/usr/bin/env python3
"""
Fairness review point 4a (2026-12-02): is the target visible in the first
camera frame of each episode (the instant at which CLIPSeg starts
perceiving; the robot does not move before a goal arrives)?

Source: the start-frame CSVs of tools/orchestrator/start_frame_visibility.py
(/instance_segmentation of the first frame after the 3 s settle, runner's
entity matching). chair, computer, door, drinks_machine and medical_bag have
no semantic label in their USD; their counts come from the pass with the GT
prims labelled in memory (labelled/). Visible = > 0 GT pixels; the table
also gives the stricter >= 500 px (about 0.05 % of the 1280x720 image).

Writes evaluation/paper_tables_common_rule/start_frame_visibility.{md,csv}
and, next to it, the per-episode join with the CLIPSeg (rerun) and VLMaps
outcomes.

    python3 tools/analysis/start_frame_visibility_table.py
"""

import csv
from collections import defaultdict
from pathlib import Path

EV = Path(__file__).resolve().parents[2] / 'evaluation'
SFV = EV / 'automation' / 'diagnostics' / 'start_frame_visibility'
OUT = EV / 'paper_tables_common_rule'
UNLABELLED = {'chair', 'computer', 'door', 'drinks_machine', 'medical_bag'}
CONDS = ['I0', 'I25', 'I50', 'O20', 'O50', 'O80']
MIN_PX = 500


def load():
    rows = []
    for p in sorted(SFV.glob('*/*_start_frames.csv')):
        obj = p.parent.name
        if obj in ('labelled', 'logs', 'runtime') or obj in UNLABELLED:
            continue
        rows += list(csv.DictReader(open(p)))
    for p in sorted((SFV / 'labelled').glob('*/*_start_frames.csv')):
        rows += list(csv.DictReader(open(p)))
    return rows


def main():
    rows = load()
    OUT.mkdir(parents=True, exist_ok=True)
    agg = defaultdict(lambda: [0, 0, 0, 0])   # n, exp>0, any>0, exp>=MIN
    for r in rows:
        e, a = int(r['px_expected']), int(r['px_any'])
        for key in ((r['object'], r['condition']), (r['object'], 'all'),
                    ('all', r['condition']), ('all', 'all')):
            v = agg[key]
            v[0] += 1
            v[1] += e > 0
            v[2] += a > 0
            v[3] += e >= MIN_PX
    objs = sorted({r['object'] for r in rows})
    lines = ['# Objeto visible en el primer frame del episodio', '',
             f'Fuente: /instance_segmentation del primer frame tras el '
             f'settle (n = {len(rows)} episodios). Celdas: instancia '
             f'esperada visible (> 0 px) / episodios. Entre paréntesis: '
             f'cualquier instancia GT visible.', '',
             '| objeto | ' + ' | '.join(CONDS) + ' | total | ≥ 500 px |',
             '|---|' + '---|' * (len(CONDS) + 2)]
    for o in objs + ['all']:
        cells = []
        for c in CONDS + ['all']:
            n, e, a, s = agg.get((o, c), [0, 0, 0, 0])
            cells.append(f'{e}/{n} ({a})' if n else '-')
        n, e, a, s = agg[(o, 'all')]
        cells.append(f'{s}/{n}')
        name = '**total**' if o == 'all' else o
        lines.append(f'| {name} | ' + ' | '.join(cells) + ' |')
    (OUT / 'start_frame_visibility.md').write_text('\n'.join(lines) + '\n',
                                                   encoding='utf-8')
    with open(OUT / 'start_frame_visibility.csv', 'w', newline='') as f:
        keys = ['object', 'condition', 'position_id', 'expected_instance',
                'px_expected', 'px_any']
        w = csv.DictWriter(f, fieldnames=keys, extrasaction='ignore')
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r['object'], r['condition'],
                                                r['position_id'])))
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
