#!/usr/bin/env python3
"""
Final tables for the paper: CLIPSeg vs VLMaps (sparse24 and dense mapping,
query protocols A and B), per condition, on paired episodes
(object, condition, position).

    python3 tools/analysis/paper_tables.py --out-dir evaluation/paper_tables

Inputs (produced by aggregate_vlmaps_results.py and compute_metrics.py):
  CLIPSeg         evaluation/clipseg_rerun_results/benchmark_clipseg_rerun_results.csv
                  (rerun on this machine, same Isaac / Nav2 / runner stack)
  VLMaps-S24 A/B  evaluation/vlmaps_results/benchmark_vlmaps_results_{A,B}.csv
  VLMaps-Dense A/B evaluation/vlmaps_results_dense/benchmark_vlmaps_results_dense_{A,B}.csv
  costs           evaluation/vlmaps_results{,_dense}/compute_metrics.csv
  reference       evaluation/benchmark_clipseg_results/benchmark_clipseg_results.csv
                  (author's CLIPSeg run; only for the reproducibility table)

Definitions (evaluation/benchmark_clipseg_results/README.md, the same as
compare_clipseg_vlmaps.py, whose functions are reused):
  detection   detection_success = 1
  perception  detection AND target_correct = 1
  e2e         perception AND goal_region_reached = 1 (strict end-to-end)
Rates with Wilson 95 % intervals; exact two-sided McNemar on discordant
pairs. Final distance: 2D distance of the final robot position to the GT
bbox of the expected instance, over episodes that navigated.

Only episodes present in every method are used; if a method is incomplete
(e.g. dense still running) the tables say so in their header.

Outputs: paper_tables.md (Spanish), paper_tables.tex (English, booktabs),
paired_episodes.csv, cost_table.csv.

--variant upstream_post (2026-12-02, main VLMaps variant after the
fairness review): the VLMaps rows read evaluation/vlmaps_results_upstream_
post{,_dense}/ (query post-processing of the published VLMaps, without the
2 m merge). Mapping costs (capture, build) are shared with merge2m and come
from its compute_metrics.csv; query and evaluation costs come from the
variant's own compute_metrics.csv. The default (merge2m) is unchanged.

--with-fov (only with --variant upstream_post, 2026-12-04): adds the columns
VLMaps-Dense-FOV A/B (evaluation/vlmaps_results_fov_dense/: same dense map,
but in each episode only the map points visible in the first camera image
count), their McNemar pairs against CLIPSeg and VLMaps-Dense, and a note with
their extra query cost. Without it the output is unchanged.
"""

import argparse
import csv
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_clipseg_vlmaps as cmp  # noqa: E402

INDOOR = Path.home() / 'indoor'
EV = INDOOR / 'evaluation'
CONDITIONS = cmp.CONDITIONS
METRICS = cmp.METRICS
METRIC_MD = {'detection': 'Detección', 'perception': 'Percepción correcta',
             'e2e': 'Éxito E2E estricto'}
METRIC_TEX = {'detection': 'Detection', 'perception': 'Correct target',
              'e2e': 'Strict end-to-end success'}

# label, results CSV, world<-odom sidecar globs (later ones win)
METHODS = [
    ('CLIPSeg', EV / 'clipseg_rerun_results'
     / 'benchmark_clipseg_rerun_results.csv',
     ['evaluation/clipseg_rerun_results/*/*/csv/*_world_odom.csv']),
    ('VLMaps-S24 A', EV / 'vlmaps_results' / 'benchmark_vlmaps_results_A.csv',
     ['evaluation/vlmaps_results/A/*/*/csv/*.csv']),
    ('VLMaps-S24 B', EV / 'vlmaps_results' / 'benchmark_vlmaps_results_B.csv',
     ['evaluation/vlmaps_results/A/*/*/csv/*.csv',
      'evaluation/vlmaps_results/B/*/*/csv/*.csv']),
    ('VLMaps-Dense A', EV / 'vlmaps_results_dense'
     / 'benchmark_vlmaps_results_dense_A.csv',
     ['evaluation/vlmaps_results_dense/A/*/*/csv/*.csv']),
    ('VLMaps-Dense B', EV / 'vlmaps_results_dense'
     / 'benchmark_vlmaps_results_dense_B.csv',
     ['evaluation/vlmaps_results_dense/A/*/*/csv/*.csv',
      'evaluation/vlmaps_results_dense/B/*/*/csv/*.csv']),
]
PAIRS = [
    ('CLIPSeg', 'VLMaps-S24 A'), ('CLIPSeg', 'VLMaps-S24 B'),
    ('CLIPSeg', 'VLMaps-Dense A'), ('CLIPSeg', 'VLMaps-Dense B'),
    ('VLMaps-S24 A', 'VLMaps-Dense A'), ('VLMaps-S24 B', 'VLMaps-Dense B'),
    ('VLMaps-S24 A', 'VLMaps-S24 B'), ('VLMaps-Dense A', 'VLMaps-Dense B'),
]
AUTHOR_CSV = (EV / 'benchmark_clipseg_results'
              / 'benchmark_clipseg_results.csv')


def tex_esc(s):
    return s.replace('_', '\\_').replace('%', '\\%')


def pct_md(k, n):
    lo, hi = cmp.wilson(k, n)
    return (f'{100 * k / n:.1f} [{100 * lo:.1f}; {100 * hi:.1f}]'
            .replace('.', ',') if n else '–')


def pct_tex(k, n):
    lo, hi = cmp.wilson(k, n)
    return (f'{100 * k / n:.1f} {{\\scriptsize[{100 * lo:.1f}, '
            f'{100 * hi:.1f}]}}' if n else '--')


def p_fmt(p, tex=False):
    if p >= 0.001:
        s = f'{p:.3f}'
    else:
        mant, exp = f'{p:.1e}'.split('e')
        s = (f'${mant}\\times10^{{{int(exp)}}}$' if tex
             else f'{mant}·10^{int(exp)}')
    return s if tex else s.replace('.', ',')


def num(v, nd=1):
    return '–' if v is None else f'{v:.{nd}f}'.replace('.', ',')


def num_tex(v, nd=1):
    return '--' if v is None else f'{v:.{nd}f}'


def read_cost(path):
    with open(path, newline='', encoding='utf-8') as f:
        return {r['scene']: r for r in csv.DictReader(f)}


def col(rows, key, scale=1.0):
    vals = [float(r[key]) / scale for r in rows.values()
            if r.get(key) not in (None, '')]
    return vals


def variant_methods(variant):
    """METHODS with the VLMaps result folders of a post-process variant."""
    if variant == 'merge2m':
        return METHODS
    res = []
    for label, path, globs in METHODS:
        if label.startswith('VLMaps'):
            dense = 'Dense' in label
            old = 'vlmaps_results_dense' if dense else 'vlmaps_results'
            new = (f'vlmaps_results_{variant}_dense' if dense
                   else f'vlmaps_results_{variant}')
            path = EV / new / path.name.replace(
                'benchmark_vlmaps_results',
                f'benchmark_vlmaps_results_{variant}')
            globs = [g.replace(f'evaluation/{old}/', f'evaluation/{new}/')
                     for g in globs]
        res.append((label, path, globs))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--variant', default='merge2m',
                    choices=['merge2m', 'upstream_post'],
                    help='VLMaps query post-processing of the VLMaps rows')
    ap.add_argument('--with-fov', action='store_true',
                    help='Add VLMaps-Dense-FOV A/B (needs --variant '
                         'upstream_post).')
    args = ap.parse_args()
    if args.with_fov and args.variant != 'upstream_post':
        raise SystemExit('--with-fov requiere --variant upstream_post')
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    methods = list(variant_methods(args.variant))
    pairs = list(PAIRS)
    if args.with_fov:
        fov = EV / 'vlmaps_results_fov_dense'
        methods += [
            ('VLMaps-Dense-FOV A',
             fov / 'benchmark_vlmaps_results_fov_dense_A.csv',
             ['evaluation/vlmaps_results_fov_dense/A/*/*/csv/*.csv']),
            ('VLMaps-Dense-FOV B',
             fov / 'benchmark_vlmaps_results_fov_dense_B.csv',
             ['evaluation/vlmaps_results_fov_dense/A/*/*/csv/*.csv',
              'evaluation/vlmaps_results_fov_dense/B/*/*/csv/*.csv']),
        ]
        pairs += [('CLIPSeg', 'VLMaps-Dense-FOV A'),
                  ('CLIPSeg', 'VLMaps-Dense-FOV B'),
                  ('VLMaps-Dense A', 'VLMaps-Dense-FOV A'),
                  ('VLMaps-Dense B', 'VLMaps-Dense-FOV B')]

    labels = [m[0] for m in methods]
    data = {}
    for label, path, globs in methods:
        data[label] = cmp.load(path)
        for g in globs:
            cmp.attach_world_odom(data[label], g)
    per_method_n = {m: len(d) for m, d in data.items()}
    keys = sorted(set.intersection(*(set(d) for d in data.values())),
                  key=lambda k: (k[0], CONDITIONS.index(k[1]), k[2]))
    if not keys:
        raise SystemExit('Sin episodios comunes')
    groups = [('Global', keys)] + [
        (c, [k for k in keys if k[1] == c]) for c in CONDITIONS]
    groups = [(g, ks) for g, ks in groups if ks]
    res = {m: {k: cmp.outcomes(data[m][k]) for k in keys} for m in labels}
    dist = {m: {k: cmp.final_distance(data[m][k]) for k in keys}
            for m in labels}
    n_scenes = len({k[:2] for k in keys})

    md, tex = [], []
    md.append(f'# Tablas finales: CLIPSeg vs VLMaps ({len(keys)} episodios '
              f'pareados, {n_scenes} escenas)\n')
    md.append('Episodios por método antes de parear: ' + ', '.join(
        f'{m} {n}' for m, n in per_method_n.items()) + '.')
    if any(n < 236 for n in per_method_n.values()):
        md.append('\n**Atención: algún método no tiene los 236 episodios; '
                  'las tablas usan solo los pareados.**')
    md.append('\n- CLIPSeg: rerun en esta máquina, con el mismo Isaac 5.1, '
              'Nav2 y runner que VLMaps.\n'
              '- VLMaps-S24: mapeo con las 24 poses fijas del autor. '
              'VLMaps-Dense: 696 poses (grilla de 2 m × 6 orientaciones).\n'
              '- A: prompt exacto de CLIPSeg. B: nombre de categoría corto '
              '(igual a A en chair, cylindrical_container, electrical_panel, '
              'extinguisher y medical_bag).\n'
              '- E2E estricto: detección, objetivo correcto y llegada a la '
              'meta (0,25 m de la meta publicada por el método).\n'
              '- Intervalos de Wilson al 95 % entre corchetes; McNemar '
              'exacta bilateral sobre los pares discordantes.\n'
              f'- Post-proceso de la consulta VLMaps: **{args.variant}**'
              + (' (fiel al VLMaps publicado: get_pos, filtro de objetos '
                 'pequeños, isla más cercana, sin fusión a 2 m).\n'
                 if args.variant == 'upstream_post' else
                 ' (script del autor, fusión de componentes a 2 m).\n')
              + ('- VLMaps-Dense-FOV: el mismo mapa dense, pero en cada '
                 'episodio solo cuentan los puntos del mapa visibles en la '
                 'primera imagen de la cámara en la posición de inicio, es '
                 'decir, la misma vista inicial con la que empieza CLIPSeg. '
                 'Visible = dentro de la imagen y a ≤ 0,30 m de la '
                 'profundidad medida (no tapado). El resto de la consulta y '
                 'la navegación son iguales a VLMaps-Dense. No es un mapa '
                 'construido con una sola imagen.\n'
                 if args.with_fov else ''))
    tex.append('% Generated by tools/analysis/paper_tables.py. Requires '
               '\\usepackage{booktabs}.')
    tex.append(f'% {len(keys)} paired episodes, {n_scenes} scenes. '
               f'VLMaps query post-processing: {args.variant}.')

    # ---- rates per condition --------------------------------------------
    for metric in METRICS:
        md.append(f'\n## {METRIC_MD[metric]}, % [IC Wilson 95 %]\n')
        md.append('| Condición | n | ' + ' | '.join(labels) + ' |')
        md.append('|---|---|' + '---|' * len(labels))
        tex.append('')
        tex.append('\\begin{table}[t]\n\\centering\\small')
        tex.append(f'\\caption{{{METRIC_TEX[metric]} rate (\\%) per '
                   'condition, with Wilson 95\\% intervals. '
                   f'{len(keys)} paired episodes.}}')
        tex.append(f'\\label{{tab:{metric}}}')
        tex.append('\\begin{tabular}{l r ' + 'c ' * len(labels) + '}')
        tex.append('\\toprule')
        tex.append('Condition & $n$ & ' + ' & '.join(
            tex_esc(m) for m in labels) + ' \\\\')
        tex.append('\\midrule')
        for g, ks in groups:
            n = len(ks)
            ks_ = [sum(res[m][k][metric] for k in ks) for m in labels]
            md.append(f'| {g} | {n} | ' + ' | '.join(
                pct_md(k, n) for k in ks_) + ' |')
            tex.append(f'{g} & {n} & ' + ' & '.join(
                pct_tex(k, n) for k in ks_) + ' \\\\')
            if g == 'Global':
                tex.append('\\midrule')
        tex.append('\\bottomrule\n\\end{tabular}\n\\end{table}')

    # ---- McNemar ----------------------------------------------------------
    for metric in METRICS:
        md.append(f'\n## McNemar exacta pareada: {METRIC_MD[metric]}\n')
        md.append('Celdas: episodios en que solo acierta el primero / solo '
                  'el segundo; p.\n')
        md.append('| Par | ' + ' | '.join(g for g, _ in groups) + ' |')
        md.append('|---|' + '---|' * len(groups))
        tex.append('')
        tex.append('\\begin{table}[t]\n\\centering\\scriptsize')
        tex.append(f'\\caption{{Exact paired McNemar test, '
                   f'{METRIC_TEX[metric].lower()}: discordant episodes '
                   '(only first / only second) and two-sided $p$.}')
        tex.append(f'\\label{{tab:mcnemar_{metric}}}')
        tex.append('\\begin{tabular}{l ' + 'c ' * len(groups) + '}')
        tex.append('\\toprule')
        tex.append('Pair & ' + ' & '.join(g for g, _ in groups) + ' \\\\')
        tex.append('\\midrule')
        for a, b in pairs:
            cells_md, cells_tex = [], []
            for g, ks in groups:
                oa = sum(res[a][k][metric] and not res[b][k][metric]
                         for k in ks)
                ob = sum(res[b][k][metric] and not res[a][k][metric]
                         for k in ks)
                p = cmp.mcnemar_exact(oa, ob)
                cells_md.append(f'{oa}/{ob}; {p_fmt(p)}')
                cells_tex.append(f'{oa}/{ob}; {p_fmt(p, tex=True)}')
            md.append(f'| {a} vs {b} | ' + ' | '.join(cells_md) + ' |')
            tex.append(f'{tex_esc(a)} vs {tex_esc(b)} & '
                       + ' & '.join(cells_tex) + ' \\\\')
        tex.append('\\bottomrule\n\\end{tabular}\n\\end{table}')

    # ---- final distance to bbox -----------------------------------------
    md.append('\n## Distancia final del robot al bbox del GT (m)\n')
    md.append('Mediana [P25; P75] sobre los episodios que navegaron '
              '(navigation_status ≠ NO_DETECTION), y entre paréntesis '
              'cuántos quedaron a ≤ 1,0 m del bbox / episodios que '
              'navegaron.\n')
    md.append('| Condición | ' + ' | '.join(labels) + ' |')
    md.append('|---|' + '---|' * len(labels))
    tex.append('')
    tex.append('\\begin{table}[t]\n\\centering\\scriptsize')
    tex.append('\\caption{Final 2D distance of the robot to the ground-truth '
               'bounding box (m): median [P25, P75] over episodes that '
               'navigated, and episodes ending within 1.0\\,m / episodes '
               'that navigated.}')
    tex.append('\\label{tab:final_distance}')
    tex.append('\\begin{tabular}{l ' + 'c ' * len(labels) + '}')
    tex.append('\\toprule')
    tex.append('Condition & ' + ' & '.join(tex_esc(m) for m in labels)
               + ' \\\\')
    tex.append('\\midrule')

    def quart(v):
        if len(v) < 2:
            return (v[0], v[0], v[0]) if v else (None, None, None)
        q = statistics.quantiles(v, n=4, method='inclusive')
        return statistics.median(v), q[0], q[2]

    for g, ks in groups:
        cm, ct = [], []
        for m in labels:
            v = [dist[m][k] for k in ks if dist[m][k] is not None]
            med, q1, q3 = quart(v)
            near = sum(d <= 1.0 for d in v)
            if med is None:
                cm.append(f'– (0/0)')
                ct.append('-- (0/0)')
            else:
                cm.append(f'{num(med, 2)} [{num(q1, 2)}; {num(q3, 2)}] '
                          f'({near}/{len(v)})')
                ct.append(f'{num_tex(med, 2)} [{num_tex(q1, 2)}, '
                          f'{num_tex(q3, 2)}] ({near}/{len(v)})')
        md.append(f'| {g} | ' + ' | '.join(cm) + ' |')
        tex.append(f'{g} & ' + ' & '.join(ct) + ' \\\\')
        if g == 'Global':
            tex.append('\\midrule')
    tex.append('\\bottomrule\n\\end{tabular}\n\\end{table}')

    # ---- costs ------------------------------------------------------------
    s24 = read_cost(EV / 'vlmaps_results' / 'compute_metrics.csv')
    dense = read_cost(EV / 'vlmaps_results_dense' / 'compute_metrics.csv')
    if args.variant != 'merge2m':
        # capture/build (and CLIPSeg) from merge2m; localize_* and
        # eval_vlmaps_* from the variant (its own steps)
        for table, name in ((s24, f'vlmaps_results_{args.variant}'),
                            (dense, f'vlmaps_results_{args.variant}_dense')):
            cpath = EV / name / 'compute_metrics.csv'
            var = read_cost(cpath) if cpath.exists() else {}
            for scene, row in table.items():
                for k in list(row):
                    # query peak VRAM/RAM per process was only sampled in
                    # merge2m; map + CLIP loading is identical, so it stays
                    if 'vlmaps_query_' in k:
                        continue
                    if k.startswith(('localize_', 'eval_vlmaps_')):
                        row[k] = var.get(scene, {}).get(k, '')
    MiB = 1024.0
    rows = [
        # (section, md label, tex label, source, key, scale, nd, unit)
        ('Mapeo offline (por escena)', 'Captura (paso completo)',
         'Capture (full step)', 'map', 'capture.capture_step_wall_s', 60, 1,
         'min'),
        ('', 'Build del mapa', 'Map build', 'map', 'build.build_wall_s', 60,
         1, 'min'),
        ('', 'Dataset en disco', 'Dataset size', 'map',
         'capture.dataset_size_bytes', 1e9, 2, 'GB'),
        ('', 'Mapa en disco', 'Map size', 'map', 'build.map_size_bytes', 1e9,
         2, 'GB'),
        ('', 'VRAM pico del build (proceso)', 'Build peak VRAM (process)',
         'map', 'build.vlmaps_build_vram_peak_mib', MiB, 1, 'GiB'),
        ('', 'RAM pico del build', 'Build peak RAM', 'map',
         'build.vlmaps_build_rss_peak_mib', MiB, 1, 'GiB'),
        ('Consulta / percepción', 'Consulta VLMaps (carga + CLIP + índice '
         '+ clustering)', 'VLMaps query (load + CLIP + index + clustering)',
         'map', 'localize_A.query_total_s', 1, 1, 's'),
        ('', 'VRAM pico de la consulta', 'Query peak VRAM', 'map',
         'localize_A.vlmaps_query_vram_peak_mib', MiB, 2, 'GiB'),
        ('', 'RAM pico de la consulta', 'Query peak RAM', 'map',
         'localize_A.vlmaps_query_rss_peak_mib', MiB, 2, 'GiB'),
        ('', 'Latencia CLIPSeg /rgb→máscara, mediana', 'CLIPSeg latency, '
         'median', 'clip', 'eval_clipseg.clipseg_latency_median_ms', 1, 0,
         'ms'),
        ('', 'Latencia CLIPSeg, p95', 'CLIPSeg latency, p95', 'clip',
         'eval_clipseg.clipseg_latency_p95_ms', 1, 0, 'ms'),
        ('', 'Tasa de máscaras CLIPSeg', 'CLIPSeg mask rate', 'clip',
         'eval_clipseg.clipseg_mask_rate_hz', 1, 2, 'Hz'),
        ('', 'VRAM pico de clipseg_node', 'clipseg\\_node peak VRAM', 'clip',
         'eval_clipseg.clipseg_node_vram_peak_mib', MiB, 2, 'GiB'),
        ('', 'RAM pico de clipseg_node', 'clipseg\\_node peak RAM', 'clip',
         'eval_clipseg.clipseg_node_rss_peak_mib', MiB, 2, 'GiB'),
        ('', 'RAM pico del provider VLMaps', 'VLMaps goal provider peak RAM',
         'map', 'eval_vlmaps_A.vlmaps_provider_rss_peak_mib', MiB, 2, 'GiB'),
        ('Evaluación (4 episodios)', 'Tiempo de pared del paso eval',
         'Evaluation step wall time', 'eval', None, 60, 1, 'min'),
    ]

    def stats(rows_, key, scale):
        v = col(rows_, key, scale)
        return (statistics.mean(v), max(v), len(v)) if v else None

    def cell(src, key, scale, method, nd, tex=False):
        if src == 'clip':
            st = stats(s24, key, scale) if method == 'CLIPSeg' else None
        elif src == 'map':
            st = None if method == 'CLIPSeg' else stats(
                s24 if method == 'S24' else dense, key, scale)
        else:
            k = ('eval_clipseg.eval_wall_s' if method == 'CLIPSeg'
                 else 'eval_vlmaps_A.eval_wall_s')
            st = stats(dense if method == 'Dense' else s24, k, scale)
        if st is None:
            return '--' if tex else '–'
        mean, mx, n = st
        f = num_tex if tex else num
        return f'{f(mean, nd)} ({f(mx, nd)})'

    cmeth = ['CLIPSeg', 'S24', 'Dense']
    md.append('\n## Costo computacional (RTX 3090, 31 GB de RAM)\n')
    md.append('Media por escena sobre las escenas medidas (máximo entre '
              'paréntesis). Picos medidos a 1 Hz por proceso. VLMaps: la '
              'consulta y la VRAM/RAM de la consulta son del protocolo A '
              '(B es igual).'
              + (' Captura y build se comparten con merge2m; la VRAM/RAM '
                 'pico de la consulta se midió por proceso solo en merge2m '
                 '(misma carga del mapa y de CLIP).'
                 if args.variant != 'merge2m' else '') + '\n')
    md.append('| Bloque | Medida | Unidad | CLIPSeg | VLMaps-S24 | '
              'VLMaps-Dense |')
    md.append('|---|---|---|---|---|---|')
    tex.append('')
    tex.append('\\begin{table}[t]\n\\centering\\scriptsize')
    tex.append('\\caption{Computational cost per scene: mean (max) over '
               'scenes. Peaks sampled at 1\\,Hz per process on one RTX '
               '3090.}')
    tex.append('\\label{tab:cost}')
    tex.append('\\begin{tabular}{l l c c c}')
    tex.append('\\toprule')
    tex.append('Measure & Unit & CLIPSeg & VLMaps-S24 & VLMaps-Dense \\\\')
    tex.append('\\midrule')
    csv_rows = []
    for sec, lmd, ltex, src, key, scale, nd, unit in rows:
        cm = [cell(src, key, scale, m, nd) for m in cmeth]
        ct = [cell(src, key, scale, m, nd, tex=True) for m in cmeth]
        md.append(f'| {sec} | {lmd} | {unit} | ' + ' | '.join(cm) + ' |')
        if sec and len(tex) and not tex[-1].endswith('\\midrule'):
            tex.append('\\midrule')
        tex.append(f'{ltex} & {unit} & ' + ' & '.join(ct) + ' \\\\')
        csv_rows.append([lmd, unit] + cm)

    # totals over the scenes
    def total_h(rows_, keys_):
        return sum(sum(col(rows_, k, 3600)) for k in keys_)

    tot = {
        'CLIPSeg': (total_h(s24, ['eval_clipseg.eval_wall_s']), 0.0),
        'S24': (total_h(s24, ['capture.capture_step_wall_s',
                              'build.build_wall_s',
                              'localize_A.localize_wall_s',
                              'localize_B.localize_wall_s',
                              'eval_vlmaps_A.eval_wall_s',
                              'eval_vlmaps_B.eval_wall_s']),
                sum(col(s24, 'capture.dataset_size_bytes', 1e9))
                + sum(col(s24, 'build.map_size_bytes', 1e9))),
        'Dense': (total_h(dense, ['capture.capture_step_wall_s',
                                  'build.build_wall_s',
                                  'localize_A.localize_wall_s',
                                  'localize_B.localize_wall_s',
                                  'eval_vlmaps_A.eval_wall_s',
                                  'eval_vlmaps_B.eval_wall_s']),
                  sum(col(dense, 'capture.dataset_size_bytes', 1e9))
                  + sum(col(dense, 'build.map_size_bytes', 1e9))),
    }
    nsc = {'CLIPSeg': len(col(s24, 'eval_clipseg.eval_wall_s')),
           'S24': len(col(s24, 'build.build_wall_s')),
           'Dense': len(col(dense, 'build.build_wall_s'))}
    md.append('| Total | Tiempo de máquina, todas las escenas (incluye eval '
              'A y B) | h | ' + ' | '.join(
                  f'{num(tot[m][0])} ({nsc[m]} esc.)' for m in cmeth) + ' |')
    md.append('| | Disco (datasets + mapas) | GB | ' + ' | '.join(
        num(tot[m][1]) for m in cmeth) + ' |')
    tex.append('\\midrule')
    tex.append('Total machine time (all scenes, incl.\\ evaluation) & h & '
               + ' & '.join(f'{num_tex(tot[m][0])} ({nsc[m]})'
                            for m in cmeth) + ' \\\\')
    tex.append('Disk (datasets + maps) & GB & ' + ' & '.join(
        num_tex(tot[m][1]) for m in cmeth) + ' \\\\')
    tex.append('\\bottomrule\n\\end{tabular}\n\\end{table}')
    if args.with_fov:
        fcost = read_cost(EV / 'vlmaps_results_fov_dense'
                          / 'compute_metrics.csv')
        fq = stats(fcost, 'localize_A.query_total_s', 1)
        dq = stats(dense, 'localize_A.query_total_s', 1)
        md.append(
            f'\nVLMaps-Dense-FOV usa el mapa de VLMaps-Dense (mismos costos '
            f'de captura, build y disco). Su consulta tarda {num(fq[0])} s '
            f'por escena (máx. {num(fq[1])}), frente a {num(dq[0])} s de '
            f'VLMaps-Dense, y necesita además una sesión de Isaac por escena '
            f'para guardar la profundidad de la primera imagen de cada '
            f'episodio (unos 1,3 min por escena: 1 h 04 min para 49 '
            f'escenas).')
        tex.append(f'% VLMaps-Dense-FOV: same map as VLMaps-Dense; query '
                   f'{num_tex(fq[0])} s mean ({num_tex(fq[1])} max) vs '
                   f'{num_tex(dq[0])} s, plus one Isaac session per scene to '
                   f'record the first-frame depth (about 1.3 min per scene).')

    # ---- reproducibility: author vs rerun -------------------------------
    author = cmp.load(AUTHOR_CSV)
    rk = sorted(set(author) & set(data['CLIPSeg']))
    md.append(f'\n## Reproducibilidad de CLIPSeg: corrida del autor frente '
              f'al rerun ({len(rk)} episodios)\n')
    md.append('| Métrica | Autor | Rerun | solo autor / solo rerun | p |')
    md.append('|---|---|---|---|---|')
    for metric in METRICS:
        a = {k: cmp.outcomes(author[k])[metric] for k in rk}
        b = {k: cmp.outcomes(data['CLIPSeg'][k])[metric] for k in rk}
        oa = sum(a[k] and not b[k] for k in rk)
        ob = sum(b[k] and not a[k] for k in rk)
        md.append(f'| {METRIC_MD[metric]} | {pct_md(sum(a.values()), len(rk))}'
                  f' | {pct_md(sum(b.values()), len(rk))} | {oa}/{ob} | '
                  f'{p_fmt(cmp.mcnemar_exact(oa, ob))} |')

    (out / 'paper_tables.md').write_text('\n'.join(md) + '\n',
                                         encoding='utf-8')
    (out / 'paper_tables.tex').write_text('\n'.join(tex) + '\n',
                                          encoding='utf-8')
    with open(out / 'cost_table.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['measure', 'unit', 'CLIPSeg', 'VLMaps-S24',
                    'VLMaps-Dense'])
        w.writerows(csv_rows)
    with open(out / 'paired_episodes.csv', 'w', newline='',
              encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['object', 'condition', 'position_id'] + [
            f'{m}_{x}' for m in labels
            for x in METRICS + ['final_dist_bbox_m']])
        for k in keys:
            row = list(k)
            for m in labels:
                row += [int(res[m][k][x]) for x in METRICS]
                d = dist[m][k]
                row.append('' if d is None else round(d, 3))
            w.writerow(row)
    print('\n'.join(md))
    print(f'\n{out}/paper_tables.md, paper_tables.tex, cost_table.csv, '
          'paired_episodes.csv')


if __name__ == '__main__':
    main()
