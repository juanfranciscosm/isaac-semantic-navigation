#!/usr/bin/env python3
"""
DRAFT tables (BORRADOR) in the author's format (Tables 6, 7, 8 + costs)
for the options the author is choosing between for the scenes whose
occluder does not match their condition (2026-12-10):

  option2  "seguir como está": the 240 episodes of every method, with the
           final versions of the runs and extinguisher_O20 as delivered by
           the author (run tag o20_as_provided);
  option3  "excluir": the same, without the 5 object x condition cells
           whose occluder breaks the rule of tools/orchestrator/occfix.py,
           in every method (220 episodes). extinguisher_O20 as delivered
           follows the rule (a correct O20 box, 0.185 m) and stays.

Final version of each method (per scene, see sources.csv):
  CLIPSeg   night 1 (threshold 0.50, evaluation/clipseg_final_results/),
            extinguisher_O20 from evaluation/clipseg_o20_as_provided_results/
  VLMaps    the earlier upstream_post / fov runs (aggregated CSVs used by
            the previous tables), with electrical_panel_I25 and
            cargo_vehicle_I50 replaced by the lightfix runs and
            extinguisher_O20 from the o20_as_provided runs; protocol B
            reuses A for same_as_a objects (as the aggregated B files).

Nothing here is definitive: every output is marked BORRADOR and goes to a
new folder (refuses to write into an existing one).

    python3 tools/analysis/draft_tables.py --option option3 \
        --out-dir evaluation/drafts/BORRADOR_opcion3_excluye_5_celdas
"""

import argparse
import csv
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'orchestrator'))

import paper_tables_author_format as ptaf  # noqa: E402

EV = HERE.parents[1] / 'evaluation'
CONDS = ['I0', 'I25', 'I50', 'O20', 'O50', 'O80']
OBJECTS = ['boxes', 'cargo_vehicle', 'chair', 'computer',
           'cylindrical_container', 'door', 'drinks_machine',
           'electrical_panel', 'extinguisher', 'medical_bag']
LIGHTFIX = ['electrical_panel_I25', 'cargo_vehicle_I50']
O20 = 'extinguisher_O20'
# cells whose occluder breaks the rule (extinguisher_O20 as delivered is a
# correct O20; the extinguisher_O50 snapshot carries the O20 box)
INCONSISTENT = ['extinguisher_O50',
                'cylindrical_container_O50', 'cylindrical_container_O80',
                'electrical_panel_O50', 'electrical_panel_O80']
RUNNER = re.compile(r'_\d{8}_\d{6}\.csv$')
# (label, results dir stem, aggregated csv name stem, protocol)
VLMAPS = [
    ('VLMaps-S24 A', 'vlmaps_results_upstream_post',
     'benchmark_vlmaps_results_upstream_post', 'A'),
    ('VLMaps-S24 B', 'vlmaps_results_upstream_post',
     'benchmark_vlmaps_results_upstream_post', 'B'),
    ('VLMaps-Dense A', 'vlmaps_results_upstream_post_dense',
     'benchmark_vlmaps_results_upstream_post_dense', 'A'),
    ('VLMaps-Dense B', 'vlmaps_results_upstream_post_dense',
     'benchmark_vlmaps_results_upstream_post_dense', 'B'),
    ('VLMaps-Dense-FOV A', 'vlmaps_results_fov_dense',
     'benchmark_vlmaps_results_fov_dense', 'A'),
    ('VLMaps-Dense-FOV B', 'vlmaps_results_fov_dense',
     'benchmark_vlmaps_results_fov_dense', 'B'),
]
CLIPSEG = 'CLIPSeg (final)'


def load(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def newest_runner(d):
    files = sorted(p for p in Path(d).glob('*.csv') if RUNNER.search(p.name))
    if not files:
        raise SystemExit(f'sin CSV del runner en {d}')
    return files[-1]


def same_as_a():
    cfg = yaml.safe_load(open(EV / 'config' / 'vlmaps_protocols.yaml',
                              encoding='utf-8'))
    return {o: bool(v['same_as_a'])
            for o, v in cfg['protocols']['B']['queries'].items()}


def method_rows(label, cells):
    """[(row, source_run, source_csv)] for every (obj, cond) cell."""
    out = []
    saa = same_as_a()
    if label == CLIPSEG:
        for obj, cond in cells:
            scene = f'{obj}_{cond}'
            if scene == O20:
                run, d = 'o20_as_provided', (EV / 'clipseg_o20_as_provided_'
                                             'results' / obj / cond / 'csv')
            else:
                run, d = 'noche1 (final, umbral 0.50)', (
                    EV / 'clipseg_final_results' / obj / cond / 'csv')
            p = newest_runner(d)
            out += [(r, run, p) for r in load(p)]
        return out
    stem, agg, proto = next((s, a, p) for lab, s, a, p in VLMAPS
                            if lab == label)
    agg_path = EV / stem / f'{agg}_{proto}.csv'
    agg_rows = load(agg_path)
    for obj, cond in cells:
        scene = f'{obj}_{cond}'
        tag = 'lightfix' if scene in LIGHTFIX else \
            'o20_as_provided' if scene == O20 else None
        if tag is None:
            rows = [r for r in agg_rows
                    if r['object'] == obj and r['condition'] == cond]
            out += [(r, 'anterior (tablas previas)', agg_path) for r in rows]
            continue
        p_used = 'A' if (proto == 'B' and saa.get(obj)) else proto
        d = EV / f'{stem}_{tag}' / p_used / obj / cond / 'csv'
        p = newest_runner(d)
        run = tag + (' (B = A, same_as_a)' if p_used != proto else '')
        out += [(r, run, p) for r in load(p)]
    return out


def check(label, rows, cells):
    ids = [r['episode_id'] for r, _, _ in rows]
    if len(ids) != len(set(ids)):
        raise SystemExit(f'{label}: episodios duplicados')
    if len(rows) != 4 * len(cells):
        raise SystemExit(f'{label}: {len(rows)} episodios, se esperaban '
                         f'{4 * len(cells)}')
    for obj, cond in cells:
        k = sum(r['object'] == obj and r['condition'] == cond
                for r, _, _ in rows)
        if k != 4:
            raise SystemExit(f'{label}: {obj}_{cond} tiene {k} episodios')


def cost_section():
    md = (EV / 'paper_tables_upstream_post' / 'paper_tables.md').read_text(
        encoding='utf-8').splitlines()
    i = next(k for k, line in enumerate(md)
             if line.startswith('## Costo computacional'))
    j = next((k for k in range(i + 1, len(md)) if md[k].startswith('## ')),
             len(md))
    res = EV / 'automation' / 'final' / 'resources_bench' / 'summary.csv'
    lines = ['# BORRADOR: costos', '',
             'Los costos no dependen de qué episodios entran en las tablas: '
             'son los mismos en las dos opciones.', '',
             '## Costos por escena y método (copiados sin cambios de '
             '`evaluation/paper_tables_upstream_post/paper_tables.md`)', '']
    lines += md[i + 1:j]
    lines += ['', '## Mediciones de recursos controladas (noche 1, fase c)',
              '', f'Fuente: `{res.relative_to(EV.parent)}` '
              '(una escena, calentamiento y 5 repeticiones).', '',
              '| Métrica | Valor | Unidad | n | Notas |',
              '|---|---:|---|---:|---|']
    for r in load(res):
        lines.append(f'| {r["metric"]} | {r["value"]} | {r["unit"]} | '
                     f'{r["n"]} | {r["notes"]} |')
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--option', required=True, choices=['option2', 'option3'])
    ap.add_argument('--out-dir', required=True)
    args = ap.parse_args()
    out = Path(args.out_dir)
    if out.exists():
        raise SystemExit(f'{out} ya existe; no se sobrescribe')
    excluded = INCONSISTENT if args.option == 'option3' else []
    cells = [(o, c) for o in OBJECTS for c in CONDS
             if f'{o}_{c}' not in excluded]
    n_ep = 4 * len(cells)
    labels_ours = [CLIPSEG] + [m[0] for m in VLMAPS]
    data = {}
    for label in labels_ours:
        rows = method_rows(label, cells)
        check(label, rows, cells)
        data[label] = rows
    out.mkdir(parents=True)
    (out / 'episodes').mkdir()

    # ---- provenance --------------------------------------------------
    src_rows = []
    for label in labels_ours:
        seen = {}
        for r, run, p in data[label]:
            seen.setdefault((r['object'], r['condition']), (run, p))
        for (o, c), (run, p) in sorted(seen.items()):
            src_rows.append({'method': label, 'scene': f'{o}_{c}',
                             'run': run,
                             'csv': str(Path(p).relative_to(EV.parent))})
    with open(out / 'sources.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['method', 'scene', 'run', 'csv'])
        w.writeheader()
        w.writerows(src_rows)
    for label in labels_ours:
        name = label.replace(' ', '_').replace('(', '').replace(')', '')
        cols = list(data[label][0][0].keys())
        with open(out / 'episodes' / f'{name}.csv', 'w', newline='',
                  encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=cols + ['source_run',
                                                     'source_csv'],
                               extrasaction='ignore')
            w.writeheader()
            for r, run, p in data[label]:
                w.writerow({**r, 'source_run': run,
                            'source_csv': str(Path(p).relative_to(
                                EV.parent))})

    # ---- tables 6-8 (functions of paper_tables_author_format) ---------
    rows_of = {label: [r for r, _, _ in data[label]] for label in labels_ours}
    labels = [ptaf.PAPER]
    t6, t7 = {ptaf.PAPER: ptaf.PAPER_T6}, {ptaf.PAPER: ptaf.PAPER_T7}
    t8, nfail = {ptaf.PAPER: dict(ptaf.PAPER_T8)}, {ptaf.PAPER: 112}
    if excluded:
        sub = 'Paper (CSV del autor, mismas celdas)'
        author = [r for r in ptaf.load(ptaf.AUTHOR_CSV)
                  if f'{r["object"]}_{r["condition"]}' not in excluded]
        assert len(author) == n_ep, len(author)
        labels.append(sub)
        rows_of[sub] = author
    labels += labels_ours
    for label in labels[1:]:
        t6[label] = ptaf.table6(rows_of[label])
        t7[label] = ptaf.table7(rows_of[label])
        t8[label], nfail[label] = ptaf.table8(rows_of[label])

    if excluded:
        n_note = (f'BORRADOR, opción 3 (excluir): {n_ep} episodios por '
                  f'método; se excluyen en todos los métodos las '
                  f'{len(excluded)} celdas con oclusor inconsistente (' + ', '.join(excluded) + '). '
                  'La columna Paper son los valores publicados (240 ep.); '
                  '"Paper (CSV del autor, mismas celdas)" recalcula el CSV '
                  'del autor sobre las mismas celdas que nuestras columnas.')
    else:
        n_note = ('BORRADOR, opción 2 (seguir como está): 240 episodios por '
                  'método, con extinguisher_O20 tal como lo entregó el autor '
                  '(su oclusor efectivo es el mismo que el de '
                  'extinguisher_O50). cylindrical_container O50/O80, '
                  'electrical_panel O50/O80 y extinguisher_O50 llevan el '
                  'oclusor de un nivel menor (ver occlusion_P1.png).')
    ptaf.N_NOTE = n_note
    ptaf.LEGEND = [
        ('Paper', 'valores publicados por el autor (CLIPSeg, 240 '
         'episodios).')] + ([('Paper (CSV del autor, mismas celdas)',
                              'CSV del autor recalculado sobre las celdas '
                              'de esta opción.')] if excluded else []) + [
        (CLIPSEG, 'CLIPSeg repetido en nuestra máquina (Isaac Sim 5.1, '
         'mismos Nav2, prompts y runner), umbral 0.50 en todos los objetos, '
         'corrida definitiva (noche 1); copias runtime con etiquetas '
         'semánticas para mask_iou y lightfix en electrical_panel_I25 y '
         'cargo_vehicle_I50.')] + [
        x for x in ptaf.LEGEND if x[0] not in ('Paper', 'CLIPSeg (rerun)')]
    vl_note = ptaf.VLMAPS_NOTE + (' VLMaps: corridas upstream_post/fov '
                                  'anteriores; electrical_panel_I25 y '
                                  'cargo_vehicle_I50 desde lightfix; '
                                  'sources.csv dice qué corrida aporta cada '
                                  'escena.')
    fail_note = ('Fallos totales (episodios sin éxito E2E), base del '
                 'porcentaje: ' + ', '.join(f'{m} {nfail[m]}' for m in labels)
                 + '.')
    tables = [('6', 'BORRADOR. ' + ptaf.CAPTION['6'], ['Stage'] + labels,
               [[k] + [t6[m][k] for m in labels] for k in ptaf.T6_ROWS],
               [n_note, vl_note])]
    for i, metric in enumerate(ptaf.T7_METRICS):
        sub_id = 'abcd'[i]
        cap = ptaf.CAPTION['7'].replace('TABLE 7.', f'TABLE 7{sub_id}.')
        cap = 'BORRADOR. ' + cap.rstrip('.') + f': {metric}.'
        notes = [n_note, vl_note]
        if metric == '3D error':
            notes.insert(0, ptaf.ERR_NOTE)
        tables.append((f'7{sub_id}', cap, ['Condition'] + labels,
                       [[c] + [t7[m][c][i] for m in labels] for c in CONDS],
                       notes))
    tables.append(('8', 'BORRADOR. ' + ptaf.CAPTION['8'],
                   ['Failure type'] + [f'{m}: Episodes (%)' for m in labels],
                   [[k] + [f'{t8[m][k][0]} ({t8[m][k][1]})' for m in labels]
                    for k in ptaf.T8_ROWS],
                   [fail_note, n_note, vl_note]))
    ptaf.write_md(out / 'author_format_tables.md', tables, labels)
    ptaf.write_tex(out / 'author_format_tables.tex', tables, labels)
    ptaf.write_html(out / 'author_format_tables.html', tables, labels)
    md = (out / 'author_format_tables.md').read_text(encoding='utf-8')
    (out / 'author_format_tables.md').write_text(
        md.replace('# Tablas 6–8', '# BORRADOR (no definitivo): Tablas 6–8',
                   1).replace('`tools/analysis/paper_tables_author_format.py`',
                              '`tools/analysis/draft_tables.py` (funciones de '
                              '`paper_tables_author_format.py`)', 1),
        encoding='utf-8')
    htm = (out / 'author_format_tables.html').read_text(encoding='utf-8')
    (out / 'author_format_tables.html').write_text(htm.replace(
        '<h1>Tablas 6–8', '<h1>BORRADOR (no definitivo): Tablas 6–8', 1),
        encoding='utf-8')
    (out / 'costs.md').write_text(cost_section(), encoding='utf-8')
    e2e = {m: t6[m]['Strict E2E success'] for m in labels}
    summary = ['# BORRADOR: resumen', '', f'- Opción: {args.option}',
               f'- Episodios por método: {n_ep}',
               f'- Celdas excluidas: {", ".join(excluded) or "ninguna"}', '',
               '| Método | Éxito E2E estricto |', '|---|---:|']
    summary += [f'| {m} | {v} |' for m, v in e2e.items()]
    (out / 'README_BORRADOR.md').write_text('\n'.join(summary) + '\n',
                                            encoding='utf-8')
    print('\n'.join(summary))
    return 0


if __name__ == '__main__':
    sys.exit(main())
