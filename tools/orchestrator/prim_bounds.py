#!/usr/bin/env python3
"""
Diagnostic driver (2026-12-11): opens Isaac headless with a scene's USD,
runs isaac_prim_bounds.py on one prim (world bounds of the prim and of each
descendant with geometry, remote assets resolved by Kit) and closes Isaac.

    python3 tools/orchestrator/prim_bounds.py --scene electrical_panel_I0 \
        --prim /World/Warehouse_Empty_small_realtime/SM_FuseBox_24 \
        --out evaluation/automation/runtime_usd/occfix/fusebox_bounds.json

Refuses to overwrite --out.
"""

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import config  # noqa: E402
import scenes as scenes_mod  # noqa: E402
from isaac_session import IsaacSession  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scene', required=True)
    ap.add_argument('--prim', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--timeout-s', type=float, default=900)
    ap.add_argument('--mesh-dump', default=None,
                    help='world-space points + faces of every Mesh (JSON)')
    args = ap.parse_args()
    out = Path(args.out).resolve()
    if out.exists():
        raise SystemExit(f'{out} ya existe; no se sobrescribe')
    out.parent.mkdir(parents=True, exist_ok=True)
    scene = scenes_mod.parse_scenarios(args.scene)[0]
    log_dir = config.AUTOMATION / 'diagnostics' / 'prim_bounds'
    log_dir.mkdir(parents=True, exist_ok=True)
    config.RUNTIME_DIR = log_dir / 'runtime'
    session = IsaacSession(
        scene, log_dir / f'{scene.name}_isaac.log',
        extra_args=['--exec', f'{HERE / "isaac_prim_bounds.py"} '
                              f'--prim {args.prim} --out {out}'
                              + (f' --mesh-dump {Path(args.mesh_dump).resolve()}'
                                 if args.mesh_dump else '')])
    try:
        session.start()
        t0 = time.time()
        while not out.exists() and time.time() - t0 < args.timeout_s:
            time.sleep(2)
    finally:
        session.stop()
    if not out.exists():
        print('sin resultado', flush=True)
        return 1
    print(f'OK {out}', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
