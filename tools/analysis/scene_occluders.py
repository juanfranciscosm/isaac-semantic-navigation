#!/usr/bin/env python3
"""
Lists the benchmark occluders of every scene USD (Cube prims under
/World/Occluders and /World/BenchmarkOccluders, size 1 scaled by
xformOp:scale). They have NO collision API, so the PhysX occupancy map
does not see them; the dense pose grid excludes their footprints
explicitly. Read only (pxr.Sdf). Needs the pxr of Isaac Sim:

    E=~/isaacsim_5.1/extscache/omni.usd.libs-1.0.1+69cbf6ad.lx64.r.cp311
    PYTHONPATH=$E LD_LIBRARY_PATH=$E/bin:$E/lib ~/isaacsim_5.1/python.sh \
        tools/analysis/scene_occluders.py --out <yaml>
"""

import argparse
import os
import sys

import yaml
from pxr import Sdf

sys.path.insert(0, os.path.expanduser('~/indoor/tools/orchestrator'))
import scenes  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    out = []
    for s in scenes.all_scenes():
        if s.usd is None:
            continue
        layer = Sdf.Layer.FindOrOpen(str(s.usd))
        for root in ('/World/Occluders', '/World/BenchmarkOccluders'):
            prim = layer.GetPrimAtPath(root)
            if not prim:
                continue
            for c in prim.nameChildren:
                if c.typeName != 'Cube':
                    continue

                def get(name):
                    a = layer.GetAttributeAtPath(f'{c.path}.{name}')
                    return a.default if a else None
                t = get('xformOp:translate')
                sc = get('xformOp:scale') or (1, 1, 1)
                size = get('size') or 2.0     # UsdGeom.Cube default size 2
                hx, hy, hz = (size * k / 2 for k in sc)
                out.append({
                    'scene': s.name, 'prim': str(c.path),
                    'xmin': float(t[0] - hx), 'xmax': float(t[0] + hx),
                    'ymin': float(t[1] - hy), 'ymax': float(t[1] + hy),
                    'zmin': float(t[2] - hz), 'zmax': float(t[2] + hz)})
    with open(args.out, 'w', encoding='utf-8') as f:
        yaml.safe_dump({'occluders': out}, f, sort_keys=False)
    print(f'{len(out)} oclusores -> {args.out}')


if __name__ == '__main__':
    main()
