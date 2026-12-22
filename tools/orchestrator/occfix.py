#!/usr/bin/env python3
"""
"occfix": corrected occluder for the scenes whose occluder does not match
their condition (config.OCCFIX), as runtime copies; the original USDs are
only read. Approved by the author on 2026-12-11 (the 2026-12-10 proposal is
archived in runtime_usd/occfix_proposal_v1/).

The rule is the one every correctly scaled occlusion scene follows (7
objects x O20/O50/O80, and the src/ versions of extinguisher O50/O80 and
electrical_panel O50/O80), checked here against all of them:

    for each GT instance i of the object (evaluation/config/
    <object>_ground_truth.yaml, isaac_sim_entity_bounds), at occlusion
    level L (O20 = 0.20, O50 = 0.50, O80 = 0.80) the occluder is an
    axis-aligned box with
      x, y extent = the GT bounds of i (footprint of the object),
      z from zmin_i - 0.05 m  to  zmin_i + L * (zmax_i - zmin_i).

So the box hides the lower L fraction of the object's height (plus 5 cm
below its base). Nothing is tuned per scene or from results.

Object height (author's clarification, 2026-12-11): the height is the one of
the object itself. For electrical_panel the GT entity SM_FuseBox_24 is a
single mesh that also contains the conduit running down to the floor; the
author had counted it by mistake. Here its bounds are the panel box only:
the mesh (world space, dumped from Isaac by prim_bounds.py --mesh-dump) is
split into connected components and the component that reaches the GT zmin
(the floor, within 1 cm), the conduit, is left out. The footprint does not
change (the conduit lies inside it); zmin goes from 0.000 to the panel box
bottom. Applied to O20, O50 and O80 of the panel alike (object_bounds.csv).

In each copy the scene's own occluder Cube prims (same prim paths, same
material) get xformOpOrder = [translate, scale] with the rule's box
(Cube size 1); an xformOp:transform, if any, is removed. The copy is
verified spec by spec: only those attributes differ from the source.

Run with the Isaac Sim USD libs (pxr) and python.sh:

    LIB=<config.ISAAC_USD_LIBS>; PYTHONPATH=$LIB \
    LD_LIBRARY_PATH=$LIB/bin:$LIB/lib bash ~/isaacsim_5.1/python.sh \
        tools/orchestrator/occfix.py [--check-only]

Outputs (never overwritten):
  evaluation/automation/runtime_usd/occfix/<scene>/warehouse_<scene>.usd
      (+ relative rover symlink, as the other runtime copies)
  evaluation/automation/runtime_usd/occfix/manifest.csv
  evaluation/automation/runtime_usd/occfix/rule_check.csv   (every occluder
      of every O scene: footprint/base error and implied level L)
  evaluation/automation/runtime_usd/occfix/proposal.csv     (the boxes)
  evaluation/automation/runtime_usd/occfix/object_bounds.csv (bounds used)

--export-src writes each verified copy, byte for byte, as a NEW file
src/isaac_indoor/isaac_description/isaac_description/
warehouse_<scene>_occfix.usd (originals untouched; refuses to overwrite) and
README_occfix.md (what changed in each one, md5).
"""

import argparse
import csv
import json
import os
import shutil
import sys
from collections import defaultdict
from pathlib import Path

import yaml
from pxr import Gf, Sdf, Vt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import config  # noqa: E402
import scenes as scenes_mod  # noqa: E402
from usd_runtime_variant import diff, specs  # noqa: E402

OUT = config.RUNTIME_USD_DIR / 'occfix'
ROOTS = ['/World/Occluders', '/World/BenchmarkOccluders']
LEVEL = {'O20': 0.20, 'O50': 0.50, 'O80': 0.80}
BELOW = 0.05


MESH_DUMP = {'electrical_panel': (
    config.AUTOMATION / 'diagnostics' / 'prim_bounds'
    / 'electrical_panel_SM_FuseBox_24_mesh.json')}
FLOOR_TOL = 0.01


def gt_bounds(obj):
    gt = yaml.safe_load(open(config.EVALUATION / 'config'
                             / f'{obj}_ground_truth.yaml', encoding='utf-8'))
    return {name: dict(i['bounds']) for name, i in gt['instances'].items()}


def without_floor_component(mesh, gt_zmin):
    """Bounds of a mesh without its connected component(s) that reach the
    GT zmin (electrical_panel: the conduit down to the floor)."""
    pts, counts, idx = mesh['points'], mesh['counts'], mesh['indices']
    parent = list(range(len(pts)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        a, b = find(a), find(b)
        if a != b:
            parent[a] = b
    k = 0
    for c in counts:
        face = idx[k:k + c]
        k += c
        for v in face[1:]:
            union(face[0], v)
    same = defaultdict(list)      # split vertices (normals/UVs) are one
    for i, p in enumerate(pts):
        same[tuple(round(x, 5) for x in p)].append(i)
    for vs in same.values():
        for v in vs[1:]:
            union(vs[0], v)
    comps = defaultdict(list)
    for i in range(len(pts)):
        comps[find(i)].append(pts[i])
    keep = [c for c in comps.values()
            if min(p[2] for p in c) > gt_zmin + FLOOR_TOL]
    dropped = len(comps) - len(keep)
    allp = [p for c in keep for p in c]
    lo = [min(p[k] for p in allp) for k in range(3)]
    hi = [max(p[k] for p in allp) for k in range(3)]
    return lo, hi, dropped, len(comps)


def gt_instances(obj):
    """Object bounds used by the rule: the GT bounds, except electrical_panel
    (panel box only, conduit left out; see the module docstring)."""
    inst = gt_bounds(obj)
    if obj in MESH_DUMP:
        meshes = json.load(open(MESH_DUMP[obj], encoding='utf-8'))
        if len(inst) != 1 or len(meshes) != 1:
            raise SystemExit(f'{obj}: se esperaba 1 instancia y 1 malla')
        name = next(iter(inst))
        b = inst[name]
        lo, hi, dropped, n = without_floor_component(meshes[0], b['zmin'])
        if dropped != 1:
            raise SystemExit(f'{obj}: {dropped} componentes en el suelo')
        foot = max(abs(lo[0] - b['xmin']), abs(hi[0] - b['xmax']),
                   abs(lo[1] - b['ymin']), abs(hi[1] - b['ymax']))
        if foot > 0.005 or abs(hi[2] - b['zmax']) > 0.005:
            raise SystemExit(f'{obj}: la caja no coincide con el GT en '
                             f'huella/zmax ({foot:.4f} m)')
        b = dict(b, zmin=lo[2])
        inst[name] = b
    return inst


def rule_box(b, level):
    z0 = b['zmin'] - BELOW
    z1 = b['zmin'] + level * (b['zmax'] - b['zmin'])
    return ((b['xmin'] + b['xmax']) / 2, (b['ymin'] + b['ymax']) / 2,
            (z0 + z1) / 2), (b['xmax'] - b['xmin'], b['ymax'] - b['ymin'],
                             z1 - z0)


def matrix(attrs, order):
    m = Gf.Matrix4d(1.0)
    for op in order:
        v = attrs.get(op)
        if op.startswith('xformOp:translate'):
            t = Gf.Matrix4d(1.0).SetTranslate(Gf.Vec3d(*v))
        elif op.startswith('xformOp:scale'):
            t = Gf.Matrix4d(1.0).SetScale(Gf.Vec3d(*v))
        elif op.startswith('xformOp:transform'):
            t = Gf.Matrix4d(v)
        elif op.startswith('xformOp:orient'):
            t = Gf.Matrix4d(1.0).SetRotate(Gf.Rotation(Gf.Quatd(
                v.GetReal(), Gf.Vec3d(v.GetImaginary()))))
        else:
            raise ValueError(f'op no soportado: {op}')
        m = t * m
    return m


def occluders(layer):
    """[(prim spec, (lo, hi))] of the Cube occluders of a layer."""
    out = []
    for root in ROOTS:
        prim = layer.GetPrimAtPath(root)
        if not prim:
            continue
        for ch in prim.nameChildren:
            if ch.typeName != 'Cube':
                continue
            attrs = {a.name: a.default for a in ch.attributes}
            order = [str(x) for x in (attrs.get('xformOpOrder') or [])]
            size = float(attrs.get('size') or 2.0)
            m = matrix(attrs, order)
            pts = [m.Transform(Gf.Vec3d(sx, sy, sz) * size / 2)
                   for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
            lo = [min(p[k] for p in pts) for k in range(3)]
            hi = [max(p[k] for p in pts) for k in range(3)]
            out.append((ch, (lo, hi)))
    return out


def match(lo, hi, inst):
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    return min(inst, key=lambda n: (
        ((inst[n]['xmin'] + inst[n]['xmax']) / 2 - cx) ** 2
        + ((inst[n]['ymin'] + inst[n]['ymax']) / 2 - cy) ** 2))


def check_rows():
    """Every occluder of every O scene (USD used in the runs, plus the
    src/ version when it differs) against the rule."""
    rows = []
    for scene in scenes_mod.all_scenes():
        if not scene.condition.startswith('O'):
            continue
        inst = gt_instances(scene.object_name)
        srcs = []
        if scene.original_usd is not None:
            srcs.append(('usada', scene.original_usd))
        src = config.SCENE_SOURCE_DIR / f'warehouse_{scene.name}.usd'
        if src.is_file() and (not srcs or src != srcs[0][1]):
            srcs.append(('src', src))
        for which, path in srcs:
            layer = Sdf.Layer.FindOrOpen(str(path))   # keep it alive
            for ch, (lo, hi) in occluders(layer):
                n = match(lo, hi, inst)
                b = inst[n]
                level = (hi[2] - b['zmin']) / (b['zmax'] - b['zmin'])
                rows.append({
                    'scene': scene.name, 'usd': which, 'path': str(path),
                    'prim': str(ch.path), 'instance': n,
                    'nominal_L': LEVEL[scene.condition],
                    'implied_L': round(level, 4),
                    'base_err_m': round(lo[2] - (b['zmin'] - BELOW), 4),
                    'footprint_err_m': round(max(
                        abs(lo[0] - b['xmin']), abs(hi[0] - b['xmax']),
                        abs(lo[1] - b['ymin']), abs(hi[1] - b['ymax'])), 4),
                    'height_m': round(hi[2] - lo[2], 4),
                    'ok': abs(level - LEVEL[scene.condition]) < 0.01})
    return rows


def build(scene):
    src = scene.original_usd
    dst = config.runtime_usd_path('occfix', scene.name)
    if dst.exists():
        raise SystemExit(f'{dst} ya existe; no se reconstruye')
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    link = dst.parent / 'rover'
    if not link.exists():
        link.symlink_to(os.path.relpath(config.SCENE_SOURCE_DIR / 'rover',
                                        dst.parent), target_is_directory=True)
    inst = gt_instances(scene.object_name)
    level = LEVEL[scene.condition]
    layer = Sdf.Layer.FindOrOpen(str(dst))
    before = specs(Sdf.Layer.FindOrOpen(str(src)))
    touched, boxes = set(), []
    for ch, (lo, hi) in occluders(layer):
        if float(ch.attributes['size'].default) != 1.0:
            raise SystemExit(f'{ch.path}: size != 1')
        n = match(lo, hi, inst)
        (cx, cy, cz), (sx, sy, sz) = rule_box(inst[n], level)
        p = ch.path
        if 'xformOp:transform' in ch.attributes:
            ch.RemoveProperty(ch.attributes['xformOp:transform'])
            touched.add(f'{p}.xformOp:transform')
        for name, typ, val in (
                ('xformOp:translate', Sdf.ValueTypeNames.Double3,
                 Gf.Vec3d(cx, cy, cz)),
                ('xformOp:scale', Sdf.ValueTypeNames.Float3,
                 Gf.Vec3f(sx, sy, sz))):
            a = ch.attributes.get(name) or Sdf.AttributeSpec(ch, name, typ)
            a.default = val
            touched.add(f'{p}.{name}')
        ch.attributes['xformOpOrder'].default = Vt.TokenArray(
            ['xformOp:translate', 'xformOp:scale'])
        touched.add(f'{p}.xformOpOrder')
        boxes.append({'scene': scene.name, 'prim': str(p), 'instance': n,
                      'level': level, 'center': (cx, cy, cz),
                      'size': (sx, sy, sz)})
    layer.Save()
    after = specs(Sdf.Layer.FindOrOpen(str(dst)))
    changed = set(diff(before, after))
    if not changed <= touched:
        raise SystemExit(f'{scene.name}: cambios inesperados '
                         f'{sorted(changed - touched)}')
    # read back
    readback = Sdf.Layer.FindOrOpen(str(dst))
    for (ch, (lo, hi)), box in zip(occluders(readback), boxes):
        exp_lo = [c - s / 2 for c, s in zip(box['center'], box['size'])]
        if max(abs(a - b) for a, b in zip(lo, exp_lo)) > 1e-4:
            raise SystemExit(f'{ch.path}: lectura no coincide con la regla')
        box['z_min'], box['z_max'] = lo[2], hi[2]
    return src, dst, sorted(changed), boxes


def write_csv(path, data):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)


def object_bounds_rows():
    rows = []
    for obj in sorted({s.split('_O')[0] for s in config.OCCFIX}):
        gt, used = gt_bounds(obj), gt_instances(obj)
        for n in gt:
            rows.append({'object': obj, 'instance': n,
                         'gt_zmin': round(gt[n]['zmin'], 4),
                         'gt_zmax': round(gt[n]['zmax'], 4),
                         'used_zmin': round(used[n]['zmin'], 4),
                         'used_zmax': round(used[n]['zmax'], 4),
                         'height_m': round(used[n]['zmax']
                                           - used[n]['zmin'], 4),
                         'note': ('caja del panel sin el conducto'
                                  if obj in MESH_DUMP else 'bounds GT')})
    return rows


SRC_README = config.SCENE_SOURCE_DIR / 'README_occfix.md'


def export_src():
    """Copy each verified runtime copy to src/ as warehouse_<s>_occfix.usd
    and write README_occfix.md (never overwrites)."""
    manifest = list(csv.DictReader(open(OUT / 'manifest.csv',
                                        encoding='utf-8')))
    boxes = defaultdict(list)
    for b in csv.DictReader(open(OUT / 'proposal.csv', encoding='utf-8')):
        boxes[b['scene']].append(b)
    bounds = {(b['object'], b['instance']): b for b in
              csv.DictReader(open(OUT / 'object_bounds.csv',
                                  encoding='utf-8'))}
    targets = [config.SCENE_SOURCE_DIR / f'warehouse_{m["scene"]}_occfix.usd'
               for m in manifest]
    for t in targets + [SRC_README]:
        if t.exists():
            raise SystemExit(f'{t} ya existe; no se sobrescribe')
    lines = ['# Escenas con oclusor corregido (occfix)', '',
             'Archivos NUEVOS; los USD originales no se modifican. Cada '
             '`warehouse_<escena>_occfix.usd` es una copia byte a byte del '
             'USD usado en las corridas (columna Fuente) en la que solo '
             'cambia el oclusor: los prims Cube de /World/Occluders (mismas '
             'rutas y material) pasan a xformOpOrder = [translate, scale] con '
             'la caja de la regla, y se elimina xformOp:transform si lo había. '
             'Verificado spec a spec (tools/orchestrator/occfix.py).', '',
             'Regla: para cada instancia GT, caja con la huella x, y del '
             'objeto y z de zmin − 0.05 m a zmin + L·(zmax − zmin), con '
             'L = 0.20 / 0.50 / 0.80. Altura del objeto = la del objeto '
             'mismo; en electrical_panel solo la caja del panel, sin el '
             'conducto que baja al suelo (aclaración del autor, '
             '2026-12-11), igual en O20, O50 y O80.', '',
             '| Escena | Fuente (md5) | Oclusor anterior → corregido | '
             'md5 del archivo nuevo |', '|---|---|---|---|']
    for m, t in zip(manifest, targets):
        src_run = Path(m['dst']).expanduser()
        shutil.copyfile(src_run, t)
        md5 = scenes_mod.md5sum(t)
        if md5 != m['dst_md5']:
            raise SystemExit(f'{t}: md5 distinto de la copia runtime')
        new = '; '.join(
            f'{b["prim"].split("/")[-1]}: z {float(b["z_min"]):.3f}–'
            f'{float(b["z_max"]):.3f} m (alto {float(b["size_z"]):.3f} m, '
            f'L = {float(b["level"]):.2f})' for b in boxes[m['scene']])
        lines.append(f'| {m["scene"]} | `{Path(m["src"]).expanduser().relative_to(config.INDOOR)}` '
                     f'({m["src_md5"]}) | {m["old_occluder"]} → {new} | '
                     f'{md5} |')
    lines += ['', 'Altura del objeto usada:', '',
              '| Objeto | Instancia | zmin GT | zmin usado | zmax | alto |',
              '|---|---|---|---|---|---|']
    for (obj, n), b in sorted(bounds.items()):
        lines.append(f'| {obj} | {n} | {b["gt_zmin"]} | {b["used_zmin"]} | '
                     f'{b["used_zmax"]} | {b["height_m"]} |')
    lines += ['', 'Specs cambiados por escena: evaluation/automation/'
              'runtime_usd/occfix/manifest.csv (columna changes). Las '
              'corridas usan las copias runtime de evaluation/automation/'
              'runtime_usd/occfix/<escena>/, con el mismo md5.', '']
    SRC_README.write_text('\n'.join(lines), encoding='utf-8')
    for t in targets:
        print(f'{t.name}: {scenes_mod.md5sum(t)}')
    print(f'README: {SRC_README}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check-only', action='store_true')
    ap.add_argument('--export-src', action='store_true',
                    help='after the copies are built and checked: write '
                         'them to src/ as warehouse_<scene>_occfix.usd and '
                         'README_occfix.md')
    args = ap.parse_args()
    if args.export_src:
        export_src()
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    rows = check_rows()
    check = OUT / 'rule_check.csv'
    if not check.exists():
        write_csv(check, rows)
    bad = sorted({(r['scene'], r['usd']) for r in rows if not r['ok']})
    good = [r for r in rows if r['ok']]
    print(f'regla: {len(good)}/{len(rows)} oclusores la cumplen; error máx '
          f'base {max(abs(r["base_err_m"]) for r in good):.4f} m, huella '
          f'{max(r["footprint_err_m"] for r in good):.4f} m, nivel '
          f'{max(abs(r["implied_L"] - r["nominal_L"]) for r in good):.4f}')
    for r in rows:
        if not r['ok']:
            print(f'  NO: {r["scene"]:28s} {r["usd"]:5s} '
                  f'{r["prim"].split("/")[-1]:30s} L implícito '
                  f'{r["implied_L"]:.2f} (nominal {r["nominal_L"]:.2f})')
    if args.check_only:
        return 0
    manifest, proposal = OUT / 'manifest.csv', OUT / 'proposal.csv'
    if manifest.exists() or proposal.exists():
        raise SystemExit('manifest/proposal ya existen; no se reconstruye')
    mrows, prows = [], []
    old = defaultdict(list)
    for row in rows:
        if row['usd'] == 'usada':
            old[row['scene']].append(
                f'{row["prim"].split("/")[-1]} alto {row["height_m"]:.3f} m')
    for scene in scenes_mod.parse_scenarios(','.join(config.OCCFIX)):
        src, dst, changed, boxes = build(scene)
        repo_src = config.SCENE_SOURCE_DIR / f'warehouse_{scene.name}.usd'
        vs_src = ''
        if repo_src.resolve() != Path(src).resolve():
            d = sorted(diff(specs(Sdf.Layer.FindOrOpen(str(src))),
                            specs(Sdf.Layer.FindOrOpen(str(repo_src)))))
            vs_src = ' '.join(d)
        mrows.append({'kind': 'occfix', 'scene': scene.name, 'src': str(src),
                      'src_md5': scenes_mod.md5sum(src), 'dst': str(dst),
                      'dst_md5': scenes_mod.md5sum(dst),
                      'old_occluder': ', '.join(old[scene.name]),
                      'changes': ' '.join(changed),
                      'src_vs_repo_src_diff': vs_src})
        for b in boxes:
            prows.append({'scene': b['scene'], 'prim': b['prim'],
                          'instance': b['instance'], 'level': b['level'],
                          'center_x': round(b['center'][0], 4),
                          'center_y': round(b['center'][1], 4),
                          'center_z': round(b['center'][2], 4),
                          'size_x': round(b['size'][0], 4),
                          'size_y': round(b['size'][1], 4),
                          'size_z': round(b['size'][2], 4),
                          'z_min': round(b['z_min'], 4),
                          'z_max': round(b['z_max'], 4)})
        print(f'{scene.name:28s} OK {len(boxes)} oclusor(es), '
              f'{len(changed)} spec(s) cambiados')
    for path, data in ((manifest, mrows), (proposal, prows),
                       (OUT / 'object_bounds.csv', object_bounds_rows())):
        write_csv(path, data)
    print(f'manifest: {manifest}\npropuesta: {proposal}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
