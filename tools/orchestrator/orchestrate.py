#!/usr/bin/env python3
"""
VLMaps vs CLIPSeg benchmark orchestrator.

    tools/orchestrator/orchestrate.py \
        --scenarios all|boxes_I0,chair_O50|boxes|O50 \
        --steps capture,build,localize,eval_vlmaps,eval_clipseg \
        [--dry-run] [--retry-failed] [--gui] [--position-filter P1]

Execution is STEP-MAJOR: all captures (Isaac), then all builds (no
Isaac running), then all localizations, then the evaluations. A step of
a scene runs only if its previous steps are `done`. Progress is kept in
evaluation/automation/state.csv: finished steps are skipped on resume,
failed steps are retried only with --retry-failed. Each step gets at most
config.MAX_ATTEMPTS attempts (one retry) per invocation.

See docs/AUTOMATION.md.
"""

import argparse
import csv
import signal
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import config  # noqa: E402
import resource_monitor  # noqa: E402
import scenes as scenes_mod  # noqa: E402
import steps as steps_mod  # noqa: E402
from state import StateStore, now_iso  # noqa: E402

DEPENDS = {
    'capture': [],
    'build': ['capture'],
    'localize_A': ['build'],
    'localize_B': ['build'],
    'eval_vlmaps_A': ['localize_A'],
    'eval_vlmaps_B': ['localize_B'],
    'eval_clipseg': [],
}

class Context:

    def __init__(self, args):
        self.gui = args.gui
        self.position_filter = args.position_filter
        self.prompts = scenes_mod.load_prompts()
        self.fatal = None
        self.current_isaac_pid = None
        self.deadline = None

    def metrics(self, scene, step, name, value):
        metrics_csv = config.METRICS_CSV
        metrics_csv.parent.mkdir(parents=True, exist_ok=True)
        new = not metrics_csv.exists()
        with open(metrics_csv, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            if new:
                writer.writerow(['timestamp', 'scene', 'step', 'metric',
                                 'value'])
            writer.writerow([now_iso(), scene.name, step, name, value])

    def monitor(self, scene, step):
        return resource_monitor.monitored(self, scene, step)


def parse_args():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--scenarios', default='all')
    parser.add_argument(
        '--steps',
        default='capture,build,localize_A,localize_B,'
                'eval_vlmaps_A,eval_vlmaps_B')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--retry-failed', action='store_true',
                        help='Run again steps whose state is failed.')
    parser.add_argument('--gui', action='store_true',
                        help='Open Isaac with its window (debug).')
    parser.add_argument('--position-filter', default='ALL',
                        help='Runner position_filter (ALL, P1..P4).')
    parser.add_argument(
        '--mapping-protocol', default='sparse24',
        choices=config.MAPPING_PROTOCOLS,
        help='Mapping poses: sparse24 (default, the 24 author poses) or '
             'dense (generic grid); outputs are fully separated.')
    parser.add_argument(
        '--postprocess', default='merge2m', choices=config.POSTPROCESSES,
        help='VLMaps query post-processing: merge2m (default, fork script) '
             'or upstream_post (published get_pos / get_nearest_pos; only '
             'localize and eval, outputs fully separated).')
    parser.add_argument(
        '--run-tag', default=None, choices=config.RUN_TAGS,
        help='Definitive run (2026-12-09): separate outputs and runtime USD '
             'copies (final = labels + lightfix; lightfix = only the '
             'config.LIGHTFIX scenes).')
    parser.add_argument(
        '--clipseg-threshold', type=float, default=None,
        help='clipseg_node threshold for every object (launch argument '
             'threshold:=); default = benchmark_prompts.yaml. Requires '
             '--run-tag.')
    parser.add_argument(
        '--overlays', action='store_true',
        help='Eval steps: save per-episode overlays (container/'
             'overlay_recorder.py). Requires --run-tag.')
    parser.add_argument(
        '--deadline', default=None,
        help='HH:MM local time: no step starts after it, nor if its '
             'estimated duration ends after it (then the run stops; the '
             'rest stays pending in state.csv).')
    args = parser.parse_args()
    if (args.clipseg_threshold is not None or args.overlays) \
            and not args.run_tag:
        parser.error('--clipseg-threshold / --overlays requieren --run-tag')
    return args


def deadline_epoch(text):
    """Next occurrence of HH:MM local time (today or tomorrow)."""
    if not text:
        return None
    hh, mm = (int(x) for x in text.split(':'))
    now = time.localtime()
    target = time.mktime((now.tm_year, now.tm_mon, now.tm_mday, hh, mm, 0,
                          0, 0, -1))
    if target <= time.time():
        target += 86400
    return target


def estimate_step_s(step):
    """Conservative duration estimate of one step: the 90th percentile of
    the `done` durations of that step in every state.csv of the automation
    (falls back to its timeout)."""
    values = []
    dense = config.MAPPING_PROTOCOL == 'dense'
    for path in config.AUTOMATION.rglob('state.csv'):
        if step != 'eval_clipseg' and ('dense' in path.parts) != dense:
            continue
        try:
            with open(path, encoding='utf-8', newline='') as f:
                for row in csv.DictReader(f):
                    if row.get('step') == step and row.get('status') == \
                            'done' and row.get('duration_s'):
                        values.append(float(row['duration_s']))
        except (OSError, ValueError, KeyError):
            continue
    if not values:
        return float(config.TIMEOUTS.get(step, 1800))
    values.sort()
    return values[min(len(values) - 1, int(0.9 * len(values)))]


def plan(store, scenes, steps, retry_failed):
    """List of (step, scene, action) with action run|skip:<reason>."""
    order = [s for s in config.STEPS if s in steps]
    items = []
    for step in order:
        for scene in scenes:
            status = store.status(scene.name, step)
            if scene.usd is None:
                items.append((step, scene, 'skip:MISSING_SCENE'))
            elif status == 'done':
                items.append((step, scene, 'skip:done'))
            elif status == 'failed' and not retry_failed:
                items.append((step, scene, 'skip:failed (use --retry-failed)'))
            else:
                items.append((step, scene, 'run'))
    return items


def deps_done(store, scene, step):
    # A post-processing variant reuses capture/build of its mapping
    # protocol: those dependencies are read (never written) from its state.
    base = (StateStore(config.MAPPING_STATE_CSV)
            if config.MAPPING_STATE_CSV else store)
    return all((base if d not in config.STEPS else store)
               .status(scene.name, d) == 'done'
               for d in DEPENDS[step])


def run_step(ctx, store, scene, step):
    usd = scene.usd
    md5 = scenes_mod.md5sum(usd) if usd else ''
    func = steps_mod.STEP_FUNCTIONS[step]

    for attempt in range(1, config.MAX_ATTEMPTS + 1):
        if attempt > 1 and ctx.deadline and \
                time.time() + estimate_step_s(step) > ctx.deadline:
            print(f'    sin reintento: no terminaría antes del corte',
                  flush=True)
            return False
        row = store.get(scene.name, step) or {}
        attempts = int(row.get('attempts') or 0) + 1
        t0 = time.monotonic()
        store.update(scene.name, step, status='running', attempts=attempts,
                     started_at=now_iso(), finished_at='', duration_s='',
                     usd=usd or '', usd_md5=md5,
                     log=str(steps_mod.scene_log(scene, step)), detail='')
        print(f'[{now_iso()}] {scene.name} {step} intento {attempt}',
              flush=True)
        try:
            # cumulative count from state.csv, so per-attempt log names
            # never repeat across invocations (--retry-failed)
            detail = func(ctx, scene, attempts)
            store.update(scene.name, step, status='done',
                         finished_at=now_iso(),
                         duration_s=round(time.monotonic() - t0, 1),
                         detail=detail)
            print(f'    OK {detail}', flush=True)
            return True
        except steps_mod.SkipStep as skip:
            store.update(scene.name, step, status='skipped',
                         finished_at=now_iso(), detail=str(skip))
            print(f'    SKIP {skip}', flush=True)
            return False
        except KeyboardInterrupt:
            store.update(scene.name, step, status='failed',
                         finished_at=now_iso(), detail='interrupted')
            raise
        except Exception as error:
            steps_mod.append_log(
                steps_mod.scene_log(scene, step),
                f'\n[orchestrator] {traceback.format_exc()}\n')
            store.update(scene.name, step, status='failed',
                         finished_at=now_iso(),
                         duration_s=round(time.monotonic() - t0, 1),
                         detail=str(error)[:300])
            print(f'    FAIL {error}', flush=True)
            if ctx.fatal or isinstance(error, steps_mod.NoRetry):
                return False
    return False


def main():
    args = parse_args()
    config.use_mapping_protocol(args.mapping_protocol)
    config.use_postprocess(args.postprocess)
    config.use_run_tag(args.run_tag)
    config.CLIPSEG_THRESHOLD = args.clipseg_threshold
    config.OVERLAYS = args.overlays
    print(f'Protocolo de mapeo: {config.MAPPING_PROTOCOL} '
          f'({config.EXPECTED_MAPPING_SAMPLES} poses, datos en '
          f'{config.VLMAPS_DATA}, postproceso {config.POSTPROCESS}, '
          f'estado en {config.STATE_CSV}, etiqueta {config.RUN_TAG}, '
          f'umbral CLIPSeg {config.CLIPSEG_THRESHOLD or "yaml"})',
          flush=True)
    scenes = scenes_mod.parse_scenarios(args.scenarios)
    steps = [s.strip() for s in args.steps.split(',') if s.strip()]
    unknown = [s for s in steps if s not in config.STEPS]
    if unknown:
        raise SystemExit(f'Pasos desconocidos: {unknown}')

    store = StateStore(config.STATE_CSV)
    items = plan(store, scenes, steps, args.retry_failed)

    for step, scene, action in items:
        usd = scene.usd
        print(f'{step:13s} {scene.name:28s} {action:12s} '
              f'{usd if usd else "-"}')
    if args.dry_run:
        return 0

    ctx = Context(args)

    def on_sigterm(_signum, _frame):
        raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM, on_sigterm)

    deadline = deadline_epoch(args.deadline)
    ctx.deadline = deadline
    if deadline:
        print('Corte: ningún paso empieza si no termina antes de '
              + time.strftime('%Y-%m-%d %H:%M', time.localtime(deadline)),
              flush=True)

    for step, scene, action in items:
        if action != 'run':
            if action == 'skip:MISSING_SCENE' and \
                    store.status(scene.name, step) != 'skipped':
                store.update(scene.name, step, status='skipped',
                             detail='MISSING_SCENE: no existe USD')
            continue
        if not deps_done(store, scene, step):
            print(f'{step} {scene.name}: dependencias no completas, '
                  'se omite', flush=True)
            continue
        if config.PAUSE_FILE.exists():
            print(f'[{now_iso()}] PAUSA ({config.PAUSE_FILE}): no se inicia '
                  f'{step} {scene.name}; el estado queda guardado',
                  flush=True)
            return config.PAUSE_EXIT
        if deadline:
            estimate = estimate_step_s(step)
            if time.time() + estimate > deadline:
                print(f'[{now_iso()}] CORTE: {step} {scene.name} '
                      f'(estimado {estimate / 60:.1f} min) no termina antes '
                      'del corte; queda pendiente', flush=True)
                return 3
        run_step(ctx, store, scene, step)
        if ctx.fatal:
            print(f'DETENIDO: {ctx.fatal}', flush=True)
            return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
