#!/usr/bin/env python3
"""
Night queue of the definitive run (2026-12-09, night 1). Runs, in order,
the phases below as child processes, with an orderly cut-off: no step
starts after --deadline, nor if its estimated duration ends after it
(orchestrate.py / resource_bench.py --deadline). Whatever is not done stays
pending in the state.csv of its phase, to resume with the same command.

  (a) a_clipseg       CLIPSeg, threshold 0.50, all scenes with USD
                      (lightfix copies for electrical_panel_I25 and
                      cargo_vehicle_I50, labelled copies for the 5 objects
                      without semantic labels), per-episode overlays.
  (b) b_*             lightfix scenes: S24 and Dense capture + build,
                      start-frame probe, and the 6 VLMaps variants
                      (upstream_post S24 / Dense, fov Dense; A on both
                      scenes, B on cargo_vehicle_I50 only: electrical_panel
                      reuses A as B, same_as_a).
  (c) c_resources     resource_bench.py on boxes_I0.

Before each phase: the GPU must answer nvidia-smi, and no Isaac 5.1 may be
running. At the end (or at the cut) it writes --summary (done, pending,
technical failures retried, end time) and checks that no Isaac 5.1 process
nor indoor_* container is left (stops leftovers and reports them).

    python3 tools/orchestrator/night_queue.py --deadline 08:45 \
        --summary evaluation/automation/final/night1_summary.md
"""

import argparse
import csv
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import config  # noqa: E402
import progress as progress_mod  # noqa: E402
from isaac_session import isaac51_processes  # noqa: E402

PY = sys.executable
ORCH = str(HERE / 'orchestrate.py')
LIGHTFIX = 'electrical_panel_I25,cargo_vehicle_I50'
LIGHTFIX_B = 'cargo_vehicle_I50'
AUT = config.AUTOMATION


def phases(deadline):
    d = ['--deadline', deadline]
    lf = ['--run-tag', 'lightfix']
    out = [
        ('a_clipseg', [PY, ORCH, '--run-tag', 'final',
                       '--clipseg-threshold', '0.50', '--overlays',
                       '--scenarios', 'all', '--steps', 'eval_clipseg'] + d,
         AUT / 'final' / 'state.csv', None),
        ('b_s24_capture_build', [PY, ORCH] + lf + [
            '--scenarios', LIGHTFIX, '--steps', 'capture,build'] + d,
         AUT / 'lightfix' / 'state.csv', LIGHTFIX),
        ('b_dense_capture_build', [PY, ORCH] + lf + [
            '--mapping-protocol', 'dense',
            '--scenarios', LIGHTFIX, '--steps', 'capture,build'] + d,
         AUT / 'lightfix' / 'dense' / 'state.csv', LIGHTFIX),
        ('b_start_frames', [PY, str(HERE / 'start_frame_visibility.py'),
                            '--run-tag', 'lightfix', '--scenarios',
                            LIGHTFIX], None, LIGHTFIX),
    ]
    for proto, post, name in (('sparse24', 'upstream_post', 'b_s24'),
                              ('dense', 'upstream_post', 'b_dense'),
                              ('dense', 'fov', 'b_fov')):
        base = [PY, ORCH] + lf + ['--mapping-protocol', proto,
                                  '--postprocess', post]
        state = AUT / 'lightfix' / post / proto / 'state.csv'
        out.append((f'{name}_A', base + [
            '--scenarios', LIGHTFIX,
            '--steps', 'localize_A,eval_vlmaps_A'] + d, state, LIGHTFIX))
        out.append((f'{name}_B', base + [
            '--scenarios', LIGHTFIX_B,
            '--steps', 'localize_B,eval_vlmaps_B'] + d, state, LIGHTFIX_B))
    out.append(('c_resources', [PY, str(HERE / 'resource_bench.py'),
                                '--scene', 'boxes_I0'] + d, None, None))
    return out


O20 = 'extinguisher_O20'


def phases_o20(deadline):
    """extinguisher_O20 as provided by the author (run tag o20_as_provided),
    same configuration as night 1: S24 and Dense capture + build, start-frame
    probe, CLIPSeg (threshold 0.50, overlays) and the VLMaps variants
    upstream_post S24 / Dense and fov Dense. extinguisher is same_as_a in
    protocol B, so B reuses A (as electrical_panel in the lightfix phases)."""
    d = ['--deadline', deadline]
    tag = ['--run-tag', 'o20_as_provided']
    root = AUT / 'o20_as_provided'
    out = [
        ('s24_capture_build', [PY, ORCH] + tag + [
            '--scenarios', O20, '--steps', 'capture,build'] + d,
         root / 'state.csv', O20),
        ('dense_capture_build', [PY, ORCH] + tag + [
            '--mapping-protocol', 'dense',
            '--scenarios', O20, '--steps', 'capture,build'] + d,
         root / 'dense' / 'state.csv', O20),
        ('start_frames', [PY, str(HERE / 'start_frame_visibility.py'),
                          '--run-tag', 'o20_as_provided', '--scenarios',
                          O20], None, O20),
        ('clipseg', [PY, ORCH] + tag + [
            '--clipseg-threshold', '0.50', '--overlays',
            '--scenarios', O20, '--steps', 'eval_clipseg'] + d,
         root / 'state.csv', O20),
    ]
    for proto, post, name in (('sparse24', 'upstream_post', 's24'),
                              ('dense', 'upstream_post', 'dense'),
                              ('dense', 'fov', 'fov')):
        out.append((f'{name}_A', [PY, ORCH] + tag + [
            '--mapping-protocol', proto, '--postprocess', post,
            '--scenarios', O20, '--steps', 'localize_A,eval_vlmaps_A'] + d,
            root / post / proto / 'state.csv', O20))
    return out


def phases_s24fix(deadline):
    """Rerun of the tagged sparse24 localize + eval after the fix in
    steps.step_localize (sparse24 did not pass --data-root, so under a run
    tag it localized on the untagged map in ~/vlmaps_data_benchmark):
    extinguisher_O20 (o20_as_provided, failed: no untagged map) and the
    lightfix scenes (they localized on the original-light map; their earlier
    outputs are archived as *_wrongmap_20261210)."""
    d = ['--deadline', deadline]
    s24 = ['--mapping-protocol', 'sparse24', '--postprocess', 'upstream_post']
    return [
        ('o20_s24_A', [PY, ORCH, '--run-tag', 'o20_as_provided'] + s24 + [
            '--scenarios', O20, '--steps', 'localize_A,eval_vlmaps_A',
            '--retry-failed'] + d,
         AUT / 'o20_as_provided' / 'upstream_post' / 'sparse24'
         / 'state.csv', O20),
        ('o20_s24_eval_A', [PY, ORCH, '--run-tag', 'o20_as_provided'] + s24
         + ['--scenarios', O20, '--steps', 'eval_vlmaps_A',
            '--retry-failed'] + d,
         AUT / 'o20_as_provided' / 'upstream_post' / 'sparse24'
         / 'state.csv', O20),
        ('lightfix_s24_A', [PY, ORCH, '--run-tag', 'lightfix'] + s24 + [
            '--scenarios', LIGHTFIX, '--steps', 'localize_A,eval_vlmaps_A']
         + d, AUT / 'lightfix' / 'upstream_post' / 'sparse24' / 'state.csv',
         LIGHTFIX),
        ('lightfix_s24_B', [PY, ORCH, '--run-tag', 'lightfix'] + s24 + [
            '--scenarios', LIGHTFIX_B, '--steps', 'localize_B,eval_vlmaps_B']
         + d, AUT / 'lightfix' / 'upstream_post' / 'sparse24' / 'state.csv',
         LIGHTFIX_B),
    ]


def deadline_args(deadline):
    """No cut-off when the deadline is none/empty (occfix, 2026-12-11)."""
    return [] if deadline in (None, '', 'none') else ['--deadline', deadline]


OCCFIX_PROBE_DIR = (AUT / 'diagnostics' / 'start_frame_visibility'
                    / 'run_occfix')


def phases_occfix(deadline, scenes=None):
    """Occfix run approved by the author (2026-12-11): the runtime copies of
    the 6 corrected scenes (config.OCCFIX; a subset with --occfix-scenes),
    same configuration as night 1 / o20: S24 and Dense capture + build, the
    start-frame probe (its CSVs already exist from the range check, so it
    is skipped scene by scene), CLIPSeg (threshold 0.50, overlays) and
    VLMaps upstream_post S24 / Dense and fov Dense, protocol A (the three
    objects are same_as_a, B reuses A)."""
    d = deadline_args(deadline)
    tag = ['--run-tag', 'occfix']
    sc = ','.join(scenes or config.OCCFIX)
    bad = set(sc.split(',')) - set(config.OCCFIX)
    if bad:
        raise SystemExit(f'sin copia occfix: {sorted(bad)}')
    root = AUT / 'occfix'
    out = [
        ('s24_capture_build', [PY, ORCH] + tag + [
            '--scenarios', sc, '--steps', 'capture,build'] + d,
         root / 'state.csv', sc),
        ('dense_capture_build', [PY, ORCH] + tag + [
            '--mapping-protocol', 'dense',
            '--scenarios', sc, '--steps', 'capture,build'] + d,
         root / 'dense' / 'state.csv', sc),
        ('start_frames', [PY, str(HERE / 'start_frame_visibility.py'),
                          '--run-tag', 'occfix', '--scenarios', sc],
         None, sc),
        ('clipseg', [PY, ORCH] + tag + [
            '--clipseg-threshold', '0.50', '--overlays',
            '--scenarios', sc, '--steps', 'eval_clipseg'] + d,
         root / 'state.csv', sc),
    ]
    for proto, post, name in (('sparse24', 'upstream_post', 's24'),
                              ('dense', 'upstream_post', 'dense'),
                              ('dense', 'fov', 'fov')):
        out.append((f'{name}_A', [PY, ORCH] + tag + [
            '--mapping-protocol', proto, '--postprocess', post,
            '--scenarios', sc, '--steps', 'localize_A,eval_vlmaps_A'] + d,
            root / post / proto / 'state.csv', sc))
    return out


def occfix_precheck():
    """The runtime copies must be the verified ones (occfix manifest md5)
    and equal, byte for byte, to src/.../warehouse_<scene>_occfix.usd."""
    import scenes as scenes_mod
    man = AUT / 'runtime_usd' / 'occfix' / 'manifest.csv'
    bad = []
    for m in read_state(man):
        run_copy = Path(m['dst']).expanduser()
        repo = config.SCENE_SOURCE_DIR / f'warehouse_{m["scene"]}_occfix.usd'
        for f in (run_copy, repo):
            if not f.is_file() or scenes_mod.md5sum(f) != m['dst_md5']:
                bad.append(str(f))
    if not read_state(man):
        bad.append(str(man))
    return bad


PLANS = {'night1': phases, 'o20_as_provided': phases_o20,
         's24_fix': phases_s24fix, 'occfix': phases_occfix}


def now():
    return time.strftime('%Y-%m-%d %H:%M:%S %Z')


def gpu_ok():
    try:
        p = subprocess.run(['nvidia-smi', '--query-gpu=driver_version',
                            '--format=csv,noheader'], capture_output=True,
                           text=True, timeout=30)
        return p.returncode == 0, (p.stdout + p.stderr).strip()
    except Exception as error:  # noqa: BLE001
        return False, str(error)


def leftovers():
    names = subprocess.run(['docker', 'ps', '--format', '{{.Names}}'],
                           capture_output=True, text=True).stdout.split()
    return ([p.pid for p in isaac51_processes()],
            [n for n in names if n.startswith('indoor_')])


def cleanup(log):
    pids, containers = leftovers()
    for name in containers:
        log(f'contenedor sobrante {name}: docker stop')
        subprocess.run(['docker', 'stop', '-t', '25', name],
                       capture_output=True)
    for proc in isaac51_processes():
        log(f'Isaac 5.1 sobrante pid {proc.pid}: terminate')
        try:
            proc.terminate()
            proc.wait(30)
        except Exception:  # noqa: BLE001
            try:
                proc.kill()
            except Exception:  # noqa: BLE001
                pass
    return pids, containers


def notify(title, body):
    """Desktop notification (user session bus); never fails the queue."""
    try:
        subprocess.run(['notify-send', '-u', 'normal', '-a', 'indoor',
                        title, body], timeout=15, capture_output=True)
    except Exception:  # noqa: BLE001
        pass


def read_state(path):
    if path is None or not Path(path).is_file():
        return []
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))



def make_plan(args):
    if args.plan == 'occfix':
        return phases_occfix(args.deadline, args.occfix_scenes
                             and args.occfix_scenes.split(','))
    return PLANS[args.plan](args.deadline)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--deadline', default='08:45',
                    help="HH:MM cut-off, or 'none' (plan occfix: no cut-off)")
    ap.add_argument('--plan', default='night1', choices=sorted(PLANS))
    ap.add_argument('--summary', default=str(AUT / 'final'
                                             / 'night1_summary.md'))
    ap.add_argument('--occfix-scenes', default=None,
                    help='plan occfix: comma list of scenes (default: the '
                         '6 corrected ones, config.OCCFIX)')
    ap.add_argument('--only', default=None,
                    help='comma list of phase names (default: all)')
    ap.add_argument('--dry-run', action='store_true',
                    help='print the plan of every orchestrate phase only')
    args = ap.parse_args()
    if args.dry_run:
        for name, cmd, _s, _sc in make_plan(args):
            print(f'=== {name}: {" ".join(cmd[1:])}', flush=True)
            if cmd[1] == ORCH:
                subprocess.run(cmd + ['--dry-run'], cwd=str(config.INDOOR))
        return 0

    def on_term(_signum, _frame):
        raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM, on_term)
    summary = Path(args.summary)
    summary.parent.mkdir(parents=True, exist_ok=True)
    qlog = summary.with_name(summary.stem + '_queue.log')
    if summary.exists():      # resumed run: keep the summary of each part
        summary.rename(summary.with_name(
            f'{summary.stem}_{time.strftime("%Y%m%d_%H%M%S")}.md'))

    def log(text):
        line = f'[{now()}] {text}'
        print(line, flush=True)
        with open(qlog, 'a', encoding='utf-8') as f:
            f.write(line + '\n')

    started = now()
    results = []
    stop_reason = 'cola completa'
    plan = make_plan(args)
    if args.only:
        keep = args.only.split(',')
        plan = [p for p in plan if p[0] in keep]
    log(f'inicio de la cola; corte {args.deadline}; '
        f'fases: {", ".join(p[0] for p in plan)}')
    probe_dir = {'occfix': OCCFIX_PROBE_DIR,
                 'o20_as_provided': AUT / 'diagnostics'
                 / 'start_frame_visibility' / 'run_o20_as_provided',
                 'night1': AUT / 'diagnostics' / 'start_frame_visibility'
                 / 'run_lightfix'}.get(args.plan)
    prog = progress_mod.Progress(
        f'Cola {args.plan} (night_queue.py), resumen en {summary}', plan,
        probe_dir=probe_dir)
    paused = None

    def pause_now(where):
        nonlocal paused, stop_reason
        paused = time.strftime('%H:%M')
        stop_reason = f'pausada {paused} ({where})'
    try:
        prog.start()
        check = subprocess.run([PY, str(HERE / 'build_runtime_usds.py')],
                               capture_output=True, text=True)
        log('copias runtime: ' + check.stdout.strip().splitlines()[-1])
        if check.returncode != 0:
            stop_reason = 'copias runtime no coinciden con el manifest'
            return 2
        if args.plan == 'occfix':
            bad = occfix_precheck()
            if bad:
                stop_reason = ('copias occfix no coinciden con su manifest / '
                               f'src: {bad}')
                log(stop_reason)
                return 2
            log('copias occfix: md5 = manifest = src/*_occfix.usd')
        for name, cmd, _state, _scenes in plan:
            if config.PAUSE_FILE.exists():
                pause_now(f'antes de {name}')
                break
            prog.phase = name
            ok, info = gpu_ok()
            if not ok:
                stop_reason = f'GPU no responde antes de {name}: {info}'
                log(stop_reason)
                break
            pids, containers = leftovers()
            if pids or containers:
                log(f'antes de {name}: quedan Isaac {pids} / contenedores '
                    f'{containers}; se detienen')
                cleanup(log)
            t0 = time.time()
            log(f'fase {name}: {" ".join(cmd[1:])}')
            with open(summary.with_name(f'{summary.stem}_{name}.log'),
                      'a', encoding='utf-8') as out:
                code = subprocess.run(cmd, stdout=out,
                                      stderr=subprocess.STDOUT,
                                      cwd=str(config.INDOOR)).returncode
            results.append((name, code, time.time() - t0))
            log(f'fase {name}: exit={code} ({(time.time() - t0) / 60:.1f} '
                'min)')
            if code == 3:
                stop_reason = f'corte horario durante {name}'
                break
            if code == config.PAUSE_EXIT:
                pause_now(f'durante {name}, al terminar el paso en curso')
                break
    except KeyboardInterrupt:
        stop_reason = 'interrumpida (SIGINT/SIGTERM)'
    finally:
        pids, containers = cleanup(log)
        time.sleep(5)
        after = leftovers()
        if paused:
            free = not after[0] and not after[1]
            msg = (f'PAUSADO {paused} – GPU libre' if free else
                   f'PAUSADO {paused} – ATENCIÓN: quedan Isaac {after[0]} / '
                   f'contenedores {after[1]}')
            log(msg)
            prog.note = msg
            prog.stop(paused=paused if free else f'{paused} (sin liberar)')
            notify(f'Cola {args.plan}: {msg}',
                   'Para retomar: rm ~/indoor/evaluation/automation/PAUSE '
                   'y relanzar: bash ~/indoor/tools/orchestrator/launch_occfix.sh')
        else:
            prog.note = f'Fin: {stop_reason}'
            prog.stop()
        write_summary(summary, started, args.deadline, plan, results,
                      stop_reason, (pids, containers), after,
                      args.plan)
        log(f'fin: {stop_reason}; resumen en {summary}')
    return 0


def write_summary(path, started, deadline, plan, results, reason,
                  stopped, after, plan_name='night1'):
    title = {'night1': 'Noche 1: corrida definitiva',
             'o20_as_provided': 'extinguisher_O20 tal como lo entregó el '
                                'autor (o20_as_provided)',
             's24_fix': 'Repetición S24 con run tag (mapa del tag)',
             'occfix': 'Opción 1: escenas con oclusor corregido (occfix)'}[plan_name]
    lines = [f'# {title}', '',
             f'- Inicio: {started}', f'- Término: {now()}',
             f'- Corte configurado: {deadline}', f'- Motivo de término: '
             f'{reason}', '', '## Fases', '',
             '| Fase | exit | min | hechos | pendientes | fallidos | '
             'reintentados |', '|---|---|---|---|---|---|---|']
    ran = {n: (c, s) for n, c, s in results}
    retried, failed, pending = [], [], []
    for name, _cmd, state, scenes in plan:
        code, secs = ran.get(name, ('no corrió', 0))
        if state is None:
            lines.append(f'| {name} | {code} | {secs / 60:.1f} | – | – | – '
                         '| – |')
            continue
        steps = [s for s in _cmd[_cmd.index('--steps') + 1].split(',')]
        rows = {(r['scene'], r['step']): r for r in read_state(state)}
        if scenes is None:
            import scenes as scenes_mod
            want = [s.name for s in scenes_mod.all_scenes()
                    if s.original_usd is not None]
        else:
            want = scenes.split(',')
        n_done = n_fail = n_pend = n_retry = 0
        for sc in want:
            for st in steps:
                r = rows.get((sc, st))
                status = r['status'] if r else 'pendiente'
                if status == 'done':
                    n_done += 1
                elif status == 'failed':
                    n_fail += 1
                    failed.append(f'{name}: {sc} {st}: {r["detail"]}')
                else:
                    n_pend += 1
                    pending.append(f'{name}: {sc} {st} ({status})')
                if r and int(r.get('attempts') or 0) > 1:
                    n_retry += 1
                    retried.append(f'{name}: {sc} {st}: {r["attempts"]} '
                                   f'intentos, estado {status}; '
                                   f'{r.get("detail", "")[:200]}')
        lines.append(f'| {name} | {code} | {secs / 60:.1f} | {n_done} | '
                     f'{n_pend} | {n_fail} | {n_retry} |')
    lines += ['', '## Fallos técnicos reintentados', '']
    lines += [f'- {x}' for x in retried] or ['- ninguno']
    lines += ['', '## Fallidos', ''] + ([f'- {x}' for x in failed]
                                        or ['- ninguno'])
    lines += ['', '## Pendientes (quedan en state.csv para retomar)', '']
    lines += [f'- {x}' for x in pending] or ['- ninguno']
    lines += ['', '## Procesos al terminar', '',
              f'- Detenidos por la cola: Isaac {stopped[0] or "ninguno"}, '
              f'contenedores {stopped[1] or "ninguno"}',
              f'- Tras la limpieza: Isaac {after[0] or "ninguno"}, '
              f'contenedores indoor_* {after[1] or "ninguno"}', '']
    if plan_name == 'o20_as_provided':
        lines += ['## Nota', '',
                  '- USD original del autor (origin/main 9ee5198, md5 '
                  '61547ee35bb23dbcc516231fc0de33d1). Su oclusor efectivo '
                  '(xformOp:transform; translate/scale con valores de O80 '
                  'fuera de xformOpOrder) es la misma caja que el del '
                  'extinguisher_O50 usado en las corridas (alto 0.185 m), '
                  'ver evaluation/automation/diagnostics/occlusion_panel/.',
                  '- Protocolo B: extinguisher es same_as_a, B reutiliza A.',
                  '']
        path.write_text('\n'.join(lines), encoding='utf-8')
        return
    if plan_name == 'occfix':
        lines += ['## Nota', '',
                  '- Copias runtime occfix (tools/orchestrator/occfix.py, '
                  'regla única; evaluation/automation/runtime_usd/occfix/), '
                  'idénticas byte a byte a src/.../warehouse_<escena>_'
                  'occfix.usd (README_occfix.md). Aprobado por el autor '
                  '2026-12-11; electrical_panel con la altura de la caja del '
                  'panel, sin el conducto (O20, O50 y O80).',
                  '- Protocolo B = A (same_as_a) en los tres objetos.',
                  '- La sonda del primer frame se hizo antes de lanzar la '
                  'cola (verificación de rango) con las mismas copias; la '
                  'fase start_frames la omite escena a escena.', '']
        path.write_text('\n'.join(lines), encoding='utf-8')
        return
    if plan_name == 's24_fix':
        lines += ['## Nota', '',
                  '- Antes del arreglo, la localización sparse24 no recibía '
                  '--data-root y con run tag usaba el mapa sin tag de '
                  '~/vlmaps_data_benchmark: extinguisher_O20 falló (no hay '
                  'mapa sin tag) y lightfix localizó sobre el mapa con la luz '
                  'original (NO_SEMANTIC_VOXELS en los 4 localize).',
                  '- Salidas anteriores de lightfix S24 archivadas en '
                  'evaluation/automation/lightfix/upstream_post/'
                  'sparse24_wrongmap_20261210/ y evaluation/'
                  'vlmaps_results_upstream_post_lightfix_wrongmap_20261210/ y '
                  'evaluation/vlmaps_targets_upstream_post_lightfix_'
                  'wrongmap_20261210/.',
                  '- La evaluación sparse24 tampoco pasaba '
                  'mapping_world_odom_file y usaba el de evaluation/automation/'
                  'frames/ (sin tag): extinguisher_O20 falló (exit=5, no '
                  'existe) y se repite con o20_s24_eval_A tras el arreglo; '
                  'lightfix usó la transformada de la captura sin tag, que '
                  'difiere de la de lightfix en ~1 mm y 0.0001° (no se repite).',
                  '']
        path.write_text('\n'.join(lines), encoding='utf-8')
        return
    try:
        lines += variability(path)
    except Exception as exc:  # the summary itself must always be written
        lines += ['## Variabilidad entre corridas', '',
                  f'- no se pudo generar: {exc!r}', '']
    path.write_text('\n'.join(lines), encoding='utf-8')


# Run-to-run variability on this machine: boxes and cargo_vehicle used
# threshold 0.50 in the earlier rerun too, so their episodes are compared
# one by one (tools/analysis/compare_clipseg_runs.py) against tonight's
# run; also against the pilot of 2026-12-09 (same driver, I0 only).
VARIABILITY_OBJECTS = ['boxes', 'cargo_vehicle']
COMPARE = HERE.parent / 'analysis' / 'compare_clipseg_runs.py'
EVAL = config.EVALUATION


def variability(summary):
    final = EVAL / 'clipseg_final_results'
    refs = [('rerun', EVAL / 'clipseg_rerun_results', '*', 'rerun'),
            ('piloto', EVAL / 'clipseg_pilot_results', 'I0', 'final')]
    lines = ['## Variabilidad entre corridas (umbral 0.50 en ambas)', '',
             'boxes y cargo_vehicle, episodio por episodio, noche 1 frente '
             'al rerun anterior (driver 580.178) y frente al piloto de hoy '
             '(mismo driver 580.196, solo I0). Ojo: cargo_vehicle_I50 usa '
             'esta noche la copia lightfix (RectLight 2500) y el rerun el '
             'USD original, así que ese par no mide solo variabilidad.', '']
    for ref, root, cond, tag in refs:
        for obj in VARIABILITY_OBJECTS:
            out = summary.with_name(f'{summary.stem}_variabilidad_{ref}_'
                                    f'{obj}.md')
            proc = subprocess.run(
                [PY, str(COMPARE),
                 '--a', ref, str(root / obj / cond / 'csv'
                                 / f'*_clipseg_{tag}_2*.csv'),
                 '--b', 'noche1', str(final / obj / '*' / 'csv'
                                      / '*_clipseg_final_2*.csv'),
                 '--out', str(out)],
                capture_output=True, text=True, timeout=120)
            if proc.returncode != 0:
                lines += [f'### {obj}: {ref} vs noche1', '',
                          f'- error: {proc.stderr.strip()[-500:]}', '']
                continue
            text = out.read_text(encoding='utf-8')
            lines += [('### ' + obj + ': ' + ln[2:]) if ln.startswith('# ')
                      else ln for ln in text.splitlines()] + ['']
    return lines


if __name__ == '__main__':
    sys.exit(main())
