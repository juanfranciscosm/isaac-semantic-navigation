#!/usr/bin/env python3
"""
Per-object comparison of VLMaps query post-processes on the I0 scenes
(2026-12-02, fairness review points 1 and 5): merge2m (main run),
upstream_post and fov, for sparse24 / dense and protocols A / B.

Reads only the aggregated CSVs (never writes next to them):
  evaluation/vlmaps_results[_<pp>][_dense]/benchmark_vlmaps_results[_<pp>][_dense]_<P>.csv
Writes evaluation/paper_tables_postprocess_I0/postprocess_I0.md and
postprocess_I0_episodes.csv. A missing post-process is skipped.

Per cell: detections / target_correct / E2E out of 4 episodes (P1-P4),
E2E = detection AND target_correct AND goal_region_reached (same as the
paper tables). The target rule is the runner's (2D, expected instance).

    python3 tools/analysis/compare_postprocess_I0.py
"""

import csv
from pathlib import Path

EVAL = Path(__file__).resolve().parents[2] / 'evaluation'
OUT = EVAL / 'paper_tables_postprocess_I0'
PPS = ['merge2m', 'upstream_post', 'fov']
MAPPINGS = [('sparse24', ''), ('dense', '_dense')]
OBJECTS = ['boxes', 'cargo_vehicle', 'chair', 'computer',
           'cylindrical_container', 'door', 'drinks_machine',
           'electrical_panel', 'extinguisher', 'medical_bag']


def path(pp, suffix, protocol):
    tag = '' if pp == 'merge2m' else f'_{pp}'
    return (EVAL / f'vlmaps_results{tag}{suffix}'
            / f'benchmark_vlmaps_results{tag}{suffix}_{protocol}.csv')


def flag(v):
    return v.strip() in ('1', 'True', 'true')


def load(pp, suffix, protocol):
    p = path(pp, suffix, protocol)
    if not p.exists():
        return None
    rows = {}
    for r in csv.DictReader(open(p, encoding='utf-8')):
        if r['condition'] != 'I0':
            continue
        det = flag(r['detection_success'])
        tc = det and flag(r['target_correct'])
        e2e = tc and flag(r['goal_region_reached'])
        rows[(r['object'], r['position_id'])] = {
            'det': det, 'tc': tc, 'e2e': e2e,
            'status': r['navigation_status'],
            'final_goal_error_m': r['final_goal_error_m'],
            'loc_err_3d_m': r['localization_error_3d_center_m']}
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lines = ['# VLMaps I0: post-procesos de la consulta', '',
             'Celdas: detección / target_correct / E2E sobre 4 episodios '
             '(P1-P4). Regla de target del runner. `-` = variante no '
             'corrida.', '']
    ep_rows = []
    for mapping, suffix in MAPPINGS:
        for protocol in ('A', 'B'):
            data = {pp: load(pp, suffix, protocol) for pp in PPS}
            pps = [pp for pp in PPS if data[pp] is not None]
            lines += [f'## {mapping} · protocolo {protocol}', '',
                      '| objeto | ' + ' | '.join(pps) + ' |',
                      '|---|' + '---|' * len(pps)]
            tot = {pp: [0, 0, 0, 0] for pp in pps}
            for obj in OBJECTS:
                cells = []
                for pp in pps:
                    eps = [data[pp].get((obj, f'P{i}')) for i in range(1, 5)]
                    eps = [e for e in eps if e]
                    d = sum(e['det'] for e in eps)
                    t = sum(e['tc'] for e in eps)
                    e2 = sum(e['e2e'] for e in eps)
                    tot[pp][0] += d
                    tot[pp][1] += t
                    tot[pp][2] += e2
                    tot[pp][3] += len(eps)
                    cells.append(f'{d}/{t}/{e2}' if eps else '-')
                    for i, e in enumerate(
                            [data[pp].get((obj, f'P{i}')) for i in
                             range(1, 5)], start=1):
                        if e:
                            ep_rows.append({'mapping': mapping,
                                            'protocol': protocol,
                                            'postprocess': pp,
                                            'object': obj,
                                            'position_id': f'P{i}', **e})
                lines.append(f'| {obj} | ' + ' | '.join(cells) + ' |')
            lines.append('| **total** | ' + ' | '.join(
                f'**{v[0]}/{v[1]}/{v[2]}** (n={v[3]})'
                for v in tot.values()) + ' |')
            lines.append('')
    (OUT / 'postprocess_I0.md').write_text('\n'.join(lines) + '\n',
                                           encoding='utf-8')
    with open(OUT / 'postprocess_I0_episodes.csv', 'w', newline='',
              encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(ep_rows[0]))
        w.writeheader()
        w.writerows(ep_rows)
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
