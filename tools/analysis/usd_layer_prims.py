#!/usr/bin/env python3
"""
World position of every prim with an xformOp:translate in ONE USD layer,
composing only the translate / Z rotation / scale of its ancestors inside
that same layer (pxr.Sdf, no stage composition: no asset resolution, no
Omniverse cache access). Used on the cached Simple_Warehouse warehouse.usd
(the scene places it at identity under /World/Warehouse_Empty_small_realtime)
to name the props under a VLMaps instance. Needs the pxr of Isaac Sim:

    E=~/isaacsim_5.1/extscache/omni.usd.libs-1.0.1+69cbf6ad.lx64.r.cp311
    PYTHONPATH=$E LD_LIBRARY_PATH=$E/bin:$E/lib ~/isaacsim_5.1/python.sh \
        tools/analysis/usd_layer_prims.py --layer <usd> --out <yaml>
"""

import argparse
import math

import yaml
from pxr import Gf, Sdf


def local(spec):
    a = spec.attributes
    t = a.get('xformOp:translate')
    t = Gf.Vec3d(t.default) if t and t.default is not None else Gf.Vec3d(0)
    rz = 0.0
    for k in ('xformOp:rotateXYZ', 'xformOp:rotateZYX'):
        if a.get(k) and a[k].default is not None:
            rz = float(a[k].default[2])
    sc = a.get('xformOp:scale')
    sc = Gf.Vec3d(sc.default) if sc and sc.default is not None \
        else Gf.Vec3d(1)
    return t, rz, sc


def world(layer, path):
    x = Gf.Vec3d(0)
    p = path
    while p != Sdf.Path.absoluteRootPath:
        spec = layer.GetPrimAtPath(p)
        if spec:
            t, rz, sc = local(spec)
            c, s = math.cos(math.radians(rz)), math.sin(math.radians(rz))
            x = Gf.Vec3d(x[0] * sc[0], x[1] * sc[1], x[2] * sc[2])
            x = Gf.Vec3d(c * x[0] - s * x[1], s * x[0] + c * x[1], x[2]) + t
        p = p.GetParentPath()
    return x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--layer', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    layer = Sdf.Layer.OpenAsAnonymous(args.layer)
    out = []

    def visit(path):
        if not path.IsPrimPath():
            return
        spec = layer.GetPrimAtPath(path)
        if spec.attributes.get('xformOp:translate') is None:
            return
        w = world(layer, path)
        out.append({'path': str(path),
                    'world': [round(float(v), 3) for v in w]})
    layer.Traverse('/', visit)
    with open(args.out, 'w', encoding='utf-8') as f:
        yaml.safe_dump({'layer': args.layer, 'prims': out}, f,
                       sort_keys=False)
    print(len(out), args.out)


if __name__ == '__main__':
    main()
