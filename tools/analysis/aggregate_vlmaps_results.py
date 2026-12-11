#!/usr/bin/env python3
"""
Aggregates the per-scene VLMaps runner CSVs of one protocol into
evaluation/vlmaps_results/benchmark_vlmaps_results_<P>.csv with exactly the
columns of benchmark_clipseg_results.csv (checked; aborts otherwise).

    python3 tools/analysis/aggregate_vlmaps_results.py --protocol A
    python3 tools/analysis/aggregate_vlmaps_results.py --protocol B \
        [--b-reuse-a]

Per scene, the most recent runner CSV
vlmaps_results/<P>/<obj>/<cond>/csv/<scene>_vlmaps_<P>_<stamp>.csv is used
(sidecars *_world_odom.csv / *_provider.csv are skipped). Scenes without a
CSV are listed as missing. Rows are sorted like the CLIPSeg file
(object, condition, position).

    python3 tools/analysis/aggregate_vlmaps_results.py \
        --protocol clipseg_rerun     # CLIPSeg rerun of this machine ->
        # evaluation/clipseg_rerun_results/benchmark_clipseg_rerun_results.csv

--mapping-protocol dense: reads evaluation/vlmaps_results_dense/<P>/... and
writes vlmaps_results_dense/benchmark_vlmaps_results_dense_<P>.csv with the
CLIPSeg columns plus a last column mapping_protocol = dense. The default
(sparse24) output is unchanged.

The runner's default output folder evaluation/automated_runs/ is never
read (diagnostic runs leave copies there).

--b-reuse-a: for objects whose protocol-B query equals the CLIPSeg prompt
(same_as_a in evaluation/config/vlmaps_protocols.yaml) and that have no
B run, the protocol-A rows are used for B (identical targets by
construction); their `scenario` column keeps the A label, so the reuse is
visible in the file.
"""

import argparse
import csv
import sys
from pathlib import Path

import yaml

INDOOR = Path.home() / 'indoor'
EVAL = INDOOR / 'evaluation'
CLIPSEG_CSV = EVAL / 'benchmark_clipseg_results' / 'benchmark_clipseg_results.csv'
RESULTS = EVAL / 'vlmaps_results'
AUTOMATED_RUNS = EVAL / 'automated_runs'
CONDITIONS = ['I0', 'I25', 'I50', 'O20', 'O50', 'O80']


def reference_columns():
    with open(CLIPSEG_CSV, 'r', encoding='utf-8', newline='') as f:
        return next(csv.reader(f))


def clipseg_order():
    order = []
    with open(CLIPSEG_CSV, 'r', encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            key = (row['object'], row['condition'])
            if key not in order:
                order.append(key)
    return order


POSTPROCESS = 'merge2m'


def latest_csv(protocol, obj, cond, mapping='sparse24'):
    if protocol == 'clipseg_rerun':
        folder = EVAL / 'clipseg_rerun_results' / obj / cond / 'csv'
        pattern = f'{obj}_{cond}_clipseg_rerun_*.csv'
    else:
        folder = RESULTS / protocol / obj / cond / 'csv'
        pattern = (f'{obj}_{cond}_vlmaps_{protocol}_*.csv'
                   if mapping == 'sparse24' else
                   f'{obj}_{cond}_vlmaps_{mapping}_{protocol}_*.csv')
        if POSTPROCESS != 'merge2m':
            pattern = pattern.replace(f'_{protocol}_*.csv',
                                      f'_{protocol}_{POSTPROCESS}_*.csv')
    if not folder.is_dir():
        return None
    if AUTOMATED_RUNS in folder.resolve().parents:
        raise SystemExit(f'{folder} está dentro de {AUTOMATED_RUNS}')
    found = sorted(
        p for p in folder.glob(pattern)
        if not p.stem.endswith(('_world_odom', '_provider', '_latency',
                                '_latency_summary')))
    return found[-1] if found else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--protocol', choices=['A', 'B', 'clipseg_rerun'],
                        required=True)
    parser.add_argument('--b-reuse-a', action='store_true')
    parser.add_argument('--out', default=None)
    parser.add_argument('--mapping-protocol', default='sparse24',
                        choices=['sparse24', 'dense'])
    parser.add_argument('--postprocess', default='merge2m',
                        choices=['merge2m', 'upstream_post', 'fov'],
                        help='upstream_post: reads evaluation/vlmaps_results_'
                             'upstream_post[_dense]/ and adds a last column '
                             'postprocess. Default output unchanged.')
    args = parser.parse_args()
    global RESULTS, POSTPROCESS
    POSTPROCESS = args.postprocess
    if args.mapping_protocol == 'dense':
        if args.protocol == 'clipseg_rerun':
            raise SystemExit('CLIPSeg no depende del protocolo de mapeo')
        RESULTS = EVAL / 'vlmaps_results_dense'

    columns = reference_columns()
    with open(EVAL / 'config' / 'vlmaps_protocols.yaml', 'r',
              encoding='utf-8') as f:
        same_as_a = {
            obj: bool(v['same_as_a'])
            for obj, v in yaml.safe_load(f)['protocols']['B']
            ['queries'].items()}

    rows, missing, reused = [], [], []
    for obj, cond in clipseg_order():
        path = latest_csv(args.protocol, obj, cond, args.mapping_protocol)
        if path is None and args.protocol == 'B' and args.b_reuse_a \
                and same_as_a.get(obj):
            path = latest_csv('A', obj, cond, args.mapping_protocol)
            if path is not None:
                reused.append(f'{obj}_{cond}')
        if path is None:
            missing.append(f'{obj}_{cond}')
            continue
        with open(path, 'r', encoding='utf-8', newline='') as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != columns:
                raise SystemExit(f'Columnas distintas en {path}')
            scene_rows = list(reader)
        scene_rows.sort(key=lambda r: r['position_id'])
        rows.extend(scene_rows)

    if args.postprocess != 'merge2m':
        if args.protocol == 'clipseg_rerun':
            raise SystemExit('CLIPSeg no tiene postproceso VLMaps')
        suffix = '' if args.mapping_protocol == 'sparse24' else '_dense'
        RESULTS = EVAL / f'vlmaps_results_{args.postprocess}{suffix}'
        rows, missing, reused = [], [], []
        for obj, cond in clipseg_order():
            path = latest_csv(args.protocol, obj, cond, args.mapping_protocol)
            if path is None and args.protocol == 'B' and args.b_reuse_a \
                    and same_as_a.get(obj):
                path = latest_csv('A', obj, cond, args.mapping_protocol)
                if path is not None:
                    reused.append(f'{obj}_{cond}')
            if path is None:
                missing.append(f'{obj}_{cond}')
                continue
            with open(path, 'r', encoding='utf-8', newline='') as f:
                reader = csv.DictReader(f)
                if reader.fieldnames != columns:
                    raise SystemExit(f'Columnas distintas en {path}')
                scene_rows = list(reader)
            scene_rows.sort(key=lambda r: r['position_id'])
            rows.extend(scene_rows)

    if args.out:
        out = Path(args.out)
    elif args.postprocess != 'merge2m':
        out = (RESULTS / f'benchmark_vlmaps_results_{args.postprocess}'
               f'{suffix}_{args.protocol}.csv')
    elif args.protocol == 'clipseg_rerun':
        out = (EVAL / 'clipseg_rerun_results'
               / 'benchmark_clipseg_rerun_results.csv')
    elif args.mapping_protocol == 'dense':
        out = RESULTS / f'benchmark_vlmaps_results_dense_{args.protocol}.csv'
    else:
        out = RESULTS / f'benchmark_vlmaps_results_{args.protocol}.csv'
    if args.mapping_protocol == 'dense':
        columns = columns + ['mapping_protocol']
        for r in rows:
            r['mapping_protocol'] = 'dense'
    if args.postprocess != 'merge2m':
        columns = columns + ['postprocess']
        for r in rows:
            r['postprocess'] = args.postprocess
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    print(f'{out}: {len(rows)} episodios')
    if reused:
        print(f'B reutiliza A (same_as_a): {len(reused)} escenas')
    if missing:
        print(f'Sin CSV ({len(missing)}): {", ".join(missing)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
