#!/usr/bin/env python3
"""
Report of the occluder correction (occfix, approved by the author on
2026-12-11; the 2026-12-10 proposal is in runtime_usd/occfix_proposal_v1/):
visible
fraction of the expected instance in the start frames P1-P4,
px_expected(scene) / px_expected(object I0, same position), for

  - each occfix scene as delivered (render of the USD used in the runs)
    and with the corrected occluder (run_occfix render of the runtime
    copy);
  - the range of the other scenes of the same condition (every O scene not
    in config.OCCFIX; objects without semantic labels in their USD use the
    labelled pass).

CPU only, from the CSVs of start_frame_visibility.py.

    python3 tools/analysis/occfix_report.py \
        --out evaluation/automation/runtime_usd/occfix/report.md
"""

import argparse
import csv
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'orchestrator'))

import config  # noqa: E402

FRAMES = config.AUTOMATION / 'diagnostics' / 'start_frame_visibility'
OBJECTS = ['boxes', 'cargo_vehicle', 'chair', 'computer',
           'cylindrical_container', 'door', 'drinks_machine',
           'electrical_panel', 'extinguisher', 'medical_bag']
POS = ['P1', 'P2', 'P3', 'P4']


def px(base, obj, scene):
    f = base / obj / f'{scene}_start_frames.csv'
    if not f.exists():
        return None
    with open(f, encoding='utf-8', newline='') as fh:
        return {r['position_id']: int(r['px_expected'] or 0)
                for r in csv.DictReader(fh)}


def base_dir(obj):
    return FRAMES / ('labelled' if obj in config.UNLABELLED_OBJECTS else '.')


def frac(num, den):
    if not num or not den:
        return None
    return [num[p] / den[p] if den.get(p) else None for p in POS]


def fmt(v):
    return '–' if v is None else ' / '.join(
        '–' if x is None else f'{x:.2f}' for x in v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    out = Path(args.out)
    if out.exists():
        raise SystemExit(f'{out} ya existe; no se sobrescribe')
    proposal = {}
    with open(config.RUNTIME_USD_DIR / 'occfix' / 'proposal.csv',
              encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            proposal.setdefault(r['scene'], []).append(r)

    ref = {}
    for obj in OBJECTS:
        i0 = px(base_dir(obj), obj, f'{obj}_I0')
        for cond in ('O20', 'O50', 'O80'):
            scene = f'{obj}_{cond}'
            if scene in config.OCCFIX:
                continue
            d = (FRAMES / 'run_o20_as_provided' if scene == 'extinguisher_O20'
                 else base_dir(obj))
            v = frac(px(d, obj, scene), i0)
            if v:
                ref.setdefault(cond, []).extend(x for x in v if x is not None)
    lines = ['# Corrección occfix: fracción visible en el primer frame',
             '', 'Corrección aprobada por el autor (2026-12-11). Regla única '
             '(tools/orchestrator/occfix.py): la caja de cada instancia GT '
             'ocupa su huella (bounds x, y) y va de zmin − 0.05 m a '
             'zmin + L·(zmax − zmin), L = 0.20 / 0.50 / 0.80, con la altura '
             'del objeto mismo; en electrical_panel solo la caja del panel, '
             'sin el conducto que baja al suelo (object_bounds.csv), igual '
             'en O20, O50 y O80. La cumplen las escenas O bien escaladas '
             '(runtime_usd/occfix/rule_check.csv).', '',
             'Fracción visible = píxeles GT de la instancia esperada / '
             'píxeles GT en I0, posiciones P1 / P2 / P3 / P4.', '',
             '## Rango de las otras escenas de cada condición', '',
             '| Condición | n frames | mín | mediana | máx |',
             '|---|---:|---:|---:|---:|']
    for cond in ('O20', 'O50', 'O80'):
        v = ref.get(cond, [])
        lines.append(f'| {cond} | {len(v)} | {min(v):.2f} | '
                     f'{statistics.median(v):.2f} | {max(v):.2f} |')
    lines += ['', '## Escenas corregidas', '',
              '| Escena | Oclusor entregado (alto) | Visible entregado | '
              'Oclusor corregido (alto; prim con su nombre original) | Visible corregido | Rango '
              'condición | ¿Dentro? |', '|---|---|---|---|---|---|---|']
    inv = {}
    with open(FRAMES.parent / 'occlusion_panel' / 'occluders.csv',
              encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            inv.setdefault(r['scene'], []).append(r)
    for scene in config.OCCFIX:
        obj, cond = scene.rsplit('_', 1)
        i0 = px(base_dir(obj), obj, f'{obj}_I0')
        as_dir = FRAMES / 'run_o20_as_provided' if scene == \
            'extinguisher_O20' else base_dir(obj)
        given = frac(px(as_dir, obj, scene), i0)
        prop = frac(px(FRAMES / 'run_occfix', obj, scene), i0)
        key = next((k for k in inv if k == scene
                    or k.startswith(scene + '_')), None)
        g_occ = ', '.join(sorted({f'{r["prim"].split("/")[-1]} '
                                  f'({float(r["size_z"]):.3f} m)'
                                  for r in inv.get(key, [])}))
        # the prim keeps its name (only its xform changes): show the level
        rows = proposal[scene]
        alts = sorted({f'{float(r["size_z"]):.3f}' for r in rows})
        p_occ = (f'regla L={float(rows[0]["level"]):.2f}: '
                 f'{" / ".join(alts)} m'
                 + (f' ({len(rows)} cajas)' if len(rows) > 1 else ''))
        v = ref[cond]
        lo, hi = min(v), max(v)
        inside = '–' if not prop else (
            'sí' if all(x is not None and lo <= x <= hi for x in prop)
            else 'no')
        lines.append(f'| {scene} | {g_occ} | {fmt(given)} | {p_occ} | '
                     f'{fmt(prop)} | {lo:.2f}–{hi:.2f} | {inside} |')
    lines += ['', 'Fuentes: start_frame_visibility/<objeto>/ (render '
              'original), labelled/ (objetos sin etiquetas en su USD), '
              'run_o20_as_provided/ y run_occfix/ (copias runtime). Alto = '
              'extensión vertical de la caja aplicada.']
    out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))
    return 0


if __name__ == '__main__':
    sys.exit(main())
