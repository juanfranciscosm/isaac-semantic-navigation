#!/usr/bin/env python3
"""
Per-scene compute cost table from evaluation/automation/metrics.csv
(1 Hz host sampler, same method for every step and method).

    python3 tools/analysis/compute_metrics.py \
        [--out evaluation/vlmaps_results/compute_metrics.csv]

One row per scene; one column per <step>.<metric>, using the most recent
value of each (scene, step, metric). Diagnostic steps (diag_*) and steps not
'done' in state.csv (failed attempts) are left out. A second table with mean / median / max over scenes is printed and
written next to it (compute_metrics_summary.csv).
"""

import argparse
import csv
import statistics
from collections import defaultdict
from pathlib import Path

INDOOR = Path.home() / 'indoor'
METRICS = INDOOR / 'evaluation' / 'automation' / 'metrics.csv'
STATE = INDOOR / 'evaluation' / 'automation' / 'state.csv'
STEP_ORDER = ['capture', 'build', 'localize_A', 'localize_B',
              'eval_vlmaps_A', 'eval_vlmaps_B', 'eval_clipseg']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--out',
        default=None)
    parser.add_argument('--mapping-protocol', default='sparse24',
                        choices=['sparse24', 'dense'])
    parser.add_argument('--postprocess', default='merge2m',
                        choices=['merge2m', 'upstream_post', 'fov'],
                        help='upstream_post / fov: reads '
                             'evaluation/automation/<pp>/<mapping>/ and '
                             'writes vlmaps_results_<pp>[_dense]/ (they only '
                             'have localize and eval; capture and build are '
                             'shared with merge2m). Default unchanged.')
    args = parser.parse_args()
    global METRICS, STATE
    if args.mapping_protocol == 'dense':
        METRICS = INDOOR / 'evaluation' / 'automation' / 'dense' / 'metrics.csv'
        STATE = INDOOR / 'evaluation' / 'automation' / 'dense' / 'state.csv'
    if args.postprocess != 'merge2m':
        base = (INDOOR / 'evaluation' / 'automation' / args.postprocess
                / args.mapping_protocol)
        METRICS, STATE = base / 'metrics.csv', base / 'state.csv'
    if args.out is None:
        tag = '' if args.postprocess == 'merge2m' else f'_{args.postprocess}'
        args.out = str(INDOOR / 'evaluation' / (
            f'vlmaps_results{tag}' if args.mapping_protocol == 'sparse24'
            else f'vlmaps_results{tag}_dense') / 'compute_metrics.csv')

    # Only (scene, step) pairs whose step finished (state.csv 'done'):
    # failed attempts also leave samples in metrics.csv.
    with open(STATE, encoding='utf-8', newline='') as f:
        done = {(r['scene'], r['step']) for r in csv.DictReader(f)
                if r['status'] == 'done'}

    latest = {}
    with open(METRICS, encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            if r['step'] not in STEP_ORDER \
                    or (r['scene'], r['step']) not in done:
                continue
            latest[(r['scene'], r['step'], r['metric'])] = r['value']

    columns = sorted({(step, metric) for _, step, metric in latest},
                     key=lambda c: (STEP_ORDER.index(c[0]), c[1]))
    scenes = sorted({scene for scene, _, _ in latest})
    names = [f'{step}.{metric}' for step, metric in columns]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    values = defaultdict(list)
    with open(out, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['scene'] + names)
        for scene in scenes:
            row = [scene]
            for (step, metric), name in zip(columns, names):
                v = latest.get((scene, step, metric), '')
                row.append(v)
                try:
                    values[name].append(float(v))
                except ValueError:
                    pass
            writer.writerow(row)

    summary = out.with_name('compute_metrics_summary.csv')
    with open(summary, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['metric', 'n', 'mean', 'median', 'max'])
        print('| métrica | n | media | mediana | máx |')
        print('|---|---|---|---|---|')
        for name in names:
            v = values[name]
            if not v:
                continue
            row = [name, len(v), round(statistics.mean(v), 1),
                   round(statistics.median(v), 1), round(max(v), 1)]
            writer.writerow(row)
            print('| ' + ' | '.join(str(x) for x in row) + ' |')
    print(f'{out} ({len(scenes)} escenas), {summary}')


if __name__ == '__main__':
    main()
