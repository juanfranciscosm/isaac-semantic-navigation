"""
Diagnostic-only Kit --exec script (2026-12-11): once the stage has loaded
(remote assets resolved by Kit), writes the world-aligned bounds of a prim
and of every descendant with geometry to a JSON file. Read-only: the stage
is never saved.

    isaac-sim.sh --exec "isaac_boot.py ..." \
                 --exec "isaac_prim_bounds.py --prim /World/A --out b.json"
"""

import argparse
import asyncio
import json
import sys
import time

import carb
import omni.kit.app
import omni.usd


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prim', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--timeout-s', type=float, default=1200.0)
    ap.add_argument('--mesh-dump', default=None,
                    help='also write, for every Mesh under the prim, its '
                         'world-space points and face topology (JSON)')
    return ap.parse_args(sys.argv[1:])


async def run(args):
    from pxr import Usd, UsdGeom
    app = omni.kit.app.get_app()
    t0 = time.time()
    while time.time() - t0 < args.timeout_s:
        await app.next_update_async()
        stage = omni.usd.get_context().get_stage()
        if stage is None:
            continue
        root = stage.GetPrimAtPath(args.prim)
        if not (root and root.IsValid()):
            continue
        cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(),
                                  ['default', 'render'])
        rows = []
        for p in Usd.PrimRange(root):
            r = cache.ComputeWorldBound(p).ComputeAlignedRange()
            if r.IsEmpty():
                continue
            rows.append({'path': str(p.GetPath()),
                         'type': p.GetTypeName(),
                         'min': list(r.GetMin()), 'max': list(r.GetMax())})
        if args.mesh_dump:
            xf = UsdGeom.XformCache(Usd.TimeCode.Default())
            meshes = []
            for p in Usd.PrimRange(root):
                if not p.IsA(UsdGeom.Mesh):
                    continue
                m = UsdGeom.Mesh(p)
                w = xf.GetLocalToWorldTransform(p)
                pts = [list(w.Transform(v)) for v in m.GetPointsAttr().Get()]
                meshes.append({
                    'path': str(p.GetPath()), 'points': pts,
                    'counts': list(m.GetFaceVertexCountsAttr().Get()),
                    'indices': list(m.GetFaceVertexIndicesAttr().Get())})
            with open(args.mesh_dump, 'w', encoding='utf-8') as f:
                json.dump(meshes, f)
        with open(args.out, 'w', encoding='utf-8') as f:
            json.dump(rows, f, indent=1)
        carb.log_warn(f'[isaac_prim_bounds] {len(rows)} prims -> {args.out}')
        return
    carb.log_error(f'[isaac_prim_bounds] prim not found: {args.prim}')


asyncio.ensure_future(run(parse_args()))
