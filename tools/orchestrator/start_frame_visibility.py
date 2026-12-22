#!/usr/bin/env python3
"""
Diagnostic driver (2026-12-02): for each scene, opens Isaac with the SAME
USD as the evaluation steps (payload resolved), runs
container/start_frame_probe.py and closes Isaac. Never writes outside
evaluation/automation/diagnostics/start_frame_visibility/.

    python3 tools/orchestrator/start_frame_visibility.py --scenarios all

A scene whose CSV already exists is skipped (resumable). For I0 scenes it
also saves the first depth frame and camera pose per position in
~/vlmaps_data_diagnostics/start_frames/ (input of the `fov` variant).
--depth-pass (2026-12-02, fov on all scenes) saves them for the other
conditions too, with its CSVs in OUT/depth_pass/ (the first-pass CSVs are
never rewritten); the probe refuses to overwrite an existing depth file.
"""

import argparse
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import config  # noqa: E402
import ros_container  # noqa: E402
import scenes as scenes_mod  # noqa: E402
from isaac_session import IsaacSession  # noqa: E402

OUT = config.AUTOMATION / 'diagnostics' / 'start_frame_visibility'
START_FRAMES = Path.home() / 'vlmaps_data_diagnostics' / 'start_frames'
LABEL_SCRIPT = HERE / 'isaac_label_prims.py'
UNLABELLED = ['chair', 'computer', 'door', 'drinks_machine', 'medical_bag']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scenarios', default='all')
    ap.add_argument('--label-unlabelled', action='store_true',
                    help='objects without semantic labels in their USD '
                         '(UNLABELLED): label their GT prims in memory '
                         '(isaac_label_prims.py) so /instance_segmentation '
                         'sees them; other scenes are skipped. CSVs go to '
                         'OUT/labelled/<object>/, no depth is saved.')
    ap.add_argument('--depth-pass', action='store_true',
                    help='save the start-frame depth of non-I0 scenes '
                         '(I0 already has it); CSVs go to OUT/depth_pass/.')
    ap.add_argument('--run-tag', default=None, choices=config.RUN_TAGS,
                    help='definitive run (2026-12-09): open the runtime USD '
                         'copies of the tag; CSVs/JPGs go to OUT/run_<tag>/ '
                         'and, for lightfix, the depth of every position '
                         'to the tagged start_frames directory.')
    args = ap.parse_args()
    if args.run_tag and (args.label_unlabelled or args.depth_pass):
        raise SystemExit('--run-tag no se combina con --label-unlabelled '
                         'ni --depth-pass')
    if args.label_unlabelled and args.depth_pass:
        raise SystemExit('--label-unlabelled y --depth-pass son excluyentes')
    global OUT, START_FRAMES
    if args.run_tag:
        config.use_run_tag(args.run_tag)
        OUT = OUT / f'run_{args.run_tag}'
        START_FRAMES = config.START_FRAMES_DIR
    elif args.label_unlabelled:
        OUT = OUT / 'labelled'
    elif args.depth_pass:
        OUT = OUT / 'depth_pass'
    config.RUNTIME_DIR = OUT / 'runtime'
    START_FRAMES.mkdir(parents=True, exist_ok=True)
    failed = []
    for scene in scenes_mod.parse_scenarios(args.scenarios):
        if scene.usd is None:
            print(f'{scene.name}: MISSING_SCENE', flush=True)
            continue
        if args.depth_pass and scene.condition == 'I0':
            continue
        extra = []
        if args.label_unlabelled:
            if scene.object_name not in UNLABELLED:
                continue
            gt = yaml.safe_load(open(config.EVALUATION / 'config' /
                                     f'{scene.object_name}_ground_truth.yaml'))
            prims = ','.join(i['entity'] for i in gt['instances'].values())
            extra = ['--exec', f'{LABEL_SCRIPT} --label {scene.object_name} '
                               f'--prims {prims}']
        out_dir = OUT / scene.object_name
        csv_path = out_dir / f'{scene.name}_start_frames.csv'
        if csv_path.exists():
            print(f'{scene.name}: ya existe, se omite', flush=True)
            continue
        if config.PAUSE_FILE.exists():
            print(f'PAUSA ({config.PAUSE_FILE}): no se inicia {scene.name}',
                  flush=True)
            return config.PAUSE_EXIT
        out_dir.mkdir(parents=True, exist_ok=True)
        log_dir = OUT / 'logs'
        log_dir.mkdir(parents=True, exist_ok=True)
        code = None
        for attempt in (1, 2):
            session = IsaacSession(
                scene, log_dir / f'{scene.name}_isaac_{attempt}.log',
                extra_args=extra)
            try:
                session.start()
                code = ros_container.run_in_container(
                    'startprobe', scene.name,
                    ['python3',
                     str(config.CONTAINER_TOOLS / 'start_frame_probe.py'),
                     '--object', scene.object_name,
                     '--condition', scene.condition,
                     '--out-dir', str(out_dir)]
                    + (['--save-depth-dir', str(START_FRAMES)]
                       if ((scene.condition == 'I0' or args.depth_pass)
                           and not args.label_unlabelled
                           and not args.run_tag)
                       or args.run_tag in config.TAG_SCENES else []),
                    log_dir / f'{scene.name}_probe_{attempt}.log', 600,
                    extra_mounts=[(str(START_FRAMES), str(START_FRAMES))])
            except Exception as error:  # boot crash, timeout
                print(f'{scene.name}: intento {attempt}: {error}', flush=True)
                code = -1
            finally:
                session.stop()
            if code == 0 and csv_path.exists():
                break
        print(f'{scene.name}: exit={code}', flush=True)
        if not csv_path.exists():
            failed.append(scene.name)
    if failed:
        print('FALLIDAS: ' + ','.join(failed))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
