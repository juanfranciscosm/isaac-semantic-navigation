#!/usr/bin/env python3
"""
Capture-only override of the robot in a RUNTIME COPY of a scene USD
(decision of 2026-11-27, see config.CAPTURE_ROBOT_OVERRIDE_SCENES).

Sets every authored attribute of the /World/jackal_basic subtree of
--dst (a byte copy of --src made by steps.capture_usd_copy) to the value
it has in --reference (the I0 USD of the same family). Nothing else is
edited. Afterwards it verifies, and fails otherwise, that
  - dst differs from src ONLY in those robot attributes (lights,
    occluders, render settings and every other spec untouched),
  - the robot subtree of dst is identical to the one of the reference.
The original USDs are only read. Needs the pxr of Isaac Sim:

    PYTHONPATH=$E LD_LIBRARY_PATH=$E/bin:$E/lib ~/isaacsim_5.1/python.sh \
        usd_capture_override.py --src S --reference R --dst D --report J
"""

import argparse
import json
import sys

from pxr import Sdf

ROBOT = '/World/jackal_basic'


def specs(layer, root=None):
    """{path: (kind, value)} of every attribute / prim / relationship."""
    out = {}

    def visit(path):
        if root and not str(path).startswith(root):
            return
        spec = layer.GetObjectAtPath(path)
        if isinstance(spec, Sdf.AttributeSpec):
            ts = {t: repr(layer.QueryTimeSample(path, t))
                  for t in layer.ListTimeSamplesForPath(path)}
            out[str(path)] = ('attr', repr(spec.default), repr(ts),
                              str(spec.typeName))
        elif isinstance(spec, Sdf.RelationshipSpec):
            out[str(path)] = ('rel', repr(list(
                spec.targetPathList.GetAddedOrExplicitItems())))
        elif isinstance(spec, Sdf.PrimSpec):
            info = {k: repr(spec.GetInfo(k)) for k in spec.ListInfoKeys()
                    if k not in ('properties', 'primChildren')}
            out[str(path)] = ('prim', repr(sorted(info.items())))
    layer.Traverse(root or '/', visit)
    return out


def diff(a, b):
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--reference', required=True)
    ap.add_argument('--dst', required=True)
    ap.add_argument('--report', required=True)
    args = ap.parse_args()

    src = Sdf.Layer.OpenAsAnonymous(args.src)
    ref = Sdf.Layer.OpenAsAnonymous(args.reference)
    dst = Sdf.Layer.FindOrOpen(args.dst)
    if dst is None:
        raise SystemExit(f'No se pudo abrir {args.dst}')
    if diff(specs(src), specs(dst)):
        raise SystemExit('La copia no es idéntica al original')

    rs, rr = specs(src, ROBOT), specs(ref, ROBOT)
    robot_diff = diff(rs, rr)
    changed, unhandled = [], []
    for path in robot_diff:
        a, b = rs.get(path), rr.get(path)
        if a is None or b is None or a[0] != 'attr' or b[0] != 'attr' \
                or a[2] != b[2] or a[3] != b[3]:
            unhandled.append(path)
            continue
        ref_attr = ref.GetAttributeAtPath(path)
        dst.GetAttributeAtPath(path).default = ref_attr.default
        changed.append({'path': path, 'original': a[1], 'reference': b[1]})
    if unhandled:
        raise SystemExit(f'Diferencias del robot no soportadas: {unhandled}')
    dst.Save()

    dst = Sdf.Layer.OpenAsAnonymous(args.dst)
    d_all = diff(specs(src), specs(dst))
    expected = sorted(c['path'] for c in changed)
    robot_vs_ref = diff(specs(dst, ROBOT), rr)
    non_robot_src_vs_ref = [p for p in diff(specs(src), specs(ref))
                            if not p.startswith(ROBOT)]
    report = {
        'src': args.src, 'reference': args.reference, 'dst': args.dst,
        'changed_attributes': changed,
        'dst_vs_src_differences': d_all,
        'dst_robot_vs_reference_differences': robot_vs_ref,
        # what still differs from the I0 (lights, occluders, render
        # product names): kept as in the original scene
        'non_robot_differences_kept_from_src': non_robot_src_vs_ref,
        'ok': d_all == expected and not robot_vs_ref,
    }
    with open(args.report, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=1)
    print(json.dumps({k: report[k] for k in ('ok', 'changed_attributes')},
                     indent=1))
    sys.exit(0 if report['ok'] else 2)


if __name__ == '__main__':
    main()
