#!/usr/bin/env python3
"""
Episode-by-episode comparison of two runs of the benchmark runner (for
example the CLIPSeg pilot of the definitive run against the earlier
rerun). Read only. Per scene the newest runner CSV of each glob is used;
episodes are paired by episode_id.

    python3 tools/analysis/compare_clipseg_runs.py \
        --a rerun 'evaluation/clipseg_rerun_results/*/I0/csv/*_clipseg_rerun_2*.csv' \
        --b final 'evaluation/clipseg_final_results/*/I0/csv/*_clipseg_final_2*.csv' \
        [--out comparison.md]

Outcome fields (detection_success, target_correct, goal_region_reached,
navigation_status, failure_reason) must match for an episode to count as
"igual"; continuous fields are shown with their difference.
"""

import argparse
import csv
import glob
import re
from pathlib import Path

OUTCOME = ['detection_success', 'target_correct', 'navigation_status',
           'goal_region_reached', 'failure_reason']
CONTINUOUS = ['localization_error_3d_center_m',
              'localization_error_3d_bbox_m', 'mask_iou',
              'final_goal_error_m', 'navigation_time_sim_s']
RUNNER_CSV = re.compile(r'.*_\d{8}_\d{6}\.csv$')


def load(pattern):
    newest = {}
    for path in sorted(glob.glob(pattern)):
        if not RUNNER_CSV.match(path):
            continue
        with open(path, encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        if not rows:
            continue
        scene = f'{rows[0]["object"]}_{rows[0]["condition"]}'
        if scene not in newest or Path(path).stat().st_mtime > \
                Path(newest[scene][0]).stat().st_mtime:
            newest[scene] = (path, rows)
    episodes = {}
    for path, rows in newest.values():
        for row in rows:
            episodes[row['episode_id']] = dict(row, _csv=path)
    return episodes


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--a', nargs=2, metavar=('LABEL', 'GLOB'), required=True)
    ap.add_argument('--b', nargs=2, metavar=('LABEL', 'GLOB'), required=True)
    ap.add_argument('--out', default=None)
    args = ap.parse_args()
    (la, ga), (lb, gb) = args.a, args.b
    a, b = load(ga), load(gb)
    common = sorted(set(a) & set(b))

    lines = [f'# {la} vs {lb}', '',
             f'Episodios pareados: {len(common)} (solo en {la}: '
             f'{len(set(a) - set(b))}, solo en {lb}: '
             f'{len(set(b) - set(a))})', '',
             '| Episodio | det | correcto | nav | meta | fallo | igual | '
             'err. centro 3D | err. bbox 3D | IoU | err. final meta | '
             't. nav (sim) |',
             '|---|---|---|---|---|---|---|---|---|---|---|---|']
    same = 0
    for eid in common:
        ra, rb = a[eid], b[eid]
        equal = all(ra[k] == rb[k] for k in OUTCOME)
        same += equal

        def pair(k):
            return ra[k] if ra[k] == rb[k] else f'{ra[k] or "–"} → ' \
                                                f'{rb[k] or "–"}'

        def cont(k):
            x, y = num(ra[k]), num(rb[k])
            if x is None and y is None:
                return '–'
            if x is None or y is None:
                return f'{ra[k] or "–"} → {rb[k] or "–"}'
            return f'{x:.3f} → {y:.3f} (Δ {y - x:+.3f})'
        lines.append('| ' + ' | '.join(
            [eid] + [pair(k) for k in OUTCOME]
            + ['sí' if equal else '**no**']
            + [cont(k) for k in CONTINUOUS]) + ' |')
    lines += ['', f'Resultado idéntico (detección, objetivo correcto, estado '
                  f'de navegación, región de meta, motivo de fallo): '
                  f'{same}/{len(common)}', '',
              'CSV usados:']
    for label, eps in ((la, a), (lb, b)):
        for path in sorted({eps[e]['_csv'] for e in common}):
            lines.append(f'- {label}: `{path}`')
    text = '\n'.join(lines) + '\n'
    print(text)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding='utf-8')


if __name__ == '__main__':
    main()
