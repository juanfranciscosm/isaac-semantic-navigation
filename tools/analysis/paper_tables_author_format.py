#!/usr/bin/env python3
"""
Results tables in EXACTLY the format of Tables 6, 7 and 8 of the author's
paper, with our methods as extra columns (2026-12-04).

    python3 tools/analysis/paper_tables_author_format.py \
        --out-dir evaluation/paper_tables_author_format

Columns, in order:
  Paper              values published by the author (240 episodes),
                     hard-coded below as printed in the paper and checked
                     against an aggregation of the author's CSV
                     (evaluation/benchmark_clipseg_results/benchmark_clipseg_results.csv)
  CLIPSeg (rerun)    evaluation/clipseg_rerun_results/benchmark_clipseg_rerun_results.csv
  VLMaps-S24 A/B     evaluation/vlmaps_results_upstream_post/...
  VLMaps-Dense A/B   evaluation/vlmaps_results_upstream_post_dense/...
  VLMaps-Dense-FOV A/B evaluation/vlmaps_results_fov_dense/...
All of ours on 236 episodes (extinguisher_O20 has no scene USD).

Definitions (author's README, evaluation/benchmark_clipseg_results/README.md):
  detection          detection_success = 1
  semantic correct   detection AND target_correct = 1
  strict E2E         semantic correct AND goal_region_reached = 1
  3D error           mean localization_error_3d_center_m over semantically
                     correct detections
  failure type       failure_reason column of the runner CSV
Rounding: half up (as in the paper: 159/240 = 66.25 -> 66.3 %).

Outputs: author_format_tables.{md,tex,html} and author_check.txt. Does not
read or write any other paper_tables* folder.
"""

import argparse
import csv
import html
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

EV = Path.home() / 'indoor' / 'evaluation'
CONDITIONS = ['I0', 'I25', 'I50', 'O20', 'O50', 'O80']
AUTHOR_CSV = EV / 'benchmark_clipseg_results' / 'benchmark_clipseg_results.csv'

METHODS = [
    ('CLIPSeg (rerun)',
     EV / 'clipseg_rerun_results' / 'benchmark_clipseg_rerun_results.csv'),
    ('VLMaps-S24 A', EV / 'vlmaps_results_upstream_post'
     / 'benchmark_vlmaps_results_upstream_post_A.csv'),
    ('VLMaps-S24 B', EV / 'vlmaps_results_upstream_post'
     / 'benchmark_vlmaps_results_upstream_post_B.csv'),
    ('VLMaps-Dense A', EV / 'vlmaps_results_upstream_post_dense'
     / 'benchmark_vlmaps_results_upstream_post_dense_A.csv'),
    ('VLMaps-Dense B', EV / 'vlmaps_results_upstream_post_dense'
     / 'benchmark_vlmaps_results_upstream_post_dense_B.csv'),
    ('VLMaps-Dense-FOV A', EV / 'vlmaps_results_fov_dense'
     / 'benchmark_vlmaps_results_fov_dense_A.csv'),
    ('VLMaps-Dense-FOV B', EV / 'vlmaps_results_fov_dense'
     / 'benchmark_vlmaps_results_fov_dense_B.csv'),
]
PAPER = 'Paper'

# ---- values as printed in the author's paper (Tables 6-8) -----------------
PAPER_T6 = {'Episodes': '240',
            'Successful detections': '200 / 240 (83.3%)',
            'Semantically correct targets': '159 / 240 (66.3%)',
            'Strict E2E success': '128 / 240 (53.3%)'}
PAPER_T7 = {  # condition: (detection, semantic correct, E2E, 3D error)
    'I0': ('95.0%', '85.0%', '70.0%', '0.450 m'),
    'I25': ('95.0%', '87.5%', '72.5%', '0.438 m'),
    'I50': ('92.5%', '77.5%', '62.5%', '0.479 m'),
    'O20': ('90.0%', '77.5%', '60.0%', '0.444 m'),
    'O50': ('72.5%', '45.0%', '37.5%', '0.573 m'),
    'O80': ('55.0%', '25.0%', '17.5%', '0.713 m'),
}
PAPER_T8 = {'Wrong target instance': ('41', '36.6%'),
            'No detection': ('40', '35.7%'),
            'Outside goal region': ('28', '25.0%'),
            'Timeout': ('3', '2.7%')}

T6_ROWS = list(PAPER_T6)
T7_METRICS = ['Detection', 'Semantic correct', 'E2E', '3D error']
T8_ROWS = list(PAPER_T8)
FAILURE_CODE = {'Wrong target instance': 'WRONG_TARGET_INSTANCE',
                'No detection': 'NO_DETECTION',
                'Outside goal region': 'SUCCEEDED_OUTSIDE_GOAL_REGION',
                'Timeout': 'TIMEOUT'}

CAPTION = {
    '6': 'TABLE 6. Resultados por etapa del experimento.',
    '7': 'TABLE 7. Resultados por condición de evaluación.',
    '8': 'TABLE 8. Distribución de tipos de fallo.',
}

LEGEND = [
    ('Paper', 'valores publicados por el autor (CLIPSeg, 240 episodios).'),
    ('CLIPSeg (rerun)', 'el mismo sistema CLIPSeg repetido en nuestra '
     'máquina (Isaac Sim 5.1, mismos Nav2, prompts y runner).'),
    ('VLMaps-S24', 'mapa VLMaps construido con 24 imágenes RGB-D (poses '
     'fijas).'),
    ('VLMaps-Dense', 'mapa VLMaps construido con 696 imágenes (grilla de '
     '2 m × 6 orientaciones).'),
    ('VLMaps-Dense-FOV', 'mismo mapa Dense, pero en cada episodio solo '
     'cuentan los puntos del mapa visibles en la primera imagen de la cámara '
     '(la vista con la que empieza CLIPSeg).'),
    ('A / B', 'consulta de VLMaps: A = prompt exacto de CLIPSeg; B = nombre '
     'corto del objeto (igual a A en chair, cylindrical_container, '
     'electrical_panel, extinguisher y medical_bag).'),
]
N_NOTE = ('Nuestras columnas usan 236 episodios porque falta la escena '
          'extinguisher_O20 (O20 tiene 36).')
VLMAPS_NOTE = ('Todas las columnas VLMaps eligen el objetivo con el '
               'procedimiento del VLMaps publicado (instancia más cercana, '
               'sin fusionar instancias).')
ERR_NOTE = ('3D error: media de localization_error_3d_center_m sobre las '
            'detecciones semánticamente correctas; "–" si no hay ninguna.')


def r_half_up(x, nd):
    q = Decimal(1).scaleb(-nd)
    return Decimal(str(x)).quantize(q, rounding=ROUND_HALF_UP)


def pct(k, n):
    q = (Decimal(100 * k) / Decimal(n)).quantize(Decimal('0.1'),
                                                 rounding=ROUND_HALF_UP)
    return f'{q}%'


def load(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def flags(r):
    det = r['detection_success'] == '1'
    sem = det and r['target_correct'] == '1'
    e2e = sem and r['goal_region_reached'] == '1'
    return det, sem, e2e


def table6(rows):
    n = len(rows)
    fl = [flags(r) for r in rows]
    d, s, e = (sum(f[i] for f in fl) for i in range(3))
    return {'Episodes': str(n),
            'Successful detections': f'{d} / {n} ({pct(d, n)})',
            'Semantically correct targets': f'{s} / {n} ({pct(s, n)})',
            'Strict E2E success': f'{e} / {n} ({pct(e, n)})'}


def table7(rows):
    out = {}
    for c in CONDITIONS:
        rc = [r for r in rows if r['condition'] == c]
        n = len(rc)
        fl = [flags(r) for r in rc]
        errs = [float(r['localization_error_3d_center_m'])
                for r, f in zip(rc, fl)
                if f[1] and r['localization_error_3d_center_m'] != '']
        err = (f'{r_half_up(sum(errs) / len(errs), 3)} m' if errs else '–')
        out[c] = (pct(sum(f[0] for f in fl), n),
                  pct(sum(f[1] for f in fl), n),
                  pct(sum(f[2] for f in fl), n), err)
    return out


def table8(rows):
    fails = [r for r in rows if not flags(r)[2]]
    reasons = [r['failure_reason'] for r in fails]
    known = set(FAILURE_CODE.values())
    other = [x for x in reasons if x not in known]
    if other:
        raise SystemExit(f'Tipos de fallo fuera de la Tabla 8: {set(other)}')
    out = {}
    for row, code in FAILURE_CODE.items():
        k = reasons.count(code)
        out[row] = (str(k), pct(k, len(fails)) if fails else '–')
    return out, len(fails)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', required=True)
    args = ap.parse_args()
    out = Path(args.out_dir)
    if out.resolve() != (EV / 'paper_tables_author_format').resolve() and \
            out.resolve().name.startswith('paper_tables') and out.exists():
        raise SystemExit(f'No se escribe en una carpeta existente: {out}')
    out.mkdir(parents=True, exist_ok=True)

    # ---- check: author's CSV reproduces the paper -----------------------
    author = load(AUTHOR_CSV)
    a6, a7, (a8, a8f) = table6(author), table7(author), table8(author)
    check = [f'Agregado de {AUTHOR_CSV.relative_to(EV.parent)} '
             f'({len(author)} episodios) frente a los valores del paper:']
    diffs = 0
    for k, v in PAPER_T6.items():
        ok = a6[k] == v
        diffs += not ok
        check.append(f'  T6 {k}: paper {v} | CSV {a6[k]} '
                     f'{"OK" if ok else "DIFERENTE"}')
    for c, vals in PAPER_T7.items():
        for m, pv, cv in zip(T7_METRICS, vals, a7[c]):
            ok = pv == cv
            diffs += not ok
            check.append(f'  T7 {c} {m}: paper {pv} | CSV {cv} '
                         f'{"OK" if ok else "DIFERENTE"}')
    for k, (pe, pp) in PAPER_T8.items():
        ok = a8[k] == (pe, pp)
        diffs += not ok
        check.append(f'  T8 {k}: paper {pe} ({pp}) | CSV {a8[k][0]} '
                     f'({a8[k][1]}) {"OK" if ok else "DIFERENTE"}')
    check.append(f'Fallos totales en el CSV del autor: {a8f}.')
    check.append(f'Diferencias: {diffs}.')

    # ---- our methods ------------------------------------------------------
    labels = [PAPER] + [m for m, _ in METHODS]
    t6 = {PAPER: PAPER_T6}
    t7 = {PAPER: PAPER_T7}
    t8 = {PAPER: {k: v for k, v in PAPER_T8.items()}}
    nfail = {PAPER: 112}
    ncond = {}
    for label, path in METHODS:
        rows = load(path)
        if len(rows) != 236:
            raise SystemExit(f'{path}: {len(rows)} episodios, se esperaban 236')
        t6[label] = table6(rows)
        t7[label] = table7(rows)
        t8[label], nfail[label] = table8(rows)
        ncond[label] = {c: sum(r['condition'] == c for r in rows)
                        for c in CONDITIONS}
    for label in ncond:
        assert ncond[label] == ncond[METHODS[0][0]]

    fail_note = ('Fallos totales (episodios sin éxito E2E), base del '
                 'porcentaje: ' + ', '.join(f'{m} {nfail[m]}' for m in labels)
                 + '.')

    # tables as (id, caption, header, rows, notes)
    tables = []
    tables.append(('6', CAPTION['6'], ['Stage'] + labels,
                   [[k] + [t6[m][k] for m in labels] for k in T6_ROWS],
                   [N_NOTE, VLMAPS_NOTE]))
    for i, metric in enumerate(T7_METRICS):
        sub = 'abcd'[i]
        cap = CAPTION['7'].replace('TABLE 7.', f'TABLE 7{sub}.')
        cap = cap.rstrip('.') + f': {metric}.'
        notes = [N_NOTE, VLMAPS_NOTE]
        if metric == '3D error':
            notes.insert(0, ERR_NOTE)
        tables.append((f'7{sub}', cap, ['Condition'] + labels,
                       [[c] + [t7[m][c][i] for m in labels]
                        for c in CONDITIONS], notes))
    tables.append(('8', CAPTION['8'],
                   ['Failure type'] + [f'{m}: Episodes (%)' for m in labels],
                   [[k] + [f'{t8[m][k][0]} ({t8[m][k][1]})' for m in labels]
                    for k in T8_ROWS],
                   [fail_note, N_NOTE, VLMAPS_NOTE]))

    write_md(out / 'author_format_tables.md', tables, labels)
    write_tex(out / 'author_format_tables.tex', tables, labels)
    write_html(out / 'author_format_tables.html', tables, labels)
    (out / 'author_check.txt').write_text('\n'.join(check) + '\n',
                                          encoding='utf-8')
    print('\n'.join(check))
    print(f'\n{out}/author_format_tables.{{md,tex,html}}, author_check.txt')
    return 1 if diffs else 0


def legend_lines():
    return [f'{k}: {v}' for k, v in LEGEND]


def write_md(path, tables, labels):
    md = ['# Tablas 6–8 en el formato del paper, con nuestras columnas', '']
    md.append('Generado por `tools/analysis/paper_tables_author_format.py`.')
    for tid, cap, header, rows, notes in tables:
        md += ['', f'## {cap}', '']
        md.append('| ' + ' | '.join(header) + ' |')
        md.append('|---|' + '---:|' * (len(header) - 1))
        for r in rows:
            md.append('| ' + ' | '.join(r) + ' |')
        md.append('')
        for n in notes:
            md.append(f'*{n}*  ')
        md.append('*Columnas: ' + ' '.join(
            f'**{k}**: {v}' for k, v in LEGEND) + '*')
    path.write_text('\n'.join(md) + '\n', encoding='utf-8')


def tex_esc(s):
    return (s.replace('\\', '\\textbackslash{}').replace('%', '\\%')
            .replace('_', '\\_').replace('&', '\\&').replace('–', '--')
            .replace('×', '$\\times$'))


def write_tex(path, tables, labels):
    tex = ['% Generated by tools/analysis/paper_tables_author_format.py.',
           '% Requires \\usepackage{booktabs} and \\usepackage{graphicx}.']
    for tid, cap, header, rows, notes in tables:
        ncol = len(header)
        if tid == '8':
            head = ['Failure type'] + [
                f'\\shortstack{{{tex_esc(m)}\\\\Episodes (\\%)}}'
                for m in labels]
        else:
            head = [tex_esc(h) for h in header]
        tex += ['', '\\begin{table*}[t]', '\\centering',
                f'\\caption{{{tex_esc(cap)}}}', f'\\label{{tab:author_{tid}}}',
                '\\resizebox{\\textwidth}{!}{%',
                '\\begin{tabular}{l' + 'r' * (ncol - 1) + '}', '\\toprule',
                ' & '.join(head) + ' \\\\', '\\midrule']
        for r in rows:
            tex.append(' & '.join(tex_esc(x) for x in r) + ' \\\\')
        tex += ['\\bottomrule', '\\end{tabular}}', '',
                '\\vspace{2pt}',
                '\\parbox{\\textwidth}{\\footnotesize '
                + ' '.join(tex_esc(n) for n in notes) + ' '
                + ' '.join(f'\\textit{{{tex_esc(k)}}}: {tex_esc(v)}'
                           for k, v in LEGEND) + '}',
                '\\end{table*}']
    path.write_text('\n'.join(tex) + '\n', encoding='utf-8')


CSS = """
:root{--bg:#fff;--fg:#1d2433;--muted:#5b6475;--line:#d9dde5;--head:#f3f5f9;
--paper:#fbf6e9;--paper-line:#e8d9ae;--zebra:#fafbfd}
@media (prefers-color-scheme:dark){:root{--bg:#14171d;--fg:#e6e9ef;--muted:#a1a8b6;
--line:#323844;--head:#1d212a;--paper:#2a2619;--paper-line:#5a4f2c;--zebra:#181b22}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);
font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
main{max-width:1600px;margin:0 auto;padding:32px 16px 64px}
h1{font-size:1.45rem;margin:0 0 6px}
.lead{color:var(--muted);margin:0 0 28px;max-width:1100px}
section{margin:0 0 40px}
h2{font-size:1.02rem;font-weight:600;margin:0 0 10px}
.wrap{overflow-x:auto;border:1px solid var(--line);border-radius:8px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:.84rem}
th,td{padding:6px 9px;border-bottom:1px solid var(--line);white-space:nowrap}
th{white-space:normal;min-width:5.5em}
th{background:var(--head);font-weight:600;text-align:right;vertical-align:bottom}
th:first-child,td:first-child{text-align:left;position:sticky;left:0;background:var(--bg)}
th:first-child{background:var(--head)}
td{text-align:right}
tbody tr:nth-child(even) td{background:var(--zebra)}
tbody tr:nth-child(even) td:first-child{background:var(--zebra)}
tbody tr:last-child td{border-bottom:0}
.paper{background:var(--paper)!important;border-left:1px solid var(--paper-line);
border-right:1px solid var(--paper-line)}
.notes{color:var(--muted);font-size:.84rem;margin:8px 2px 0;max-width:1100px}
.notes p{margin:2px 0}
dl.legend{display:grid;grid-template-columns:max-content 1fr;gap:4px 14px;
font-size:.9rem;margin:0;padding:14px 16px;border:1px solid var(--line);border-radius:8px;max-width:1100px}
dl.legend dt{font-weight:600}
dl.legend dd{margin:0;color:var(--muted)}
@page{size:landscape;margin:12mm}
@media print{body{font-size:10px}main{max-width:none;padding:0}
.wrap{border:0;overflow:visible}section{break-inside:avoid}}
"""


def write_html(path, tables, labels):
    e = html.escape
    paper_col = 1   # index of the Paper column in every table
    h = ['<!DOCTYPE html>', '<html lang="es">', '<head>',
         '<meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width, initial-scale=1">',
         '<title>Tablas 6–8 con VLMaps</title>',
         f'<style>{CSS}</style>', '</head>', '<body>', '<main>',
         '<h1>Tablas 6–8 del paper, con nuestras columnas</h1>',
         '<p class="lead">La primera columna de resultados (fondo claro) '
         'reproduce los valores publicados en el paper. Las demás son '
         'nuestras corridas, sobre los mismos episodios y criterios.</p>',
         '<section><h2>Columnas</h2><dl class="legend">']
    for k, v in LEGEND:
        h.append(f'<dt>{e(k)}</dt><dd>{e(v)}</dd>')
    h.append('</dl><div class="notes"><p>' + e(N_NOTE) + '</p><p>'
             + e(VLMAPS_NOTE) + '</p></div></section>')
    for tid, cap, header, rows, notes in tables:
        h.append(f'<section id="t{tid}"><h2>{e(cap)}</h2><div class="wrap">'
                 '<table><thead><tr>')
        for i, c in enumerate(header):
            cls = ' class="paper"' if i == paper_col else ''
            if tid == '8' and i:
                c = c.replace(': Episodes (%)', '')
                h.append(f'<th{cls}>{e(c)}<br><small>Episodes (%)</small></th>')
            else:
                h.append(f'<th{cls}>{e(c)}</th>')
        h.append('</tr></thead><tbody>')
        paper_td = '<td class="paper">'
        for r in rows:
            h.append('<tr>' + ''.join(
                (paper_td if i == paper_col else '<td>') + e(x) + '</td>'
                for i, x in enumerate(r)) + '</tr>')
        h.append('</tbody></table></div><div class="notes">'
                 + ''.join(f'<p>{e(n)}</p>' for n in notes) + '</div></section>')
    h += ['</main>', '</body>', '</html>']
    path.write_text('\n'.join(h) + '\n', encoding='utf-8')


if __name__ == '__main__':
    sys.exit(main())
