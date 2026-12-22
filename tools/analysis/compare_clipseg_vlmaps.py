#!/usr/bin/env python3
"""
CLIPSeg vs VLMaps comparison on paired episodes (object, condition,
position), with the definitions of evaluation/benchmark_clipseg_results/
README.md:

  detection   detection_success = 1
  perception  detection_success = 1 AND target_correct = 1
  e2e         detection_success = 1 AND target_correct = 1
              AND goal_region_reached = 1   (strict end-to-end)

goal_region_reached is the runner's criterion: final robot position within
0.25 m of the goal *published by that method* (CLIPSeg: semantic_localizer;
VLMaps: vlmaps_goal_provider), not of the object. To compare where the
robot actually stops, the final 2D distance to the GT bbox of the expected
instance is reported as well (final_distance_to_bbox.py).

Rates with Wilson 95 % intervals; method pairs with the exact two-sided
McNemar test (binomial on discordant pairs), global and per condition.
Only episodes present in every method are used.

    python3 tools/analysis/compare_clipseg_vlmaps.py \
        --method CLIPSeg evaluation/benchmark_clipseg_results/benchmark_clipseg_results.csv \
        --method VLMaps_A evaluation/vlmaps_results/benchmark_vlmaps_results_A.csv \
        --method VLMaps_B evaluation/vlmaps_results/benchmark_vlmaps_results_B.csv \
        --out-dir evaluation/vlmaps_results/analysis
"""

import argparse
import csv
import math
import statistics
import sys
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import final_distance_to_bbox as fd  # noqa: E402

CONDITIONS = ['I0', 'I25', 'I50', 'O20', 'O50', 'O80']
METRICS = ['detection', 'perception', 'e2e']
METRIC_NAMES = {'detection': 'Detección',
                'perception': 'Percepción correcta',
                'e2e': 'Éxito E2E estricto'}


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return float('nan'), float('nan')
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def flag(r, key):
    return str(r.get(key, '')).strip() == '1'


def outcomes(r):
    det = flag(r, 'detection_success')
    per = det and flag(r, 'target_correct')
    return {'detection': det, 'perception': per,
            'e2e': per and flag(r, 'goal_region_reached')}


def final_distance(r):
    pos, gt = fd.object_config(r['object'])
    p = pos[r['position_id']]
    start_w = (float(p['x']), float(p['y']))
    bbox = gt['instances'][gt['expected_nearest_instance'][
        r['position_id']]['instance']]['bounds']
    if r['navigation_status'] == 'NO_DETECTION' or not r.get('final_robot_x'):
        return None
    wo = r.get('_world_odom') or fd.derive_world_odom(r, start_w)
    fx, fy = fd.to_world(wo, float(r['final_robot_x']),
                         float(r['final_robot_y']))
    return fd.bbox_dist_2d(fx, fy, bbox)


def load(path):
    with open(path, encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    return {(r['object'], r['condition'], r['position_id']): r for r in rows}


def attach_world_odom(rows, results_glob):
    """World<-odom logged by the runner (eval_step sidecars), by episode."""
    for side in fd.glob.glob(str(fd.INDOOR / results_glob)):
        if not side.endswith('_world_odom.csv'):
            continue
        obj_cond = Path(side).parts[-4:-2]   # .../<obj>/<cond>/csv/x.csv
        with open(side, encoding='utf-8', newline='') as f:
            for s in csv.DictReader(f):
                key = (obj_cond[0], obj_cond[1], s['position_id'])
                if key in rows:
                    rows[key]['_world_odom'] = (
                        float(s['world_odom_x']), float(s['world_odom_y']),
                        math.radians(float(s['world_odom_yaw_deg'])))


def pct(k, n):
    lo, hi = wilson(k, n)
    return f'{100 * k / n:.1f} % [{100 * lo:.1f}, {100 * hi:.1f}]' if n \
        else '-'


def pct_tex(k, n):
    lo, hi = wilson(k, n)
    return (f'{100 * k / n:.1f} [{100 * lo:.1f}, {100 * hi:.1f}]'
            if n else '--')


def median_or_dash(values):
    return f'{statistics.median(values):.2f}' if values else '-'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--method', nargs=2, action='append', required=True,
                        metavar=('LABEL', 'CSV'))
    parser.add_argument('--world-odom', nargs=2, action='append',
                        default=[], metavar=('LABEL', 'GLOB'),
                        help='Sidecar *_world_odom.csv of a method '
                             '(else World<-odom is derived from the row).')
    parser.add_argument('--out-dir', required=True)
    args = parser.parse_args()

    methods = [label for label, _ in args.method]
    data = {label: load(path) for label, path in args.method}
    for label, pattern in args.world_odom:
        attach_world_odom(data[label], pattern)
    keys = sorted(set.intersection(*(set(d) for d in data.values())),
                  key=lambda k: (k[0], CONDITIONS.index(k[1]), k[2]))
    if not keys:
        raise SystemExit('Sin episodios comunes')

    groups = [('Global', keys)] + [
        (c, [k for k in keys if k[1] == c]) for c in CONDITIONS]
    groups = [(g, ks) for g, ks in groups if ks]

    res = {m: {k: outcomes(data[m][k]) for k in keys} for m in methods}
    dist = {m: {k: final_distance(data[m][k]) for k in keys}
            for m in methods}

    md, tex = [], []
    md.append(f'# CLIPSeg vs VLMaps: {len(keys)} episodios pareados '
              f'({len({k[:2] for k in keys})} escenas)\n')
    md.append('`goal_region_reached` se mide contra la meta publicada por '
              'cada método (tolerancia 0,25 m), no contra el objeto. La '
              'distancia final al bbox del GT (2D, instancia esperada) '
              'compara dónde se detiene el robot.\n')

    for metric in METRICS:
        md.append(f'\n## {METRIC_NAMES[metric]} (IC Wilson 95 %)\n')
        md.append('| Grupo | n | ' + ' | '.join(methods) + ' |')
        md.append('|---|---|' + '---|' * len(methods))
        tex.append(f'% {METRIC_NAMES[metric]}')
        tex.append('\\begin{tabular}{l r ' + 'c ' * len(methods) + '}')
        tex.append('\\hline')
        tex.append('Condition & $n$ & ' + ' & '.join(
            m.replace('_', '\\_') for m in methods) + ' \\\\')
        tex.append('\\hline')
        for g, ks in groups:
            n = len(ks)
            cells = [pct(sum(res[m][k][metric] for k in ks), n)
                     for m in methods]
            md.append(f'| {g} | {n} | ' + ' | '.join(cells) + ' |')
            tex.append(f'{g} & {n} & ' + ' & '.join(
                pct_tex(sum(res[m][k][metric] for k in ks), n)
                for m in methods) + ' \\\\')
        tex.append('\\hline')
        tex.append('\\end{tabular}\n')

        if len(methods) > 1:
            md.append(f'\n### McNemar exacta, {METRIC_NAMES[metric]}\n')
            md.append('| Grupo | Par | solo 1.º | solo 2.º | p |')
            md.append('|---|---|---|---|---|')
            for g, ks in groups:
                for a, b in combinations(methods, 2):
                    only_a = sum(res[a][k][metric] and not res[b][k][metric]
                                 for k in ks)
                    only_b = sum(res[b][k][metric] and not res[a][k][metric]
                                 for k in ks)
                    p = mcnemar_exact(only_a, only_b)
                    md.append(f'| {g} | {a} vs {b} | {only_a} | {only_b} '
                              f'| {p:.4g} |')

    md.append('\n## Éxito E2E y distancia final al bbox del GT\n')
    md.append('Mediana (m) de la distancia final 2D al bbox de la '
              'instancia esperada: en episodios con navegación '
              '(`navigation_status` ≠ NO_DETECTION) y en los éxitos E2E.\n')
    md.append('| Grupo | Método | E2E | n navegación | mediana d (navegación) '
              '| mediana d (E2E) | d ≤ 1,0 m (navegación) |')
    md.append('|---|---|---|---|---|---|---|')
    for g, ks in groups:
        for m in methods:
            nav = [dist[m][k] for k in ks if dist[m][k] is not None]
            e2e = [dist[m][k] for k in ks
                   if dist[m][k] is not None and res[m][k]['e2e']]
            near = sum(d <= 1.0 for d in nav)
            md.append(
                f'| {g} | {m} | '
                f'{pct(sum(res[m][k]["e2e"] for k in ks), len(ks))} | '
                f'{len(nav)} | {median_or_dash(nav)} | '
                f'{median_or_dash(e2e)} | {near}/{len(nav)} |')

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'comparison.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    (out / 'comparison_tables.tex').write_text('\n'.join(tex) + '\n',
                                               encoding='utf-8')
    with open(out / 'paired_episodes.csv', 'w', newline='',
              encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['object', 'condition', 'position_id'] + [
            f'{m}_{x}' for m in methods
            for x in METRICS + ['final_dist_bbox_m']])
        for k in keys:
            row = list(k)
            for m in methods:
                row += [int(res[m][k][x]) for x in METRICS]
                d = dist[m][k]
                row.append('' if d is None else round(d, 3))
            w.writerow(row)
    print('\n'.join(md))
    print(f'\n{out}/comparison.md, comparison_tables.tex, '
          'paired_episodes.csv')


if __name__ == '__main__':
    main()
