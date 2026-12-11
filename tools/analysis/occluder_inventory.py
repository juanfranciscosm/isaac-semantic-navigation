#!/usr/bin/env python3
"""
Occluder inventory of the scene USDs a run actually used (read only, CPU).
For every <scene> row of a state.csv (column `usd`) it lists the prims
under /World/Occluders and /World/BenchmarkOccluders (except materials /
Looks): name, active, xformOpOrder, the ops that are really applied, and
for a plain Cube the world-axis extent of the box (size * scale, centre).
Ops present but not in xformOpOrder are reported as ignored.

Run with the Isaac Sim USD libs (pxr), e.g.

    LIB=<config.ISAAC_USD_LIBS>; PYTHONPATH=$LIB \
    LD_LIBRARY_PATH=$LIB/bin:$LIB/lib bash ~/isaacsim_5.1/python.sh \
        tools/analysis/occluder_inventory.py \
        --state evaluation/automation/final/state.csv \
        --objects extinguisher,cylindrical_container,electrical_panel,boxes \
        --extra extinguisher_O20_origin=/path/to/warehouse_extinguisher_O20.usd \
        --out evaluation/automation/diagnostics/occlusion_panel/occluders.csv
"""

import argparse
import csv
from pathlib import Path

from pxr import Gf, Sdf

ROOTS = ['/World/Occluders', '/World/BenchmarkOccluders']


def applied_matrix(attrs, order):
    m = Gf.Matrix4d(1.0)
    for op in order:
        v = attrs.get(op)
        if v is None:
            continue
        if op.startswith('xformOp:translate'):
            t = Gf.Matrix4d(1.0).SetTranslate(Gf.Vec3d(*v))
        elif op.startswith('xformOp:scale'):
            t = Gf.Matrix4d(1.0).SetScale(Gf.Vec3d(*v))
        elif op.startswith('xformOp:transform'):
            t = Gf.Matrix4d(v)
        elif op.startswith('xformOp:orient'):
            t = Gf.Matrix4d(1.0).SetRotate(Gf.Quatd(v))
        else:
            return None
        m = t * m          # USD: first op in the order is outermost
    return m


def inventory(scene, usd):
    layer = Sdf.Layer.FindOrOpen(str(usd))
    rows = []
    for root in ROOTS:
        prim = layer.GetPrimAtPath(root)
        if not prim:
            continue
        for ch in prim.nameChildren:
            if ch.name == 'Looks' or 'Material' in ch.name:
                continue
            attrs = {a.name: a.default for a in ch.attributes}
            order = [str(x) for x in (attrs.get('xformOpOrder') or [])]
            ops = sorted(k for k in attrs if k.startswith('xformOp:'))
            ignored = [k for k in ops if k not in order]
            row = {'scene': scene, 'usd': str(usd), 'prim': str(ch.path),
                   'type': ch.typeName,
                   'active': ch.GetInfo('active') if ch.HasInfo('active')
                   else True,
                   'xformOpOrder': ' '.join(order),
                   'ignored_ops': ' '.join(ignored),
                   'size_x': '', 'size_y': '', 'size_z': '',
                   'center_x': '', 'center_y': '', 'center_z': '',
                   'z_min': '', 'z_max': ''}
            m = applied_matrix(attrs, order)
            if ch.typeName == 'Cube' and m is not None:
                size = float(attrs.get('size') or 2.0)
                corners = [m.Transform(Gf.Vec3d(sx, sy, sz) * size / 2)
                           for sx in (-1, 1) for sy in (-1, 1)
                           for sz in (-1, 1)]
                lo = [min(c[i] for c in corners) for i in range(3)]
                hi = [max(c[i] for c in corners) for i in range(3)]
                for i, ax in enumerate('xyz'):
                    row[f'size_{ax}'] = f'{hi[i] - lo[i]:.4f}'
                    row[f'center_{ax}'] = f'{(hi[i] + lo[i]) / 2:.4f}'
                row['z_min'], row['z_max'] = f'{lo[2]:.4f}', f'{hi[2]:.4f}'
            rows.append(row)
    if not rows:
        rows.append({'scene': scene, 'usd': str(usd), 'prim': '(ninguno)'})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--state', required=True)
    ap.add_argument('--objects', required=True)
    ap.add_argument('--extra', action='append', default=[],
                    help='SCENE_LABEL=USD_PATH, scenes not in state.csv')
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    objs = args.objects.split(',')
    seen = {}
    with open(args.state, encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            if r.get('usd') and any(r['scene'].startswith(o + '_')
                                    for o in objs):
                seen.setdefault(r['scene'], r['usd'])
    for e in args.extra:
        k, v = e.split('=', 1)
        seen[k] = v
    out = Path(args.out)
    if out.exists():
        raise SystemExit(f'{out} ya existe; no se sobrescribe')
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = [row for sc in sorted(seen) for row in inventory(sc, seen[sc])]
    cols = ['scene', 'prim', 'type', 'active', 'xformOpOrder', 'ignored_ops',
            'size_x', 'size_y', 'size_z', 'center_x', 'center_y',
            'center_z', 'z_min', 'z_max', 'usd']
    with open(out, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    for row in rows:
        print(row['scene'], row['prim'].split('/')[-1], row.get('active'),
              row.get('size_z'), row.get('z_min'), row.get('z_max'),
              ('ignorados: ' + row['ignored_ops']) if row.get('ignored_ops')
              else '')


if __name__ == '__main__':
    main()
