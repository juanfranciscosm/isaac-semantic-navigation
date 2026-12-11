#!/usr/bin/env python3
"""Build the simple results package for the author (results_release/).

Reads only existing results (nothing is recomputed from simulation):
  - runner CSVs of the 7 methods (236 episodes each);
  - evaluation/config/benchmark_prompts.yaml and vlmaps_protocols.yaml;
  - evaluation/paper_tables_upstream_post/paired_episodes.csv (final
    distance to the GT bbox) and paper_tables.md (cost section);
  - evaluation/paper_tables_author_format/author_format_tables.html
    (Tables 6-8, copied; only labels are renamed and the cost table is
    appended).

Writes the package into --out (default <repo>/results_release), which must
not exist. Before writing anything it checks that the summaries match
paper_tables_upstream_post/paper_tables.md and Tables 6-8 of the
author-format HTML; any mismatch aborts.

  python3 tools/analysis/build_release.py [--out DIR] [--zip ZIPFILE]
"""
import argparse
import csv
import re
import shutil
import sys
import zipfile
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
EV = REPO / 'evaluation'
CONDS = ['I0', 'I25', 'I50', 'O20', 'O50', 'O80']
FAILURES = ('WRONG_TARGET_INSTANCE', 'NO_DETECTION',
            'SUCCEEDED_OUTSIDE_GOAL_REGION', 'TIMEOUT')
PAPER_LABEL = 'Paper (corrida original, 240 ep.)'

# (name, query protocol, runner CSV, label in paired_episodes.csv, file name)
METHODS = [
    ('CLIPSeg', None, EV / 'clipseg_rerun_results'
     / 'benchmark_clipseg_rerun_results.csv', 'CLIPSeg', 'clipseg_rerun.csv'),
    ('VLMaps-S24-A', 'A', EV / 'vlmaps_results_upstream_post'
     / 'benchmark_vlmaps_results_upstream_post_A.csv', 'VLMaps-S24 A',
     'vlmaps_s24_A.csv'),
    ('VLMaps-S24-B', 'B', EV / 'vlmaps_results_upstream_post'
     / 'benchmark_vlmaps_results_upstream_post_B.csv', 'VLMaps-S24 B',
     'vlmaps_s24_B.csv'),
    ('VLMaps-Dense-A', 'A', EV / 'vlmaps_results_upstream_post_dense'
     / 'benchmark_vlmaps_results_upstream_post_dense_A.csv',
     'VLMaps-Dense A', 'vlmaps_dense_A.csv'),
    ('VLMaps-Dense-B', 'B', EV / 'vlmaps_results_upstream_post_dense'
     / 'benchmark_vlmaps_results_upstream_post_dense_B.csv',
     'VLMaps-Dense B', 'vlmaps_dense_B.csv'),
    ('VLMaps-Dense-FOV-A', 'A', EV / 'vlmaps_results_fov_dense'
     / 'benchmark_vlmaps_results_fov_dense_A.csv', 'VLMaps-Dense-FOV A',
     'vlmaps_dense_fov_A.csv'),
    ('VLMaps-Dense-FOV-B', 'B', EV / 'vlmaps_results_fov_dense'
     / 'benchmark_vlmaps_results_fov_dense_B.csv', 'VLMaps-Dense-FOV B',
     'vlmaps_dense_fov_B.csv'),
]
NAMES = [m[0] for m in METHODS]

README = """\
# Resultados: CLIPSeg frente a VLMaps en el benchmark de navegación semántica

Resultados por episodio de CLIPSeg (repetido en nuestra máquina) y de seis variantes de VLMaps, sobre los mismos episodios, el mismo Nav2 y los mismos criterios de éxito que el paper. Todas las variantes VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana).

## Archivos

- `tablas.html`: Tablas 6, 7 y 8 en el formato del paper (la columna «Paper (corrida original, 240 ep.)» reproduce los valores publicados) y la tabla de costos.
- `prompts.csv`: prompt y umbral de CLIPSeg y consultas A y B de VLMaps por objeto.
- `episodios.csv`: una fila por episodio y método (7 × 236).
- `resumen_por_objeto.csv`: n y % de detección, objetivo correcto y E2E por método y objeto.
- `resumen_por_condicion.csv`: lo mismo por método y condición, con una fila Global.
- `costos.csv`: costo computacional; media por escena y máximo entre paréntesis (A y B comparten mapa). VLMaps-Dense-FOV va en la nota de `tablas.html`: usa el mapa Dense, su consulta tarda ~9 s y necesita una sesión extra de Isaac de ~1.3 min por escena.
- `episodios_completos/`: CSV completos del runner, uno por método (`clipseg_rerun.csv`, `vlmaps_s24_A.csv`, …, `vlmaps_dense_fov_B.csv`). Su columna `scenario` usa nombres internos (escena + método + variante).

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
- `detected`: 1 si el método entregó un objetivo.
- `target_correct`: 1 si detectó y el punto estimado cae, en planta (x, y), en el bbox del objeto esperado ± 0.2 m; 0 en otro caso, también si no hubo detección.
- `goal_reached`: 1 si el robot terminó a ≤ 0.25 m de la meta publicada por el método; 0 en otro caso, también si no se navegó.
- `e2e_success`: 1 si `detected`, `target_correct` y `goal_reached` valen 1.
- `failure_type`: WRONG_TARGET_INSTANCE, NO_DETECTION, SUCCEEDED_OUTSIDE_GOAL_REGION o TIMEOUT; vacío si hubo éxito E2E.
- `localization_error_3d_m`: distancia 3D (m) del punto estimado al centro del objeto esperado; vacía si no hubo detección.
- `final_distance_to_bbox_m`: distancia 2D final (m) del robot al bbox del objeto esperado; vacía si no hubo detección o no se navegó.
- `navigation_time_s`: tiempo de navegación en tiempo simulado; 0 si no navegó.

## Notas

1. Son 236 episodios y no 240 porque falta la escena extinguisher_O20 (O20 tiene 36 episodios).
2. En electrical_panel I25 la luz quedó igual que en I0, y en cargo_vehicle I50 igual que en I25; vienen así de los USD de escena.
3. Hardware: GPU RTX 3090, Isaac Sim 5.1 y ROS 2 Jazzy en Docker.
"""


def pct(k, n):
    return str((Decimal(100 * k) / Decimal(n)).quantize(
        Decimal('0.1'), rounding=ROUND_HALF_UP))


def num3(s):
    if s in ('', None):
        return ''
    return str(Decimal(str(s)).quantize(Decimal('0.001'),
                                        rounding=ROUND_HALF_UP))


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def dot(s):
    return re.sub(r'(\d),(\d)', r'\1.\2', s.strip())


def load(p):
    with open(p, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def write_csv(path, header, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def build_episodes(prompts, query_b):
    paired = {(r['object'], r['condition'], r['position_id']): r
              for r in load(EV / 'paper_tables_upstream_post'
                            / 'paired_episodes.csv')}
    long_rows, flags = [], {}
    for name, proto, path, plabel, _ in METHODS:
        rows = load(path)
        assert len(rows) == 236, (name, len(rows))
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
            assert e2e or fr in FAILURES, (name, r['episode_id'], fr)
            k = (o, r['condition'], r['position_id'])
            pr = paired[k]
            assert (int(pr[f'{plabel}_detection']),
                    int(pr[f'{plabel}_perception']),
                    int(pr[f'{plabel}_e2e'])) == (det, tc, e2e), (name, k)
            dist = num3(pr[f'{plabel}_final_dist_bbox_m'])
            loc = num3(r['localization_error_3d_center_m']) if det else ''
            # distances empty exactly when there was no detection
            assert (dist == '') == (not det) and (loc == '') == (not det), \
                (name, k)
            long_rows.append([
                name, o, r['condition'], r['position_id'],
                query_b[o] if proto == 'B' else prompts[o]['prompt'],
                int(det), int(tc), int(goal), int(e2e), fr, loc, dist,
                num3(r['navigation_time_sim_s'])])
            flags[name].append((o, r['condition'], det, tc, e2e))
    return long_rows, flags


def summary(sel):
    n = len(sel)
    return [n, pct(sum(x[2] for x in sel), n),
            pct(sum(x[3] for x in sel), n), pct(sum(x[4] for x in sel), n)]


def check(cond, author_html):
    """Summaries vs paper_tables_upstream_post and author-format Tables 6-7."""
    bad = []
    md = (EV / 'paper_tables_upstream_post' / 'paper_tables.md').read_text(
        encoding='utf-8')
    for title, col in [('## Detección', 2), ('## Percepción correcta', 3),
                       ('## Éxito E2E', 4)]:
        sec = md.split(title)[1].split('\n## ')[0]
        for line in sec.splitlines():
            if not line.startswith('| ') or line.startswith('| Condición'):
                continue
            c = [x.strip() for x in line.strip('|').split('|')]
            for m, v in zip(NAMES, c[2:]):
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
        for m, v in zip(NAMES, t6[key]):
            ref = re.search(r'\(([\d.]+)%\)', v).group(1)
            if ref != cond[(m, 'Global')][col]:
                bad.append(('Table 6', key, m, ref))
    for sid, col in [('t7a', 1), ('t7b', 2), ('t7c', 3)]:
        for r in rows(sid):
            for m, v in zip(NAMES, r[2:]):
                if v.rstrip('%') != cond[(m, r[0])][col]:
                    bad.append((sid, m, r[0], v))
    return bad


def tables_html(cost_rows, fov_note):
    html = (EV / 'paper_tables_author_format'
            / 'author_format_tables.html').read_text(encoding='utf-8')
    html = html.replace('CLIPSeg (rerun)', 'CLIPSeg')
    html = re.sub(r'(VLMaps-(?:S24|Dense|Dense-FOV)) ([AB])\b', r'\1-\2', html)
    html = html.replace('>Paper<', f'>{PAPER_LABEL}<')
    html = html.replace('porcentaje: Paper ', f'porcentaje: {PAPER_LABEL} ')
    html = html.replace('<title>Tablas 6–8 con VLMaps</title>',
                        '<title>Tablas 6–8 y costos</title>')
    html = html.replace('<h1>Tablas 6–8 del paper, con nuestras columnas</h1>',
                        '<h1>Tablas 6–8 del paper, con nuestras columnas, '
                        'y costos</h1>')
    left = ' style="text-align:left"'
    t = ['<section id="costos"><h2>Costo computacional (RTX 3090)</h2>'
         '<div class="wrap"><table><thead><tr>']
    for h in ['Bloque', 'Medida', 'Unidad', 'CLIPSeg', 'VLMaps-S24-A/B',
              'VLMaps-Dense-A/B']:
        t.append(f'<th{left if h == "Medida" else ""}>{esc(h)}</th>')
    t.append('</tr></thead><tbody>')
    prev = None
    for r in cost_rows:
        b = '' if r[0] == prev else r[0]
        prev = r[0]
        t.append(f'<tr><td>{esc(b)}</td><td{left}>{esc(r[1])}</td>'
                 + ''.join(f'<td>{esc(c)}</td>' for c in r[2:]) + '</tr>')
    t.append('</tbody></table></div><div class="notes">'
             '<p>Media por escena sobre las escenas medidas (máximo entre '
             'paréntesis); picos de memoria medidos a 1 Hz por proceso. '
             'A y B comparten mapa, así que comparten captura y build; la '
             'consulta y su VRAM/RAM son del protocolo A (B es igual).</p>'
             f'<p>{esc(fov_note)}</p></div></section>')
    assert html.count('</main>') == 1
    return html.replace('</main>', '\n'.join(t) + '\n</main>')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', type=Path, default=REPO / 'results_release')
    ap.add_argument('--zip', type=Path, help='also write this zip file')
    a = ap.parse_args()
    if a.out.exists():
        sys.exit(f'{a.out} ya existe; no se sobrescribe')
    if a.zip and a.zip.exists():
        sys.exit(f'{a.zip} ya existe; no se sobrescribe')

    prompts = yaml.safe_load(open(EV / 'config' / 'benchmark_prompts.yaml',
                                  encoding='utf-8'))['objects']
    proto = yaml.safe_load(open(EV / 'config' / 'vlmaps_protocols.yaml',
                                encoding='utf-8'))
    query_b = {o: v['query'] for o, v in
               proto['protocols']['B']['queries'].items()}

    long_rows, flags = build_episodes(prompts, query_b)
    objs = sorted({x[0] for x in flags['CLIPSeg']})
    obj_rows = [[m, o] + summary([x for x in flags[m] if x[0] == o])
                for m in NAMES for o in objs]
    cond, cond_rows = {}, []
    for m in NAMES:
        for c in CONDS + ['Global']:
            s = summary([x for x in flags[m] if c == 'Global' or x[1] == c])
            cond[(m, c)] = s
            cond_rows.append([m, c] + s)

    md = (EV / 'paper_tables_upstream_post' / 'paper_tables.md').read_text(
        encoding='utf-8')
    sec = md.split('## Costo computacional')[1].split('\n## ')[0]
    fov_note = dot([l for l in sec.splitlines()
                    if l.startswith('VLMaps-Dense-FOV usa')][0])
    cost_rows, block = [], ''
    for line in [l for l in sec.splitlines() if l.startswith('|')][2:]:
        cells = [dot(c) for c in line.strip().strip('|').split('|')]
        block = cells[0] or block
        cost_rows.append([block] + cells[1:])
    cost_hdr = ['block', 'measure', 'unit', 'CLIPSeg', 'VLMaps-S24-A/B',
                'VLMaps-Dense-A/B']
    assert all(len(r) == len(cost_hdr) for r in cost_rows)

    html = tables_html(cost_rows, fov_note)
    bad = check(cond, html)
    if bad:
        for b in bad:
            print('DIFERENCIA', *b)
        sys.exit(1)

    out = a.out
    (out / 'episodios_completos').mkdir(parents=True)
    (out / 'README.md').write_text(README, encoding='utf-8')
    (out / 'tablas.html').write_text(html, encoding='utf-8')
    write_csv(out / 'prompts.csv',
              ['object', 'clipseg_prompt', 'clipseg_threshold',
               'vlmaps_query_A', 'vlmaps_query_B'],
              [[o, v['prompt'], f"{v['threshold']:.2f}", v['prompt'],
                query_b[o]] for o, v in sorted(prompts.items())])
    write_csv(out / 'episodios.csv',
              ['method', 'object', 'condition', 'position', 'prompt',
               'detected', 'target_correct', 'goal_reached', 'e2e_success',
               'failure_type', 'localization_error_3d_m',
               'final_distance_to_bbox_m', 'navigation_time_s'], long_rows)
    hdr = ['n', 'detection_pct', 'target_correct_pct', 'e2e_pct']
    write_csv(out / 'resumen_por_objeto.csv', ['method', 'object'] + hdr,
              obj_rows)
    write_csv(out / 'resumen_por_condicion.csv',
              ['method', 'condition'] + hdr, cond_rows)
    write_csv(out / 'costos.csv', cost_hdr, cost_rows)
    for _, _, path, _, fname in METHODS:
        shutil.copyfile(path, out / 'episodios_completos' / fname)

    if a.zip:
        with zipfile.ZipFile(a.zip, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in sorted(out.rglob('*')):
                z.write(p, Path(out.name) / p.relative_to(out))
    print(f'{out}: ok (verificado contra paper_tables_upstream_post y '
          'Tablas 6-7)')


if __name__ == '__main__':
    main()
