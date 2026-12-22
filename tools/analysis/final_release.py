#!/usr/bin/env python3
"""
Final tables and results package (2026-12-11), 240 episodes per method:
the 60 scenes with the scenes run again under a run tag replacing the
earlier runs:

  CLIPSeg   night 1 (run tag final, threshold 0.50, runtime copies with
            semantic labels and lightfix), extinguisher_O20 as delivered by
            the author (o20_as_provided) and the 6 scenes with the corrected
            occluder (occfix);
  VLMaps    the earlier upstream_post / fov runs (aggregated CSVs of the
            previous tables), with electrical_panel_I25 and cargo_vehicle_I50
            from lightfix, extinguisher_O20 from o20_as_provided and the 6
            occfix scenes from occfix; protocol B reuses A for the
            same_as_a objects (as the aggregated B files).

Nothing is recomputed from simulation and no earlier script or folder is
modified: the tables come from the functions of paper_tables.py (Wilson,
McNemar; its inputs redirected to the final episode sets) and of
paper_tables_author_format.py (Tables 6-8); the package follows
build_release.py with two more columns (threshold, mask_iou) and the run
that contributed each episode.

    python3 tools/analysis/final_release.py \
        --out-dir evaluation/final_tables \
        --release-out <new folder> --zip <new zip>

Refuses to write into an existing folder or zip.
"""

import argparse
import csv
import json
import re
from html.parser import HTMLParser
import shutil
import sys
import zipfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'orchestrator'))

import build_release as br  # noqa: E402
import compare_clipseg_vlmaps as cmp  # noqa: E402
import config  # noqa: E402
import draft_tables as dt  # noqa: E402
import paper_tables as pt  # noqa: E402
import paper_tables_author_format as ptaf  # noqa: E402

EV = dt.EV
REPO = EV.parent
CONDS = dt.CONDS
CELLS = [(o, c) for o in dt.OBJECTS for c in CONDS]
TAGS = {**{s: 'lightfix' for s in config.LIGHTFIX},
        'extinguisher_O20': 'o20_as_provided',
        **{s: 'occfix' for s in config.OCCFIX}}
CLIPSEG = 'CLIPSeg (rerun)'          # ptaf / build_release label
# label here -> (paper_tables label, build_release name, file in package)
NAMES = {
    CLIPSEG: ('CLIPSeg', 'CLIPSeg', 'clipseg.csv'),
    'VLMaps-S24 A': ('VLMaps-S24 A', 'VLMaps-S24-A', 'vlmaps_s24_A.csv'),
    'VLMaps-S24 B': ('VLMaps-S24 B', 'VLMaps-S24-B', 'vlmaps_s24_B.csv'),
    'VLMaps-Dense A': ('VLMaps-Dense A', 'VLMaps-Dense-A',
                       'vlmaps_dense_A.csv'),
    'VLMaps-Dense B': ('VLMaps-Dense B', 'VLMaps-Dense-B',
                       'vlmaps_dense_B.csv'),
    'VLMaps-Dense-FOV A': ('VLMaps-Dense-FOV A', 'VLMaps-Dense-FOV-A',
                           'vlmaps_dense_fov_A.csv'),
    'VLMaps-Dense-FOV B': ('VLMaps-Dense-FOV B', 'VLMaps-Dense-FOV-B',
                           'vlmaps_dense_fov_B.csv'),
}
LABELS = list(NAMES)
RUN_TEXT = {None: 'anterior (tablas previas)', 'final': 'noche 1 (final)',
            'lightfix': 'lightfix', 'o20_as_provided': 'o20_as_provided',
            'occfix': 'occfix'}


# ---------------------------------------------------------------- episodes
def method_rows(label):
    """[(row, run, source csv)] for the 60 cells of one method."""
    out = []
    saa = dt.same_as_a()
    if label == CLIPSEG:
        for obj, cond in CELLS:
            tag = TAGS.get(f'{obj}_{cond}')
            if tag in (None, 'lightfix'):   # night 1 used the lightfix copies
                run, d = 'final', EV / 'clipseg_final_results'
            else:
                run, d = tag, EV / f'clipseg_{tag}_results'
            p = dt.newest_runner(d / obj / cond / 'csv')
            out += [(r, run, p) for r in dt.load(p)]
        return out
    stem, agg, proto = next((s, a, p) for lab, s, a, p in dt.VLMAPS
                            if lab == label)
    agg_path = EV / stem / f'{agg}_{proto}.csv'
    agg_rows = dt.load(agg_path)
    for obj, cond in CELLS:
        tag = TAGS.get(f'{obj}_{cond}')
        if tag is None:
            out += [(r, None, agg_path) for r in agg_rows
                    if r['object'] == obj and r['condition'] == cond]
            continue
        p_used = 'A' if (proto == 'B' and saa.get(obj)) else proto
        p = dt.newest_runner(EV / f'{stem}_{tag}' / p_used / obj / cond
                             / 'csv')
        out += [(r, tag, p) for r in dt.load(p)]
    return out


def thresholds():
    """runner csv -> CLIPSeg threshold, from the per-run meta.json."""
    th = {}
    for meta in EV.glob('clipseg_*_results/*/*/csv/*_meta.json'):
        m = json.load(open(meta, encoding='utf-8'))
        if m.get('runner_csv'):
            th[str(Path(m['runner_csv']).expanduser().resolve())] = m.get('threshold')
    return th


def sidecar(p):
    s = Path(p).with_name(Path(p).stem + '_world_odom.csv')
    return s if s.is_file() else None


def write_inputs(out, data):
    """Final episode set of each method (runner columns + provenance)."""
    th = thresholds()
    paths, src_rows = {}, []
    (out / 'episodes').mkdir(parents=True)
    for label in LABELS:
        rows = data[label]
        cols = list(rows[0][0].keys())
        path = out / 'episodes' / NAMES[label][2]
        with open(path, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=cols + [
                'source_run', 'source_csv', 'threshold'],
                extrasaction='ignore')
            w.writeheader()
            for r, run, p in rows:
                t = th.get(str(Path(p).resolve())) if label == CLIPSEG else ''
                if label == CLIPSEG and t is None:
                    raise SystemExit(f'sin umbral (meta.json) para {p}')
                w.writerow({**r, 'source_run': RUN_TEXT[run],
                            'source_csv': str(Path(p).relative_to(REPO)),
                            'threshold': t})
        paths[label] = path
        seen = {}
        for r, run, p in rows:
            seen.setdefault((r['object'], r['condition']), (run, p))
        for (o, c), (run, p) in sorted(seen.items()):
            src_rows.append({'method': label, 'scene': f'{o}_{c}',
                             'run': RUN_TEXT[run],
                             'csv': str(Path(p).relative_to(REPO))})
    with open(out / 'sources.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['method', 'scene', 'run', 'csv'])
        w.writeheader()
        w.writerows(src_rows)
    return paths


# ------------------------------------------------- paper_tables (Wilson, ...)
def run_paper_tables(out, paths):
    """paper_tables.main(--variant upstream_post --with-fov) with every
    method read from its final episode set; world<-odom: the earlier
    sidecars for the episodes of the earlier runs, the sidecar of their own
    runner CSV for the others."""
    by_name = {}
    for lab, path, _ in pt.variant_methods('upstream_post'):
        by_name[path.name] = lab
    by_name['benchmark_vlmaps_results_fov_dense_A.csv'] = 'VLMaps-Dense-FOV A'
    by_name['benchmark_vlmaps_results_fov_dense_B.csv'] = 'VLMaps-Dense-FOV B'
    final_of = {NAMES[k][0]: v for k, v in paths.items()}
    owner = {}
    orig_load, orig_attach = cmp.load, cmp.attach_world_odom

    def load(path):
        if Path(path).name not in by_name:      # author's CSV etc.
            return orig_load(path)
        lab = by_name[Path(path).name]
        rows = orig_load(final_of[lab])
        owner[id(rows)] = lab
        return rows

    def attach(rows, results_glob):
        orig_attach(rows, results_glob)
        for r in rows.values():
            if r['source_run'] == RUN_TEXT[None]:
                continue
            s = sidecar(REPO / r['source_csv'])
            r.pop('_world_odom', None)
            if s is None:
                continue
            with open(s, encoding='utf-8', newline='') as f:
                for x in csv.DictReader(f):
                    if x['position_id'] == r['position_id']:
                        r['_world_odom'] = (
                            float(x['world_odom_x']),
                            float(x['world_odom_y']),
                            cmp.math.radians(float(x['world_odom_yaw_deg'])))
    cmp.load, cmp.attach_world_odom = load, attach
    argv = sys.argv
    try:
        sys.argv = ['paper_tables.py', '--out-dir', str(out),
                    '--variant', 'upstream_post', '--with-fov']
        pt.main()
    finally:
        sys.argv = argv
        cmp.load, cmp.attach_world_odom = orig_load, orig_attach
    md = out / 'paper_tables.md'
    text = md.read_text(encoding='utf-8')
    head, rest = text.split('\n', 1)
    md.write_text(head + '\n\n' + VERSION_NOTE + '\n' + rest,
                  encoding='utf-8')


VERSION_NOTE = (
    '**Versión final (2026-12-11), 240 episodios por método.** CLIPSeg = '
    'corrida definitiva (noche 1, umbral 0,50 en todos los objetos, copias '
    'runtime con etiquetas semánticas y lightfix en electrical_panel_I25 y '
    'cargo_vehicle_I50), extinguisher_O20 tal como lo entregó el autor y las '
    '6 escenas con oclusor corregido (occfix: extinguisher_O50, '
    'cylindrical_container_O50/O80, electrical_panel_O20/O50/O80). VLMaps = '
    'corridas upstream_post/fov anteriores con esas mismas escenas '
    'reemplazadas (lightfix, o20_as_provided, occfix). `sources.csv` dice '
    'qué corrida aporta cada escena. Los costos son los de las corridas '
    'anteriores (por escena; las escenas repetidas tienen el mismo costo).')


# ------------------------------------------------------------- tables 6-8
def author_tables(out, data):
    rows_of = {label: [r for r, _, _ in data[label]] for label in LABELS}
    labels = [ptaf.PAPER] + LABELS
    t6, t7 = {ptaf.PAPER: ptaf.PAPER_T6}, {ptaf.PAPER: ptaf.PAPER_T7}
    t8, nfail = {ptaf.PAPER: dict(ptaf.PAPER_T8)}, {ptaf.PAPER: 112}
    for label in LABELS:
        t6[label] = ptaf.table6(rows_of[label])
        t7[label] = ptaf.table7(rows_of[label])
        t8[label], nfail[label] = ptaf.table8(rows_of[label])
    n_note = ('240 episodios por método (10 objetos × 6 condiciones × 4 '
              'posiciones), incluida extinguisher_O20 tal como la entregó el '
              'autor. Oclusor corregido (aprobado por el autor) en '
              'extinguisher_O50, cylindrical_container O50/O80 y '
              'electrical_panel O20/O50/O80 (src/.../README_occfix.md); luz '
              'corregida (lightfix) en electrical_panel_I25 y '
              'cargo_vehicle_I50 (src/.../README_lightfix.md).')
    ptaf.N_NOTE = n_note
    ptaf.LEGEND = [
        ('Paper', 'valores publicados por el autor (CLIPSeg, 240 '
         'episodios).'),
        (CLIPSEG, 'CLIPSeg repetido en nuestra máquina (Isaac Sim 5.1, '
         'mismos Nav2, prompts y runner), umbral 0.50 en todos los objetos, '
         'corrida definitiva (noche 1) con las escenas corregidas.')] + [
        x for x in ptaf.LEGEND if x[0] not in ('Paper', 'CLIPSeg (rerun)')]
    vl_note = ptaf.VLMAPS_NOTE + (' Escenas repetidas (lightfix, '
                                  'extinguisher_O20, occfix): ver '
                                  'sources.csv.')
    fail_note = ('Fallos totales (episodios sin éxito E2E), base del '
                 'porcentaje: ' + ', '.join(f'{m} {nfail[m]}' for m in labels)
                 + '.')
    tables = [('6', ptaf.CAPTION['6'], ['Stage'] + labels,
               [[k] + [t6[m][k] for m in labels] for k in ptaf.T6_ROWS],
               [n_note, vl_note])]
    for i, metric in enumerate(ptaf.T7_METRICS):
        sub_id = 'abcd'[i]
        cap = ptaf.CAPTION['7'].replace('TABLE 7.', f'TABLE 7{sub_id}.')
        cap = cap.rstrip('.') + f': {metric}.'
        notes = [n_note, vl_note]
        if metric == '3D error':
            notes.insert(0, ptaf.ERR_NOTE)
        tables.append((f'7{sub_id}', cap, ['Condition'] + labels,
                       [[c] + [t7[m][c][i] for m in labels] for c in CONDS],
                       notes))
    tables.append(('8', ptaf.CAPTION['8'],
                   ['Failure type'] + [f'{m}: Episodes (%)' for m in labels],
                   [[k] + [f'{t8[m][k][0]} ({t8[m][k][1]})' for m in labels]
                    for k in ptaf.T8_ROWS],
                   [fail_note, n_note, vl_note]))
    ptaf.write_md(out / 'author_format_tables.md', tables, labels)
    ptaf.write_tex(out / 'author_format_tables.tex', tables, labels)
    ptaf.write_html(out / 'author_format_tables.html', tables, labels)
    md = out / 'author_format_tables.md'
    md.write_text(md.read_text(encoding='utf-8').replace(
        '`tools/analysis/paper_tables_author_format.py`',
        '`tools/analysis/final_release.py` (funciones de '
        '`paper_tables_author_format.py`)', 1), encoding='utf-8')
    return {m: t6[m]['Strict E2E success'] for m in labels}


def costs_md(out):
    md = (EV / 'paper_tables_upstream_post' / 'paper_tables.md').read_text(
        encoding='utf-8').splitlines()
    i = next(k for k, line in enumerate(md)
             if line.startswith('## Costo computacional'))
    j = next((k for k in range(i + 1, len(md)) if md[k].startswith('## ')),
             len(md))
    res = EV / 'automation' / 'final' / 'resources_bench' / 'summary.csv'
    lines = ['# Costos y recursos', '',
             '## Costos por escena y método', '',
             'Copiados de `evaluation/paper_tables_upstream_post/'
             'paper_tables.md` (corridas anteriores, todas las escenas; las '
             'escenas repetidas con lightfix, O20 y occfix tienen el mismo '
             'costo por escena).', '']
    lines += md[i + 1:j]
    lines += ['', '## Mediciones de recursos controladas (noche 1, fase c)',
              '', f'Fuente: `{res.relative_to(REPO)}` (una escena, '
              'calentamiento y 5 repeticiones).', '',
              '| Métrica | Valor | Unidad | n | Notas |',
              '|---|---:|---|---:|---|']
    for r in dt.load(res):
        lines.append(f'| {r["metric"]} | {r["value"]} | {r["unit"]} | '
                     f'{r["n"]} | {r["notes"]} |')
    (out / 'costos_y_recursos.md').write_text('\n'.join(lines) + '\n',
                                              encoding='utf-8')


def variability_md(out):
    s = (EV / 'automation' / 'final' / 'night1_summary.md').read_text(
        encoding='utf-8')
    sec = '## Variabilidad' + s.split('\n## Variabilidad', 1)[1]
    (out / 'variabilidad_entre_corridas.md').write_text(
        '# Variabilidad entre corridas\n\nCopiada de '
        '`evaluation/automation/final/night1_summary.md` (no depende de las '
        'escenas corregidas).\n\n' + sec.split('\n', 1)[1], encoding='utf-8')


# ----------------------------------------------------------------- release
README = """\
# Resultados: CLIPSeg frente a VLMaps en el benchmark de navegación semántica

Resultados por episodio de CLIPSeg (repetido en nuestra máquina) y de seis variantes de VLMaps, sobre los mismos episodios, el mismo Nav2 y los mismos criterios de éxito que el paper. Todas las variantes VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana).

## Archivos

- `tablas.html`: Tablas 6, 7 y 8 en el formato del paper (la columna «Paper (corrida original, 240 ep.)» reproduce los valores publicados) y la tabla de costos.
- `tablas.md`: las mismas tablas de `tablas.html` en Markdown, con una primera línea que da el E2E global de cada método.
- `prompts.csv`: prompt de CLIPSeg, umbral usado (0.50) y umbral del yaml del autor, y consultas A y B de VLMaps por objeto.
- `episodios.csv`: una fila por episodio y método (7 × 240).
- `resumen_por_objeto.csv`: n y % de detección, objetivo correcto y E2E por método y objeto.
- `resumen_por_condicion.csv`: lo mismo por método y condición, con una fila Global.
- `costos.csv`: costo computacional; media por escena y máximo entre paréntesis (A y B comparten mapa). VLMaps-Dense-FOV va en la nota de `tablas.html`: usa el mapa Dense, su consulta tarda ~9 s y necesita una sesión extra de Isaac de ~1.3 min por escena.
- `episodios_completos/`: CSV completos del runner, uno por método (`clipseg.csv`, `vlmaps_s24_A.csv`, …, `vlmaps_dense_fov_B.csv`), con la corrida y el CSV de origen de cada episodio (`source_run`, `source_csv`) y el umbral (`threshold`). Su columna `scenario` usa nombres internos (escena + método + variante).

## Métodos

- **CLIPSeg**: CLIPSeg sobre la imagen actual de la cámara (mismo código, prompts y episodios que el paper).
- **VLMaps-S24-A**: mapa VLMaps construido con 24 imágenes RGB-D (poses fijas); consulta A = prompt de CLIPSeg.
- **VLMaps-S24-B**: el mismo mapa; consulta B = nombre corto de la categoría.
- **VLMaps-Dense-A**: mapa construido con 696 imágenes (grilla de 2 m × 6 orientaciones); consulta A.
- **VLMaps-Dense-B**: el mismo mapa Dense; consulta B.
- **VLMaps-Dense-FOV-A**: mapa Dense, pero solo cuentan los puntos visibles en la primera imagen del episodio; consulta A.
- **VLMaps-Dense-FOV-B**: lo mismo con la consulta B.

## Columnas de episodios.csv

- `method`: uno de los 7 métodos.
- `object`: objeto buscado (10 objetos).
- `condition`: I0, I25, I50 (iluminación) u O20, O50, O80 (oclusión).
- `position`: posición inicial del robot (P1–P4).
- `prompt`: texto que recibió el método.
- `threshold`: umbral de CLIPSeg usado en el episodio (0.50); vacío en VLMaps.
- `detected`: 1 si el método entregó un objetivo.
- `target_correct`: 1 si detectó y el punto estimado cae, en planta (x, y), en el bbox del objeto esperado ± 0.2 m; 0 en otro caso, también si no hubo detección.
- `goal_reached`: 1 si el robot terminó a ≤ 0.25 m de la meta publicada por el método; 0 en otro caso, también si no se navegó.
- `e2e_success`: 1 si `detected`, `target_correct` y `goal_reached` valen 1.
- `failure_type`: WRONG_TARGET_INSTANCE, NO_DETECTION, SUCCEEDED_OUTSIDE_GOAL_REGION o TIMEOUT; vacío si hubo éxito E2E.
- `mask_iou`: solo CLIPSeg; IoU entre la máscara de CLIPSeg (la última válida antes de habilitar Nav2) y la segmentación de instancias del objeto esperado en la misma imagen; vacío si no hubo máscara y en VLMaps (no produce máscara 2D).
- `localization_error_3d_m`: distancia 3D (m) del punto estimado al centro del objeto esperado; vacía si no hubo detección.
- `final_distance_to_bbox_m`: distancia 2D final (m) del robot al bbox del objeto esperado; vacía si no hubo detección o no se navegó.
- `navigation_time_s`: tiempo de navegación en tiempo simulado; 0 si no navegó.
- `run`: corrida que aporta el episodio (noche 1 (final), anterior (tablas previas), lightfix, o20_as_provided u occfix).

## Notas

1. Son 240 episodios por método (10 objetos × 6 condiciones × 4 posiciones), incluida la escena extinguisher_O20 tal como la entregó el autor.
2. Oclusores corregidos (aprobado por el autor): extinguisher_O50, cylindrical_container_O50/O80 y electrical_panel_O20/O50/O80 se corrieron con los USD `warehouse_<escena>_occfix.usd` (archivos nuevos junto a los originales; solo cambia el oclusor, ver `README_occfix.md`). La caja cubre el L = 20/50/80 % inferior de la altura del objeto; en electrical_panel la altura es la de la caja del panel, sin el conducto.
3. Luz corregida (lightfix): electrical_panel_I25 y cargo_vehicle_I50 se corrieron con los USD `warehouse_<escena>_lightfix.usd` (archivos nuevos junto a los originales; solo cambia la intensidad de la RectLight principal, 3750 y 2500, como las demás I25 / I50; ver `README_lightfix.md`).
4. Umbral de CLIPSeg 0.50 en todos los objetos (columna `threshold`); el umbral del yaml del autor va en `prompts.csv`.
5. Sin ruido en odometría ni en profundidad: odometría y profundidad del simulador, sin ruido añadido.
6. Hardware: GPU RTX 3090, Isaac Sim 5.1 y ROS 2 Jazzy en Docker.
"""


def check_release(cond, author_html, paper_md):
    """build_release.check with this version's tables."""
    bad = []
    names = [NAMES[m][1] for m in LABELS]
    for title, col in [('## Detección', 2), ('## Percepción correcta', 3),
                       ('## Éxito E2E', 4)]:
        sec = paper_md.split(title)[1].split('\n## ')[0]
        for line in sec.splitlines():
            if not line.startswith('| ') or line.startswith('| Condición'):
                continue
            c = [x.strip() for x in line.strip('|').split('|')]
            for m, v in zip(names, c[2:]):
                ref = (c[1], v.split(' ')[0].replace(',', '.'))
                got = (str(cond[(m, c[0])][0]), cond[(m, c[0])][col - 1])
                if ref != got:
                    bad.append(('paper_tables.md', title, m, c[0], ref, got))

    def rows(sid):
        s = author_html.split(f'id="{sid}"')[1].split('</table>')[0]
        return [[re.sub('<[^>]+>', '', x)
                 for x in re.findall(r'<td[^>]*>(.*?)</td>', tr)]
                for tr in re.findall(r'<tr>(.*?)</tr>', s, re.S)
                if '<td' in tr]
    t6 = {r[0]: r[2:] for r in rows('t6')}
    for key, col in [('Successful detections', 1),
                     ('Semantically correct targets', 2),
                     ('Strict E2E success', 3)]:
        for m, v in zip(names, t6[key]):
            ref = re.search(r'\(([\d.]+)%\)', v).group(1)
            if ref != cond[(m, 'Global')][col]:
                bad.append(('Table 6', key, m, ref))
    for sid, col in [('t7a', 1), ('t7b', 2), ('t7c', 3)]:
        for r in rows(sid):
            for m, v in zip(names, r[2:]):
                if v.rstrip('%') != cond[(m, r[0])][col]:
                    bad.append((sid, m, r[0], v))
    return bad


class _Markdown(HTMLParser):
    """<main> of tablas.html as Markdown: headings, paragraphs, tables and
    the column glossary, in the same order and with the same cell text."""

    def __init__(self):
        super().__init__()
        self.out, self.text, self.row, self.rows = [], [], [], []
        self.active = False

    def take(self):
        t = ' '.join(''.join(self.text).split())
        self.text = []
        return t

    def handle_starttag(self, tag, attrs):
        if tag == 'main':
            self.active = True
        elif tag == 'br':
            self.text.append(' ')
        elif tag in ('h1', 'h2', 'p', 'td', 'th', 'dt', 'dd'):
            self.text = []
        elif tag == 'table':
            self.rows = []
        elif tag == 'tr':
            self.row = []

    def handle_endtag(self, tag):
        if not self.active:
            return
        if tag == 'main':
            self.active = False
        elif tag == 'h1':
            self.out += ['# ' + self.take(), '']
        elif tag == 'h2':
            self.out += ['## ' + self.take(), '']
        elif tag == 'p':
            self.out += [self.take(), '']
        elif tag in ('td', 'th'):
            self.row.append(self.take().replace('|', '\\|'))
        elif tag == 'dt':
            self.term = self.take()
        elif tag == 'dd':
            self.out += [f'- **{self.term}**: {self.take()}']
        elif tag == 'dl':
            self.out.append('')
        elif tag == 'tr':
            self.rows.append(self.row)
        elif tag == 'table':
            head, *body = self.rows
            self.out.append('| ' + ' | '.join(head) + ' |')
            self.out.append('|' + '---|' * len(head))
            self.out += ['| ' + ' | '.join(r) + ' |' for r in body]
            self.out.append('')

    def handle_data(self, data):
        if self.active:
            self.text.append(data)


def tables_md(html, cond):
    """tablas.md: one line with the global E2E per method, then tablas.html."""
    paper = re.search(r'Strict E2E success</td><td[^>]*>([^<]+)<', html).group(1)
    e2e = ' · '.join(
        [f'{br.PAPER_LABEL} {paper}']
        + [f'{m} {round(float(cond[(m, "Global")][3]) * 2.4)} / 240 '
           f'({cond[(m, "Global")][3]}%)'
           for m in [NAMES[label][1] for label in LABELS]])
    p = _Markdown()
    p.feed(html)
    return '\n'.join([f'**E2E global (240 episodios):** {e2e}', ''] + p.out)


def build_release(rel, tables_dir, paths, zip_path):
    prompts = yaml.safe_load(open(EV / 'config' / 'benchmark_prompts.yaml',
                                  encoding='utf-8'))['objects']
    proto = yaml.safe_load(open(EV / 'config' / 'vlmaps_protocols.yaml',
                                encoding='utf-8'))
    query_b = {o: v['query'] for o, v in
               proto['protocols']['B']['queries'].items()}
    paired = {(r['object'], r['condition'], r['position_id']): r
              for r in br.load(tables_dir / 'paper_tables'
                               / 'paired_episodes.csv')}
    long_rows, flags = [], {}
    for label in LABELS:
        plabel, name, _ = NAMES[label]
        is_b = label.endswith(' B')
        rows = br.load(paths[label])
        assert len(rows) == 240, (label, len(rows))
        rows.sort(key=lambda r: (r['object'], CONDS.index(r['condition']),
                                 r['position_id']))
        flags[name] = []
        for r in rows:
            o = r['object']
            det = r['detection_success'] == '1'
            tc = det and r['target_correct'] == '1'
            goal = r['goal_region_reached'] == '1'
            e2e = tc and goal
            fr = '' if e2e else r['failure_reason']
            assert e2e or fr in br.FAILURES, (name, r['episode_id'], fr)
            k = (o, r['condition'], r['position_id'])
            pr = paired[k]
            assert (int(pr[f'{plabel}_detection']),
                    int(pr[f'{plabel}_perception']),
                    int(pr[f'{plabel}_e2e'])) == (det, tc, e2e), (name, k)
            dist = br.num3(pr[f'{plabel}_final_dist_bbox_m'])
            loc = br.num3(r['localization_error_3d_center_m']) if det else ''
            assert (dist == '') == (not det) and (loc == '') == (not det), \
                (name, k)
            thr = (f'{float(r["threshold"]):.2f}' if label == CLIPSEG
                   else '')
            iou = br.num3(r.get('mask_iou', '')) if label == CLIPSEG else ''
            long_rows.append([
                name, o, r['condition'], r['position_id'],
                query_b[o] if is_b else prompts[o]['prompt'], thr,
                int(det), int(tc), int(goal), int(e2e), fr, iou, loc, dist,
                br.num3(r['navigation_time_sim_s']), r['source_run']])
            flags[name].append((o, r['condition'], det, tc, e2e))
    names = [NAMES[m][1] for m in LABELS]
    objs = sorted({x[0] for x in flags['CLIPSeg']})
    obj_rows = [[m, o] + br.summary([x for x in flags[m] if x[0] == o])
                for m in names for o in objs]
    cond, cond_rows = {}, []
    for m in names:
        for c in CONDS + ['Global']:
            s = br.summary([x for x in flags[m]
                            if c == 'Global' or x[1] == c])
            cond[(m, c)] = s
            cond_rows.append([m, c] + s)

    old_md = (EV / 'paper_tables_upstream_post' / 'paper_tables.md'
              ).read_text(encoding='utf-8')
    sec = old_md.split('## Costo computacional')[1].split('\n## ')[0]
    fov_note = br.dot([x for x in sec.splitlines()
                       if x.startswith('VLMaps-Dense-FOV usa')][0])
    cost_rows, block = [], ''
    for line in [x for x in sec.splitlines() if x.startswith('|')][2:]:
        cells = [br.dot(c) for c in line.strip().strip('|').split('|')]
        block = cells[0] or block
        cost_rows.append([block] + cells[1:])
    cost_hdr = ['block', 'measure', 'unit', 'CLIPSeg', 'VLMaps-S24-A/B',
                'VLMaps-Dense-A/B']
    assert all(len(r) == len(cost_hdr) for r in cost_rows)

    orig_ev = br.EV
    shadow = tables_dir / '_shadow_ev'
    (shadow / 'paper_tables_author_format').mkdir(parents=True)
    shutil.copyfile(tables_dir / 'author_format_tables.html',
                    shadow / 'paper_tables_author_format'
                    / 'author_format_tables.html')
    try:
        br.EV = shadow              # tables_html reads EV/paper_tables_...
        html = br.tables_html(cost_rows, fov_note)
    finally:
        br.EV = orig_ev
        shutil.rmtree(shadow)
    html = html.replace('<h1>Tablas 6–8 del paper, con nuestras columnas, '
                        'y costos</h1>',
                        '<h1>Tablas 6–8 del paper, con nuestras columnas '
                        '(240 episodios, versión final), y costos</h1>')
    bad = check_release(cond, html, (tables_dir / 'paper_tables'
                                     / 'paper_tables.md').read_text(
                                         encoding='utf-8'))
    if bad:
        for b in bad:
            print('DIFERENCIA', *b)
        raise SystemExit(1)

    (rel / 'episodios_completos').mkdir(parents=True)
    (rel / 'README.md').write_text(README, encoding='utf-8')
    (rel / 'tablas.html').write_text(html, encoding='utf-8')
    (rel / 'tablas.md').write_text(tables_md(html, cond), encoding='utf-8')
    br.write_csv(rel / 'prompts.csv',
                 ['object', 'clipseg_prompt', 'clipseg_threshold',
                  'clipseg_threshold_author_yaml', 'vlmaps_query_A',
                  'vlmaps_query_B'],
                 [[o, v['prompt'], '0.50', f"{v['threshold']:.2f}",
                   v['prompt'], query_b[o]]
                  for o, v in sorted(prompts.items())])
    br.write_csv(rel / 'episodios.csv',
                 ['method', 'object', 'condition', 'position', 'prompt',
                  'threshold', 'detected', 'target_correct', 'goal_reached',
                  'e2e_success', 'failure_type', 'mask_iou',
                  'localization_error_3d_m', 'final_distance_to_bbox_m',
                  'navigation_time_s', 'run'], long_rows)
    hdr = ['n', 'detection_pct', 'target_correct_pct', 'e2e_pct']
    br.write_csv(rel / 'resumen_por_objeto.csv', ['method', 'object'] + hdr,
                 obj_rows)
    br.write_csv(rel / 'resumen_por_condicion.csv',
                 ['method', 'condition'] + hdr, cond_rows)
    br.write_csv(rel / 'costos.csv', cost_hdr, cost_rows)
    for label in LABELS:
        shutil.copyfile(paths[label],
                        rel / 'episodios_completos' / NAMES[label][2])
    if zip_path:
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in sorted(rel.rglob('*')):
                z.write(p, Path('results_release') / p.relative_to(rel))
    return cond


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--release-out', required=True)
    ap.add_argument('--zip', default=None)
    args = ap.parse_args()
    out, rel = Path(args.out_dir), Path(args.release_out)
    for p in (out, rel) + ((Path(args.zip),) if args.zip else ()):
        if p.exists():
            raise SystemExit(f'{p} ya existe; no se sobrescribe')
    data = {}
    for label in LABELS:
        rows = method_rows(label)
        dt.check(label, rows, CELLS)
        data[label] = rows
    out.mkdir(parents=True)
    paths = write_inputs(out, data)
    run_paper_tables(out / 'paper_tables', paths)
    e2e = author_tables(out, data)
    costs_md(out)
    variability_md(out)
    cond = build_release(rel, out, paths, args.zip and Path(args.zip))
    lines = ['# Tablas finales (2026-12-11)', '', VERSION_NOTE, '',
             '- `paper_tables/`: tablas completas (Wilson 95 %, McNemar '
             'exacta), episodios pareados y costos.',
             '- `author_format_tables.{md,tex,html}`: Tablas 6, 7 y 8 en el '
             'formato del autor.',
             '- `costos_y_recursos.md`: costos por escena y recursos '
             'controlados (fase c).',
             '- `variabilidad_entre_corridas.md`: boxes y cargo_vehicle.',
             '- `episodes/`, `sources.csv`: episodios de cada método y la '
             'corrida que aporta cada escena.', '',
             '| Método | Éxito E2E estricto (Tabla 6) |', '|---|---:|']
    lines += [f'| {m} | {v} |' for m, v in e2e.items()]
    (out / 'README.md').write_text('\n'.join(lines) + '\n',
                                   encoding='utf-8')
    print('\n'.join(lines[-(len(e2e) + 2):]))
    print(f'release: {rel}' + (f'; zip: {args.zip}' if args.zip else ''))
    print('Global release:', {m: cond[(m, 'Global')] for m in
                              [NAMES[x][1] for x in LABELS]})
    return 0


if __name__ == '__main__':
    sys.exit(main())
