# Usage: ~/iniciar_isaac_jazzy.sh --no-window --exec "tools/analysis/isaac_render_settings_probe.py --usd <scene.usd> --out <json>"
# Note: Kit does not exit on post_quit in this mode; stop the kit process after the JSON is written.
"""Read-only probe run INSIDE Isaac Sim 5.1 (--exec): opens a scene USD
(no Play), waits for loading, dumps the runtime carb settings related to
exposure / tonemapping / histogram and the camera exposure attributes, and
quits. Changes nothing."""
import argparse
import asyncio
import json
import sys
import time

import carb
import carb.settings
import omni.kit.app
import omni.usd

p = argparse.ArgumentParser()
p.add_argument('--usd', required=True)
p.add_argument('--out', required=True)
args = p.parse_args(sys.argv[1:])

PREFIXES = ['/rtx/post/histogram', '/rtx/post/tonemap', '/rtx/post/autoExposure',
            '/rtx/post/exposure', '/rtx/post/colorcorr', '/rtx/post/colorgrad',
            '/rtx/post/lensFlares', '/rtx/rendermode', '/rtx/post/aa/op',
            '/rtx/directLighting', '/rtx/sceneDb/ambientLightIntensity',
            '/rtx/indirectDiffuse/enabled', '/rtx/pathtracing/spp']


def dump(settings, path):
    v = settings.get(path)
    out = {}
    if isinstance(v, dict):
        def walk(prefix, d):
            for k, x in d.items():
                if isinstance(x, dict):
                    walk(f'{prefix}/{k}', x)
                else:
                    out[f'{prefix}/{k}'] = x
        walk(path, v)
    elif v is not None:
        out[path] = v
    return out


async def run():
    app = omni.kit.app.get_app()
    ctx = omni.usd.get_context()
    res = {'usd': args.usd}
    try:
        for _ in range(10):
            await app.next_update_async()
        await ctx.open_stage_async(args.usd)
        t0, stable = time.time(), 0
        while stable < 30 and time.time() - t0 < 900:
            await app.next_update_async()
            _, loaded, total = ctx.get_stage_loading_status()
            stable = stable + 1 if (total == 0 or loaded >= total) else 0
        for _ in range(120):
            await app.next_update_async()
        s = carb.settings.get_settings()
        settings = {}
        for pre in PREFIXES:
            settings.update(dump(s, pre))
        res['carb'] = {k: (v if isinstance(v, (int, float, str, bool))
                           else str(v)) for k, v in sorted(settings.items())}
        stage = ctx.get_stage()
        cams = {}
        for prim in stage.Traverse():
            if prim.GetTypeName() == 'Camera':
                attrs = {}
                for a in prim.GetAttributes():
                    n = a.GetName()
                    if any(t in n.lower() for t in ('exposure', 'fstop', 'shutter',
                                                    'iso', 'tonemap', 'focal')):
                        attrs[n] = str(a.Get())
                cams[str(prim.GetPath())] = {
                    'apiSchemas': [str(x) for x in prim.GetAppliedSchemas()],
                    'attrs': attrs}
        res['cameras'] = cams
    except Exception as e:  # noqa
        res['error'] = repr(e)
    with open(args.out, 'w') as f:
        json.dump(res, f, indent=1, default=str)
    carb.log_warn(f'[exposure_probe] wrote {args.out}')
    app.post_quit()


asyncio.ensure_future(run())
