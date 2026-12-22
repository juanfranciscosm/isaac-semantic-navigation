#!/usr/bin/env python3
"""
Runtime copy of a scene USD for the definitive run (2026-12-09). The
original USD is only read; --dst is a byte copy of --src with, at most:

  --label NAME --prims /World/A,/World/B
      the semantic label that Isaac's add_labels(prim, [NAME], 'class')
      writes (UsdSemantics.LabelsAPI, instance `class`): apiSchemas
      prepend 'SemanticsLabelsAPI:class' and token[] semantics:labels:class
      = [NAME] on an `over` of each GT entity prim. Five objects (chair,
      computer, door, drinks_machine, medical_bag) carry no label in their
      USD, so /instance_segmentation had no pixels for them.
  --set-float PATH.ATTR=VALUE
      a float attribute (the `lightfix` variant: the main RectLight
      intensity of electrical_panel_I25 -> 3750 and cargo_vehicle_I50 ->
      2500, as in the other I25 / I50 scenes).

Then it verifies, and fails otherwise, that dst differs from src ONLY in
those specs, that the label / value read back is the requested one and
that the set of relative asset paths is unchanged (the caller puts a
`rover` symlink next to dst so ./rover/graphs_diff_drive.usd resolves as
in the original). Needs the pxr of Isaac Sim:

    PYTHONPATH=$E LD_LIBRARY_PATH=$E/bin:$E/lib ~/isaacsim_5.1/python.sh \
        usd_runtime_variant.py --src S --dst D --report J [...]
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

from pxr import Sdf, UsdUtils


def stable(value):
    """Content representation (repr of a ListOp is its memory address)."""
    if hasattr(value, 'GetAddedOrExplicitItems'):
        return repr((value.isExplicit, list(value.explicitItems),
                     list(value.prependedItems), list(value.appendedItems),
                     list(value.deletedItems), list(value.addedItems),
                     list(value.orderedItems)))
    if isinstance(value, dict):
        return repr(sorted((k, stable(v)) for k, v in value.items()))
    return repr(value)


def specs(layer):
    """{path: content} of every attribute / prim / relationship spec, plus
    the layer metadata (render settings live in customLayerData)."""
    out = {'<layer>': stable({k: layer.pseudoRoot.GetInfo(k)
                              for k in layer.pseudoRoot.ListInfoKeys()
                              if k not in ('primChildren',)})}

    def visit(path):
        spec = layer.GetObjectAtPath(path)
        if isinstance(spec, Sdf.AttributeSpec):
            ts = {t: stable(layer.QueryTimeSample(path, t))
                  for t in layer.ListTimeSamplesForPath(path)}
            info = {k: stable(spec.GetInfo(k)) for k in spec.ListInfoKeys()}
            out[str(path)] = ('attr', stable(info), repr(sorted(ts.items())))
        elif isinstance(spec, Sdf.RelationshipSpec):
            out[str(path)] = ('rel', stable(spec.targetPathList))
        elif isinstance(spec, Sdf.PrimSpec):
            info = {k: stable(spec.GetInfo(k)) for k in spec.ListInfoKeys()
                    if k not in ('properties', 'primChildren')}
            out[str(path)] = ('prim', repr(sorted(info.items())))
    layer.Traverse('/', visit)
    return out


def diff(a, b):
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))

LABEL_SCHEMA = 'SemanticsLabelsAPI:class'
LABEL_ATTR = 'semantics:labels:class'


def relative_assets(layer):
    found = set()

    def cb(path):
        if path and not path.startswith(('omniverse:', 'http', '/')):
            found.add(path)
        return path
    UsdUtils.ModifyAssetPaths(layer, cb)
    return sorted(found)


def add_label(layer, prim_path, label):
    """Same specs as add_labels(prim, [label], instance_name='class')."""
    spec = layer.GetPrimAtPath(prim_path)
    if spec is None:
        spec = Sdf.CreatePrimInLayer(layer, prim_path)
        spec.specifier = Sdf.SpecifierOver
    schemas = spec.GetInfo('apiSchemas') if spec.HasInfo('apiSchemas') \
        else Sdf.TokenListOp()
    items = list(schemas.prependedItems)
    if LABEL_SCHEMA not in items and \
            LABEL_SCHEMA not in list(schemas.explicitItems):
        items.append(LABEL_SCHEMA)
        schemas.prependedItems = items
        spec.SetInfo('apiSchemas', schemas)
    attr = spec.attributes.get(LABEL_ATTR)
    if attr is None:
        attr = Sdf.AttributeSpec(spec, LABEL_ATTR,
                                 Sdf.ValueTypeNames.TokenArray,
                                 Sdf.VariabilityUniform)
    attr.default = [label]
    return [str(prim_path), f'{prim_path}.{LABEL_ATTR}']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--dst', required=True)
    ap.add_argument('--report', required=True)
    ap.add_argument('--label', default='')
    ap.add_argument('--prims', default='')
    ap.add_argument('--set-float', action='append', default=[])
    args = ap.parse_args()

    dst_path = Path(args.dst)
    if dst_path.exists():
        raise SystemExit(f'{dst_path} ya existe: no se sobrescribe')
    shutil.copyfile(args.src, dst_path)

    src = Sdf.Layer.OpenAsAnonymous(args.src)
    dst = Sdf.Layer.FindOrOpen(str(dst_path))
    if diff(specs(src), specs(dst)):
        raise SystemExit('La copia no es idéntica al original')

    touched, changes = set(), []
    if args.label:
        for prim in [p for p in args.prims.split(',') if p]:
            for p in add_label(dst, Sdf.Path(prim), args.label):
                touched.add(p)
            changes.append({'prim': prim, 'label': args.label})
    for item in args.set_float:
        path, value = item.split('=')
        attr = dst.GetAttributeAtPath(path)
        before = attr.default if attr is not None else None
        if attr is None:
            prim_path, name = path.rsplit('.', 1)
            spec = dst.GetPrimAtPath(prim_path) or Sdf.CreatePrimInLayer(
                dst, prim_path)
            if not spec.specifier:
                spec.specifier = Sdf.SpecifierOver
            attr = Sdf.AttributeSpec(spec, name, Sdf.ValueTypeNames.Float)
            touched.add(prim_path)
        attr.default = float(value)
        touched.add(path)
        changes.append({'attr': path, 'before': before,
                        'after': float(value)})
    dst.Save()

    dst = Sdf.Layer.OpenAsAnonymous(str(dst_path))
    differences = diff(specs(src), specs(dst))
    unexpected = [p for p in differences if p not in touched]
    readback = []
    for c in changes:
        if 'label' in c:
            a = dst.GetAttributeAtPath(f'{c["prim"]}.{LABEL_ATTR}')
            schemas = dst.GetPrimAtPath(c['prim']).GetInfo('apiSchemas')
            readback.append(list(a.default) == [c['label']] and
                            LABEL_SCHEMA in schemas.GetAddedOrExplicitItems())
        else:
            readback.append(
                abs(dst.GetAttributeAtPath(c['attr']).default
                    - c['after']) < 1e-6)
    rel_src, rel_dst = relative_assets(src), relative_assets(dst)
    report = {
        'src': args.src, 'dst': str(dst_path), 'changes': changes,
        'dst_vs_src_differences': differences,
        'unexpected_differences': unexpected,
        'readback_ok': all(readback),
        'relative_assets_src': rel_src, 'relative_assets_dst': rel_dst,
        'ok': (not unexpected and all(readback) and bool(changes)
               and rel_src == rel_dst),
    }
    with open(args.report, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=1, default=str)
    print(json.dumps({k: report[k] for k in ('ok', 'changes')}, indent=1,
                     default=str))
    sys.exit(0 if report['ok'] else 2)


if __name__ == '__main__':
    main()
