"""
Startup script executed INSIDE Isaac Sim 5.1 (Kit Python) through

    isaac-sim.sh [--no-window] --exec "isaac_boot.py --usd X --ready-file R --quit-file Q"

It replaces the manual GUI procedure of README_VLMAPS_60_MAPS §6-§9:
open the scene USD, wait until it (and its S3 payloads) are loaded, press
Play, and keep the simulation running until the orchestrator requests a
shutdown by creating the quit file. Render settings, camera resolution
and the scene itself are NOT modified: the same Kit experience as the
GUI is used, only the USD is opened and the timeline played.

The ROS 2 bridge and simulation_interfaces (isaacsim.ros2.sim_control)
are enabled by ~/iniciar_isaac_jazzy.sh, exactly as in the GUI session.
"""

import argparse
import asyncio
import json
import os
import sys
import time
import traceback

import carb
import omni.kit.app
import omni.timeline
import omni.usd


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('--usd', required=True)
    parser.add_argument('--ready-file', required=True)
    parser.add_argument('--quit-file', required=True)
    parser.add_argument(
        '--settle-updates', type=int, default=120,
        help='App updates after the stage is loaded and before Play '
             '(lets materials/shaders finish compiling).')
    parser.add_argument('--load-timeout-s', type=float, default=900.0)
    parser.add_argument(
        '--no-play', action='store_true',
        help='Open the stage but do not press Play (diagnostics).')
    return parser.parse_args(sys.argv[1:])


def write_json(path, data):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


async def run(args):
    app = omni.kit.app.get_app()
    context = omni.usd.get_context()
    timeline = omni.timeline.get_timeline_interface()

    status = {
        'pid': os.getpid(),
        'usd': args.usd,
        'phase': 'starting',
        'wall_start': time.time(),
    }

    try:
        for _ in range(10):
            await app.next_update_async()

        carb.log_warn(f'[isaac_boot] Opening stage {args.usd}')
        result = await context.open_stage_async(args.usd)
        ok = result[0] if isinstance(result, tuple) else bool(result)
        if not ok:
            raise RuntimeError(f'open_stage_async failed: {result}')

        # Wait for all layers/payloads (S3 assets) to finish loading.
        t0 = time.time()
        stable_updates = 0
        while True:
            await app.next_update_async()
            _, loaded, total = context.get_stage_loading_status()
            if total == 0 or loaded >= total:
                stable_updates += 1
            else:
                stable_updates = 0
            if stable_updates >= 30:
                break
            if time.time() - t0 > args.load_timeout_s:
                raise RuntimeError(
                    f'Stage loading timeout ({loaded}/{total})')

        status['load_time_s'] = time.time() - t0

        for _ in range(args.settle_updates):
            await app.next_update_async()

        if not args.no_play:
            timeline.play()
            for _ in range(10):
                await app.next_update_async()

        status['phase'] = 'playing' if not args.no_play else 'loaded'
        status['playing'] = bool(timeline.is_playing())
        status['wall_ready'] = time.time()
        write_json(args.ready_file, status)
        carb.log_warn(f'[isaac_boot] Ready: {status}')

        # Keep running until the orchestrator asks to quit.
        counter = 0
        while True:
            await app.next_update_async()
            counter += 1
            if counter % 30 == 0 and os.path.exists(args.quit_file):
                break

        carb.log_warn('[isaac_boot] Quit requested')

    except Exception as error:  # report and quit
        status['phase'] = 'error'
        status['error'] = f'{error}\n{traceback.format_exc()}'
        write_json(args.ready_file, status)
        carb.log_error(f'[isaac_boot] {status["error"]}')

    try:
        timeline.stop()
        for _ in range(5):
            await app.next_update_async()
    finally:
        app.post_quit()


asyncio.ensure_future(run(parse_args()))
