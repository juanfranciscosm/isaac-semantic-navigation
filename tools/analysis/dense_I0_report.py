#!/usr/bin/env python3
"""
dense_I0 report: per object (the 10 I0 scenes), sparse24 vs dense.

Inputs (all produced beforehand, nothing is recomputed here):
  results    evaluation/vlmaps_results/benchmark_vlmaps_results_{A,B}.csv
             evaluation/vlmaps_results_dense/benchmark_vlmaps_results_dense_{A,B}.csv
  targets    evaluation/vlmaps_targets{,_dense}/{A,B}/<scene>.yaml
  coverage   diagnostics/vlmaps_coverage/coverage_I0_{sparse24,dense}.csv
  labels     diagnostics/vlmaps_vocabulary/bbox_labels_I0_{sparse24,dense}.csv
  distance   evaluation/vlmaps_results_dense/analysis/final_distance_to_bbox_I0.csv
  cost       evaluation/vlmaps_results{,_dense}/compute_metrics.csv

    python3 tools/analysis/dense_I0_report.py \
        --out-dir evaluation/vlmaps_results_dense/analysis

Writes dense_I0_per_object.csv (one row per object, protocol and mapping)
and dense_I0_tables.md. B rows exist only where the B query differs from
A (same_as_a: false); elsewhere B = A by construction.
"""

import argparse
import csv
import statistics
from collections import defaultdict
from pathlib import Path

import yaml

INDOOR = Path.home() / 'indoor'
EV = INDOOR / 'evaluation'
DIAG = EV / 'automation' / 'diagnostics'
OBJECTS = ['boxes', 'cargo_vehicle', 'chair', 'computer',
           'cylindrical_container', 'door', 'drinks_machine',
           'electrical_panel', 'extinguisher', 'medical_bag']
MAPPINGS = ['sparse24', 'dense']


def read_csv(p):
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def results(mapping, proto):
    if mapping == 'sparse24':
        p = EV / 'vlmaps_results' / f'benchmark_vlmaps_results_{proto}.csv'
    else:
        p = (EV / 'vlmaps_results_dense'
             / f'benchmark_vlmaps_results_dense_{proto}.csv')
    out = defaultdict(list)
    for r in read_csv(p):
        if r['condition'] == 'I0':
            out[r['object']].append(r)
    return out


def targets(mapping, proto, obj):
    base = EV / ('vlmaps_targets' if mapping == 'sparse24'
                 else 'vlmaps_targets_dense')
    with open(base / proto / f'{obj}_I0.yaml', encoding='utf-8') as f:
        return yaml.safe_load(f)


def by_scene(rows):
    out = defaultdict(list)
    for r in rows:
        out[r['scene']].append(r)
    return out


def i(v):
    return 1 if str(v).strip() in ('1', '1.0', 'True', 'true') else 0


def fmt(v, nd=2):
    if v is None or v == '':
        return '–'
    if isinstance(v, float):
        if v != 0 and (abs(v) < 1e-2 or abs(v) >= 1e5):
            return f'{v:.1e}'
        return f'{v:.{nd}f}'
    return str(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', required=True)
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    with open(EV / 'config' / 'vlmaps_protocols.yaml', encoding='utf-8') as f:
        bq = yaml.safe_load(f)['protocols']['B']['queries']
    cov = {m: by_scene(read_csv(DIAG / 'vlmaps_coverage'
                                / f'coverage_I0_{m}.csv')) for m in MAPPINGS}
    # bbox_labels_I0_<m>.csv: [query, other] with the B query (= A query
    # where same_as_a); bbox_labels_I0_<m>_A.csv: with the A prompt, for
    # the objects whose B query differs
    lab = {m: by_scene(read_csv(DIAG / 'vlmaps_vocabulary'
                                / f'bbox_labels_I0_{m}.csv')) for m in MAPPINGS}
    lab_a = {m: by_scene(read_csv(DIAG / 'vlmaps_vocabulary'
                                  / f'bbox_labels_I0_{m}_A.csv'))
             for m in MAPPINGS}
    dist = defaultdict(list)
    for r in read_csv(EV / 'vlmaps_results_dense' / 'analysis'
                      / 'final_distance_to_bbox_I0.csv'):
        dist[(r['method'], r['object'])].append(r)
    cost = {
        'sparse24': {r['scene']: r for r in read_csv(
            EV / 'vlmaps_results' / 'compute_metrics.csv')},
        'dense': {r['scene']: r for r in read_csv(
            EV / 'vlmaps_results_dense' / 'compute_metrics.csv')},
    }
    res = {(m, p): results(m, p) for m in MAPPINGS for p in 'AB'}

    rows = []
    for obj in OBJECTS:
        scene = f'{obj}_I0'
        for proto in 'AB':
            if proto == 'B' and bq[obj]['same_as_a']:
                continue
            for m in MAPPINGS:
                eps = res[(m, proto)][obj]
                t = targets(m, proto, obj)
                c = cov[m][scene]
                lb = lab[m][scene]
                lq = (lab_a[m][scene] if proto == 'A'
                      and not bq[obj]['same_as_a'] else lb)
                assert all(r['query'] == t['query'] for r in lq), (obj, m)
                d = [float(r['final_dist_expected_bbox_2d_m'])
                     for r in dist[(f'{m}_{proto}', obj)]
                     if r['navigation_status'] != 'NO_DETECTION']
                rows.append({
                    'object': obj, 'protocol': proto,
                    'query': t['query'], 'mapping': m,
                    'map_voxels': t.get('map_voxels', ''),
                    'bbox_instances': '+'.join(r['instance'] for r in c),
                    'frames_seen_any': '+'.join(r['frames_seen_any']
                                                for r in c),
                    'bbox_voxels': sum(int(r['map_voxels']) for r in c),
                    'bbox_feat_norm_median': '/'.join(
                        fmt(float(r['map_feat_norm_median'])) for r in c),
                    'bbox_vocab_top': ' / '.join(
                        r['vocab_top_labels'].split(';')[0].strip() or '–'
                        for r in lb),
                    'bbox_vocab_top3': ' / '.join(r['vocab_top_labels']
                                                  for r in lb),
                    'positive_voxels': t['positive_voxels'],
                    'positive_in_bbox': sum(
                        int(r['twoclass_positive_in_bbox']) for r in lq),
                    'instances': t.get('instance_count', 0),
                    'n': len(eps),
                    'detection': sum(i(r['detection_success']) for r in eps),
                    'target_correct': sum(i(r['target_correct'])
                                          for r in eps),
                    'succeeded': sum(r['navigation_status'] == 'SUCCEEDED'
                                     for r in eps),
                    'goal_region': sum(i(r['goal_region_reached'])
                                       for r in eps),
                    'e2e': sum(i(r['detection_success'])
                               * i(r['target_correct'])
                               * i(r['goal_region_reached']) for r in eps),
                    'final_dist_bbox_median_m': (
                        round(statistics.median(d), 2) if d else ''),
                    'final_dist_bbox_n': len(d),
                })
    with open(out / 'dense_I0_per_object.csv', 'w', newline='',
              encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    md = ['## Mapeo: dentro del bbox del GT (independiente de la consulta)',
          '',
          '| Objeto | Instancias GT | Frames que ven el bbox (s24 → dense) '
          '| Vóxeles en el bbox (s24 → dense) | Norma mediana (s24 → dense) '
          '| Etiqueta ganadora s24 | Etiqueta ganadora dense |',
          '|---|---|---|---|---|---|---|']
    for obj in OBJECTS:
        a = {r['mapping']: r for r in rows
             if r['object'] == obj and r['protocol'] == 'A'}
        s, dn = a['sparse24'], a['dense']
        md.append(
            f"| {obj} | {s['bbox_instances']} | {s['frames_seen_any']} → "
            f"{dn['frames_seen_any']} | {s['bbox_voxels']} → "
            f"{dn['bbox_voxels']} | {s['bbox_feat_norm_median']} → "
            f"{dn['bbox_feat_norm_median']} | {s['bbox_vocab_top']} | "
            f"{dn['bbox_vocab_top']} |")
    md += ['', '## Localización y navegación (4 episodios por fila)', '',
           '| Objeto | Prot. | Consulta | Mapeo | Positivos (en bbox) '
           '| Instancias | Detección | target_correct | goal_region '
           '| E2E | Dist. final al bbox, mediana (n) |',
           '|---|---|---|---|---|---|---|---|---|---|---|']
    for r in rows:
        md.append(
            f"| {r['object']} | {r['protocol']} | {r['query']} | "
            f"{r['mapping']} | {r['positive_voxels']} "
            f"({r['positive_in_bbox']}) | {r['instances']} | "
            f"{r['detection']}/{r['n']} | {r['target_correct']}/{r['n']} | "
            f"{r['goal_region']}/{r['n']} | **{r['e2e']}/{r['n']}** | "
            f"{fmt(r['final_dist_bbox_median_m'])} "
            f"({r['final_dist_bbox_n']}) |")
    tot = defaultdict(lambda: defaultdict(int))
    for r in rows:
        for k in ('n', 'detection', 'target_correct', 'goal_region', 'e2e'):
            tot[(r['protocol'], r['mapping'])][k] += r[k]
    md += ['', '| Total | Prot. | Mapeo | Episodios | Detección '
           '| target_correct | goal_region | E2E |', '|---|---|---|---|---|---|---|---|']
    for (p, m), t in sorted(tot.items()):
        md.append(f"| | {p} | {m} | {t['n']} | {t['detection']} | "
                  f"{t['target_correct']} | {t['goal_region']} | "
                  f"**{t['e2e']}** |")

    def g(m, scene, key, scale=1.0):
        v = cost[m].get(scene, {}).get(key, '')
        return float(v) / scale if v not in ('', None) else None

    md += ['', '## Costo por escena (I0)', '',
           '| Objeto | Captura min (s24 → dense) | Build min (s24 → dense) '
           '| Dataset GB (s24 → dense) | Mapa GB (s24 → dense) '
           '| VRAM build MiB (s24 → dense) | RAM build MiB (s24 → dense) '
           '| localize A s (s24 → dense) | eval A min (s24 → dense) |',
           '|---|---|---|---|---|---|---|---|---|']
    sums = defaultdict(float)
    for obj in OBJECTS:
        sc = f'{obj}_I0'
        cells = []
        for key, scale, nd in (
                ('capture.capture_step_wall_s', 60, 1),
                ('build.build_wall_s', 60, 1),
                ('capture.dataset_size_bytes', 1e9, 2),
                ('build.map_size_bytes', 1e9, 2),
                ('build.vlmaps_build_vram_peak_mib', 1, 0),
                ('build.vlmaps_build_rss_peak_mib', 1, 0),
                ('localize_A.localize_wall_s', 1, 1),
                ('eval_vlmaps_A.eval_wall_s', 60, 1)):
            a, b = g('sparse24', sc, key, scale), g('dense', sc, key, scale)
            for m, v in (('sparse24', a), ('dense', b)):
                if v is not None:
                    sums[(m, key)] += v
            cells.append(f'{fmt(a, nd)} → {fmt(b, nd)}')
        md.append(f'| {obj} | ' + ' | '.join(cells) + ' |')
    md.append('| **Suma 10 escenas** | '
              + ' | '.join(
                  f"{fmt(sums[('sparse24', k)], 1)} → "
                  f"{fmt(sums[('dense', k)], 1)}"
                  for k in ('capture.capture_step_wall_s',
                            'build.build_wall_s',
                            'capture.dataset_size_bytes',
                            'build.map_size_bytes'))
              + ' | | | | |')
    (out / 'dense_I0_tables.md').write_text('\n'.join(md) + '\n',
                                            encoding='utf-8')
    print('\n'.join(md))


if __name__ == '__main__':
    main()
