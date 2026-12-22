#!/usr/bin/env python3
"""
Offline recomputation of target_correct for every method with common rules
(2026-12-02). Nothing is re-run: it uses the target point that the runner
already logged per episode (target_world_x/y/z = /semantic_object/
point_odom_stable taken to World with the World<-odom of that episode).

Rules (tolerance = target_margin_m of each GT file, 0.2 m for all objects):
  runner   (x, y) inside the XY bbox of the EXPECTED instance (the GT instance
           nearest to the start pose, expected_nearest_instance) +- margin.
           This is evaluation_runner.evaluate_multi_instance_target; it is
           recomputed here only to check that it reproduces the CSV.
  any2d    (x, y) inside the XY bbox +- margin of ANY GT instance.
  exp3d    (x, y, z) inside the 3D bbox +- margin of the expected instance.
  any3d    (x, y, z) inside the 3D bbox +- margin of ANY GT instance
           (proposed common rule: "a valid instance of the object").

perception = detection AND correct; e2e = perception AND goal_region_reached
(goal_region_reached is not recomputed: it does not depend on the rule).

    python3 tools/analysis/common_target_rule.py \
        --out-dir evaluation/paper_tables_common_rule [--extra LABEL=CSV ...]
"""

import argparse
import csv
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_clipseg_vlmaps as cmp  # noqa: E402

EV = Path.home() / 'indoor' / 'evaluation'
METHODS = [
    ('CLIPSeg (autor)', EV / 'benchmark_clipseg_results'
     / 'benchmark_clipseg_results.csv'),
    ('CLIPSeg', EV / 'clipseg_rerun_results'
     / 'benchmark_clipseg_rerun_results.csv'),
    ('VLMaps-S24 A', EV / 'vlmaps_results' / 'benchmark_vlmaps_results_A.csv'),
    ('VLMaps-S24 B', EV / 'vlmaps_results' / 'benchmark_vlmaps_results_B.csv'),
    ('VLMaps-Dense A', EV / 'vlmaps_results_dense'
     / 'benchmark_vlmaps_results_dense_A.csv'),
    ('VLMaps-Dense B', EV / 'vlmaps_results_dense'
     / 'benchmark_vlmaps_results_dense_B.csv'),
]
RULES = ['runner', 'any2d', 'exp3d', 'any3d']
RULE_MD = {
    'runner': 'regla del runner (2D, instancia esperada)',
    'any2d': '2D, cualquier instancia del GT',
    'exp3d': '3D, instancia esperada',
    'any3d': '3D, cualquier instancia del GT (regla común propuesta)',
}
CONDITIONS = cmp.CONDITIONS


def gt_of(obj, cache={}):
    if obj not in cache:
        with open(EV / 'config' / f'{obj}_ground_truth.yaml',
                  encoding='utf-8') as f:
            cache[obj] = yaml.safe_load(f)
    return cache[obj]


def inside(p, b, m, use_z):
    ok = (b['xmin'] - m <= p[0] <= b['xmax'] + m
          and b['ymin'] - m <= p[1] <= b['ymax'] + m)
    if use_z:
        ok = ok and b['zmin'] - m <= p[2] <= b['zmax'] + m
    return ok


def correct(r, rule):
    if not cmp.flag(r, 'detection_success') or r['target_world_x'] in ('',
                                                                      None):
        return 0
    g = gt_of(r['object'])
    m = float(g['target_margin_m'])
    p = (float(r['target_world_x']), float(r['target_world_y']),
         float(r['target_world_z']))
    exp = g['expected_nearest_instance'][r['position_id']]['instance']
    insts = ([g['instances'][exp]['bounds']] if rule in ('runner', 'exp3d')
             else [v['bounds'] for v in g['instances'].values()])
    use_z = rule in ('exp3d', 'any3d')
    return int(any(inside(p, b, m, use_z) for b in insts))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--extra', action='append', default=[],
                    help='LABEL=CSV, more methods (e.g. upstream_post)')
    ap.add_argument('--subset', default=None,
                    help='Only this condition (e.g. I0)')
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    methods = list(METHODS) + [
        (e.split('=', 1)[0], Path(e.split('=', 1)[1])) for e in args.extra]

    data = {lab: cmp.load(p) for lab, p in methods}
    labels = [lab for lab, _ in methods]
    keys = sorted(set.intersection(*(set(d) for d in data.values())),
                  key=lambda k: (k[0], CONDITIONS.index(k[1]), k[2]))
    if args.subset:
        keys = [k for k in keys if k[1] == args.subset]

    # check: the runner rule recomputed equals the logged target_correct
    mism = []
    for lab in labels:
        for k in keys:
            r = data[lab][k]
            if not cmp.flag(r, 'detection_success'):
                continue
            if correct(r, 'runner') != cmp.flag(r, 'target_correct'):
                mism.append((lab, k))

    res = {}
    rows_out = []
    for lab in labels:
        for k in keys:
            r = data[lab][k]
            det = cmp.flag(r, 'detection_success')
            goal = cmp.flag(r, 'goal_region_reached')
            row = {'method': lab, 'object': k[0], 'condition': k[1],
                   'position_id': k[2], 'detection': det,
                   'target_correct_logged': cmp.flag(r, 'target_correct'),
                   'goal_region_reached': goal,
                   'target_world_x': r['target_world_x'],
                   'target_world_y': r['target_world_y'],
                   'target_world_z': r['target_world_z']}
            for rule in RULES:
                c = det and correct(r, rule)
                res[(lab, rule, k)] = {'perception': int(bool(c)),
                                       'e2e': int(bool(c and goal))}
                row[f'correct_{rule}'] = int(bool(c))
            rows_out.append(row)
    with open(out / 'episodes_common_rule.csv', 'w', newline='',
              encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0]))
        w.writeheader()
        w.writerows(rows_out)

    groups = [('Global', keys)] + [
        (c, [k for k in keys if k[1] == c]) for c in CONDITIONS]
    groups = [(g, ks) for g, ks in groups if ks]

    def pct(k, n):
        lo, hi = cmp.wilson(k, n)
        return (f'{100 * k / n:.1f} [{100 * lo:.1f}; {100 * hi:.1f}]'
                .replace('.', ',')) if n else '–'

    md = [f'# target_correct con reglas comunes ({len(keys)} episodios '
          'pareados)', '',
          'Recalculado fuera de línea a partir del punto `target_world_*` '
          'que registró el runner en cada episodio. Tolerancia: '
          '`target_margin_m` del GT (0,2 m en los 10 objetos), la misma para '
          'todos los métodos.', '',
          f'Comprobación: la regla del runner recalculada coincide con '
          f'`target_correct` del CSV en todos los episodios con detección '
          f'salvo {len(mism)}.', '']
    if mism:
        md.append('Discrepancias: ' + ', '.join(
            f'{lab} {"_".join(k)}' for lab, k in mism[:20]))
        md.append('')
    for metric, title in (('perception', 'Percepción correcta'),
                          ('e2e', 'Éxito E2E estricto')):
        for rule in RULES:
            md += [f'## {title}, %: {RULE_MD[rule]}', '',
                   '| Condición | n | ' + ' | '.join(labels) + ' |',
                   '|---|---|' + '---|' * len(labels)]
            for g, ks in groups:
                md.append(f'| {g} | {len(ks)} | ' + ' | '.join(
                    pct(sum(res[(lab, rule, k)][metric] for k in ks),
                        len(ks)) for lab in labels) + ' |')
            md.append('')
    # McNemar, CLIPSeg (rerun) vs the rest, per rule, global
    md += ['## McNemar exacta, CLIPSeg (rerun) frente a cada método, global',
           '', 'Celdas: solo CLIPSeg / solo el otro; p.', '',
           '| Métrica | Regla | ' + ' | '.join(
               lab for lab in labels if lab != 'CLIPSeg') + ' |',
           '|---|---|' + '---|' * (len(labels) - 1)]
    for metric in ('perception', 'e2e'):
        for rule in RULES:
            cells = []
            for lab in labels:
                if lab == 'CLIPSeg':
                    continue
                b = sum(res[('CLIPSeg', rule, k)][metric]
                        and not res[(lab, rule, k)][metric] for k in keys)
                c = sum(res[(lab, rule, k)][metric]
                        and not res[('CLIPSeg', rule, k)][metric]
                        for k in keys)
                p = cmp.mcnemar_exact(b, c)
                cells.append(f'{b}/{c}; ' + (f'{p:.1e}' if p < 1e-3
                                             else f'{p:.3f}').replace('.', ','))
            md.append(f'| {metric} | {rule} | ' + ' | '.join(cells) + ' |')
    (out / 'common_rule.md').write_text('\n'.join(md) + '\n',
                                        encoding='utf-8')
    print('\n'.join(md))


if __name__ == '__main__':
    main()
