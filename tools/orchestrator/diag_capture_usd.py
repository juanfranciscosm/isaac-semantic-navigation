#!/usr/bin/env python3
"""
Diagnostic capture of a scene from an arbitrary USD file (e.g. a temporary
copy of the snapshot outside scene/, so that ./rover/graphs_diff_drive.usd
does not resolve). Same Isaac launcher, same isaac_boot.py and the same
container/capture_step.py as the `capture` step; only the USD path and the
data root change. Never writes to ~/vlmaps_data_benchmark.

    python3 tools/orchestrator/diag_capture_usd.py --scene drinks_machine_I0 \
        --usd <copy.usd> --label unresolved

Output: ~/vlmaps_data_diagnostics/<label>/<scene>/ (refuses to overwrite),
frames YAML and logs in evaluation/automation/diagnostics/payload/<label>/.
"""

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import config  # noqa: E402
import ros_container  # noqa: E402
import scenes as scenes_mod  # noqa: E402
from isaac_session import IsaacSession  # noqa: E402

DIAG_DATA = Path.home() / 'vlmaps_data_diagnostics'


class UsdOverride:
    """Scene proxy whose .usd is the given file."""

    def __init__(self, scene, usd, label):
        self._scene = scene
        self.usd = Path(usd)
        self.name = f'{scene.name}_diag_{label}'

    def __getattr__(self, item):
        return getattr(self._scene, item)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--scene', required=True)
    parser.add_argument('--usd', required=True)
    parser.add_argument('--label', required=True)
    parser.add_argument('--gui', action='store_true')
    args = parser.parse_args()

    scene = next(s for s in scenes_mod.all_scenes() if s.name == args.scene)
    proxy = UsdOverride(scene, args.usd, args.label)
    data_root = DIAG_DATA / args.label
    if (data_root / scene.name).exists():
        raise SystemExit(f'Ya existe {data_root / scene.name}')
    data_root.mkdir(parents=True, exist_ok=True)
    out_dir = (config.INDOOR / 'evaluation' / 'automation' / 'diagnostics'
               / 'payload' / args.label)
    out_dir.mkdir(parents=True, exist_ok=True)
    frames_out = out_dir / f'{scene.name}_mapping_world_odom.yaml'
    if frames_out.exists():
        raise SystemExit(f'Ya existe {frames_out}')

    session = IsaacSession(proxy, out_dir / f'{scene.name}_isaac.log',
                           headless=not args.gui)
    try:
        status = session.start()
        print(f'Isaac listo: {status}')
        code = ros_container.run_in_container(
            'diagcapture', proxy.name,
            ['python3', str(config.CONTAINER_TOOLS / 'capture_step.py'),
             '--object', scene.object_name,
             '--condition', scene.condition,
             '--frames-out', str(frames_out),
             '--global-frame', 'odom',
             '--data-root', str(data_root),
             '--log-dir', str(out_dir),
             '--max-xy-m', str(config.MAPPING_FRAME_MAX_XY_M),
             '--max-yaw-deg', str(config.MAPPING_FRAME_MAX_YAW_DEG)],
            out_dir / f'{scene.name}_capture.log',
            config.TIMEOUTS['capture'],
            extra_mounts=[(str(DIAG_DATA), str(DIAG_DATA))])
    finally:
        session.stop()
    print(f'capture_step exit={code}')
    return code


if __name__ == '__main__':
    sys.exit(main())
