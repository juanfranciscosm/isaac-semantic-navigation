"""
Runs INSIDE Isaac Sim 5.1 (Kit) through

    ~/iniciar_isaac_jazzy.sh --no-window --exec \
        "tools/analysis/isaac_occupancy_map.py --usd <scene.usd> --out <npz>"

2D occupancy of the collision geometry of a scene with the standard Isaac
generator (isaacsim.asset.gen.omap, PhysX overlap queries), for the dense
mapping-pose grid. Read only: the robot (/World/jackal_basic) is
deactivated in the SESSION layer (in memory, never saved) so it does not
appear as an obstacle; the USD on disk is not modified. Several height
slices (robot body and camera band) are generated and stored separately.
Kit does not always exit on post_quit in this mode: the caller stops the
kit process once the npz exists.
"""

import argparse
import asyncio
import json
import sys
import time
import traceback

import carb
import numpy as np
import omni.kit.app
import omni.physx
import omni.timeline
import omni.usd
from pxr import Usd, UsdGeom

p = argparse.ArgumentParser()
p.add_argument('--usd', required=True)
p.add_argument('--out', required=True)
p.add_argument('--cell', type=float, default=0.05)
p.add_argument('--origin', type=float, nargs=2, default=[2.926, 14.13],
               help='Known free point (robot spawn) where the flood fill '
                    'starts.')
p.add_argument('--z', type=float, nargs='+',
               default=[0.08, 0.20, 0.35, 0.50])
args = p.parse_args(sys.argv[1:])


async def run():
    app = omni.kit.app.get_app()
    ctx = omni.usd.get_context()
    meta = {'usd': args.usd, 'cell': args.cell, 'origin': args.origin,
            'z': args.z}
    try:
        from isaacsim.asset.gen.omap.bindings import _omap
        for _ in range(10):
            await app.next_update_async()
        await ctx.open_stage_async(args.usd)
        t0, stable = time.time(), 0
        while stable < 30 and time.time() - t0 < 900:
            await app.next_update_async()
            _, loaded, total = ctx.get_stage_loading_status()
            stable = stable + 1 if (total == 0 or loaded >= total) else 0
        stage = ctx.get_stage()
        with Usd.EditContext(stage, stage.GetSessionLayer()):
            stage.GetPrimAtPath('/World/jackal_basic').SetActive(False)
        for _ in range(60):
            await app.next_update_async()
        cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(),
                                  [UsdGeom.Tokens.default_])
        box = cache.ComputeWorldBound(
            stage.GetPrimAtPath('/World/Warehouse_Empty_small_realtime')
        ).ComputeAlignedRange()
        lo, hi = box.GetMin(), box.GetMax()
        meta['warehouse_bbox'] = [list(lo), list(hi)]
        timeline = omni.timeline.get_timeline_interface()
        timeline.play()
        for _ in range(20):
            await app.next_update_async()
        physx = omni.physx.get_physx_interface()
        gen = _omap.Generator(physx, ctx.get_stage_id())
        out = {}
        ox, oy = args.origin
        for z in args.z:
            gen.update_settings(args.cell, 4, 5, 6)
            # bounds relative to the origin; z band of 0 = slice at z
            gen.set_transform((ox, oy, z),
                              (lo[0] - ox, lo[1] - oy, 0),
                              (hi[0] - ox, hi[1] - oy, 0))
            await app.next_update_async()
            gen.generate2d()
            await app.next_update_async()
            dims = list(gen.get_dimensions())
            buf = np.array(gen.get_buffer(), dtype=np.uint8)
            occ = np.array(gen.get_occupied_positions(), dtype=np.float32)
            key = f'z{int(round(z * 100)):03d}'
            out[key + '_buffer'] = buf
            out[key + '_dims'] = np.array(dims)
            out[key + '_occupied_xy'] = occ.reshape(-1, 3)[:, :2] \
                if occ.size else np.zeros((0, 2), np.float32)
            out[key + '_min'] = np.array(list(gen.get_min_bound()))
            out[key + '_max'] = np.array(list(gen.get_max_bound()))
            carb.log_warn(f'[omap] z={z} dims={dims} occupied={len(occ)}')
        timeline.stop()
        np.savez_compressed(args.out, meta=json.dumps(meta), **out)
        carb.log_warn(f'[omap] wrote {args.out}')
    except Exception as e:  # noqa
        meta['error'] = f'{e}\n{traceback.format_exc()}'
        with open(args.out + '.error.json', 'w') as f:
            json.dump(meta, f, indent=1, default=str)
        carb.log_error(meta['error'])
    app.post_quit()


asyncio.ensure_future(run())
