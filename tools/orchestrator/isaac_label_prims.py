"""
Diagnostic-only Kit --exec script (2026-12-02). Five benchmark objects
(chair, computer, door, drinks_machine, medical_bag) carry no semantic
label in their USD, so /instance_segmentation has no pixels for them. For
the diagnostic renders (start_frame_visibility.py --label-unlabelled,
dense_pose_render.py) this script adds, IN MEMORY, a `class` label to the
GT entity prims of the object once the stage has loaded. The USD file is
never saved or modified, and the evaluation sessions never use this script.

    isaac-sim.sh --exec "isaac_boot.py ..." \
                 --exec "isaac_label_prims.py --label chair --prims /World/A,/World/B"
"""

import argparse
import asyncio
import sys
import time

import carb
import omni.kit.app
import omni.usd


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument('--label', required=True)
    ap.add_argument('--prims', required=True, help='comma list')
    ap.add_argument('--timeout-s', type=float, default=1200.0)
    return ap.parse_args(sys.argv[1:])


async def run(args):
    from isaacsim.core.utils.semantics import add_labels
    app = omni.kit.app.get_app()
    paths = [p for p in args.prims.split(',') if p]
    t0 = time.time()
    while time.time() - t0 < args.timeout_s:
        await app.next_update_async()
        stage = omni.usd.get_context().get_stage()
        if stage is None:
            continue
        prims = [stage.GetPrimAtPath(p) for p in paths]
        if all(p and p.IsValid() for p in prims):
            for p in prims:
                add_labels(p, labels=[args.label], instance_name='class')
            carb.log_warn(f'[isaac_label_prims] labelled {paths} as '
                          f'{args.label} (in memory, not saved)')
            return
    carb.log_error(f'[isaac_label_prims] prims not found: {paths}')


asyncio.ensure_future(run(parse_args()))
