#!/usr/bin/env python3
"""
Progress file of a night_queue run (2026-12-11): config.PROGRESS_FILE
(evaluation/automation/PROGRESS.txt), rewritten by a background thread of
night_queue.py whenever a step starts or ends (state.csv / probe CSVs are
polled every POLL_S) and at least every REFRESH_S for the elapsed times.

A "step" is one scene x step of an orchestrate phase (state.csv row) or one
scene of the start-frame probe (its CSV). The estimated end adds, for every
step not finished yet, the median duration of the same step in the same
state.csv layout of earlier tagged runs (REFERENCE_TAGS), minus the time
already spent on the running one.

    watch -n 30 cat ~/indoor/evaluation/automation/PROGRESS.txt
"""

import csv
import statistics
import threading
import time
from pathlib import Path

import config

POLL_S = 5
REFRESH_S = 60
REFERENCE_TAGS = ['o20_as_provided', 'lightfix']
PROBE_S = 80.0
FALLBACK_S = 300.0
BAR = 40


def _read(path):
    if path is None or not Path(path).is_file():
        return []
    try:
        with open(path, encoding='utf-8', newline='') as f:
            return list(csv.DictReader(f))
    except (OSError, csv.Error):
        return []


def _hm(ts):
    return time.strftime('%H:%M', time.localtime(ts))


def _dur(seconds):
    seconds = max(0, int(seconds))
    h, m = divmod(seconds // 60, 60)
    return f'{h} h {m:02d} min' if h else f'{m} min'


def _iso_epoch(text):
    try:
        return time.mktime(time.strptime(text, '%Y-%m-%dT%H:%M:%S'))
    except (TypeError, ValueError):
        return None


class Progress:
    def __init__(self, title, plan, probe_dir=None, path=None):
        """plan: night_queue phases [(name, cmd, state_csv, scenes)]."""
        self.title = title
        self.path = Path(path or config.PROGRESS_FILE)
        self.probe_dir = Path(probe_dir) if probe_dir else None
        self.units = []           # (phase, state_csv|None, scene, step)
        for name, cmd, state, scenes in plan:
            sc = scenes.split(',') if scenes else []
            if state is None:
                self.units += [(name, None, s, 'sonda') for s in sc]
                continue
            steps = cmd[cmd.index('--steps') + 1].split(',')
            self.units += [(name, Path(state), s, st)
                           for st in steps for s in sc]
        self.ref = self._reference()
        self.started = time.time()
        self.phase = None
        self.note = ''
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._last = None
        self._thread = None

    def _reference(self):
        """{(relative state path, step): median seconds} of earlier runs."""
        durations = {}
        for tag in REFERENCE_TAGS:
            root = config.AUTOMATION / tag
            for path in root.rglob('state.csv'):
                rel = path.relative_to(root)
                for r in _read(path):
                    if r.get('status') == 'done' and r.get('duration_s'):
                        durations.setdefault((str(rel), r['step']), []).append(
                            float(r['duration_s']))
        return {k: statistics.median(v) for k, v in durations.items()}

    def _expected(self, state, step):
        if state is None:
            return PROBE_S
        # AUT/<tag>/<layout>/state.csv -> <layout>/state.csv
        parts = Path(state).relative_to(config.AUTOMATION).parts
        rel = str(Path(*parts[1:]))
        return self.ref.get((rel, step), FALLBACK_S)

    def snapshot(self):
        rows = {}
        for state in {u[1] for u in self.units if u[1] is not None}:
            rows[state] = {(r['scene'], r['step']): r for r in _read(state)}
        done = failed = 0
        remaining = 0.0
        current, issues = None, []
        for phase, state, scene, step in self.units:
            if state is None:
                obj = scene.rsplit('_', 1)[0]
                ok = self.probe_dir and (
                    self.probe_dir / obj / f'{scene}_start_frames.csv'
                ).exists()
                if ok:
                    done += 1
                else:
                    remaining += PROBE_S
                continue
            r = rows[state].get((scene, step))
            status = r['status'] if r else 'pendiente'
            attempts = int((r or {}).get('attempts') or 0)
            if attempts > 1:
                issues.append(f'{scene} {step}: {attempts} intentos '
                              f'({status})')
            exp = self._expected(state, step)
            if status in ('done', 'skipped'):
                done += 1
            elif status == 'failed':
                failed += 1
                done += 1
                if attempts <= 1:
                    issues.append(f'{scene} {step}: FALLÓ '
                                  f'({(r or {}).get("detail", "")[:80]})')
            elif status == 'running':
                t0 = _iso_epoch(r.get('started_at')) or time.time()
                current = (phase, scene, step, attempts, t0)
                remaining += max(exp - (time.time() - t0), 60.0)
            else:
                remaining += exp
        return done, failed, remaining, current, issues

    def render(self, paused=None):
        done, failed, remaining, current, issues = self.snapshot()
        total = len(self.units)
        now = time.time()
        fill = int(BAR * done / total) if total else BAR
        pct = 100.0 * done / total if total else 100.0
        lines = [f'{self.title}',
                 f'Actualizado: {time.strftime("%Y-%m-%d %H:%M:%S %Z")}', '',
                 f'[{"#" * fill}{"-" * (BAR - fill)}] {done} / {total} pasos '
                 f'({pct:.1f} %)', '']
        if paused:
            lines += [f'PAUSADO {paused} – GPU libre',
                      'Para retomar: rm ~/indoor/evaluation/automation/PAUSE '
                      'y relanzar: bash ~/indoor/tools/orchestrator/launch_occfix.sh', '']
        if current:
            phase, scene, step, attempts, t0 = current
            lines += [f'Fase:         {phase}',
                      f'Escena/paso:  {scene} · {step} (intento {attempts})',
                      f'Inicio paso:  {_hm(t0)} · transcurrido '
                      f'{_dur(now - t0)}']
        else:
            lines += [f'Fase:         {self.phase or "-"}',
                      'Escena/paso:  - (entre pasos)']
        lines += [f'Inicio cola:  {_hm(self.started)} · transcurrido '
                  f'{_dur(now - self.started)}']
        if not paused:
            lines += [f'Término est.: {_hm(now + remaining)} (quedan '
                      f'~{_dur(remaining)})']
        lines += ['', f'Fallidos: {failed}']
        lines += ['Fallos / reintentos:'] + (
            [f'  - {x}' for x in issues] or ['  ninguno'])
        if self.note:
            lines += ['', self.note]
        lines += ['', 'Pausar:  touch ~/indoor/evaluation/automation/PAUSE '
                  '(termina el paso en curso)']
        return '\n'.join(lines) + '\n'

    def write(self, paused=None, force=False):
        with self._lock:
            text = self.render(paused)
            key = text.split('\n', 2)[2]
            key = '\n'.join(x for x in key.split('\n')
                            if 'transcurrido' not in x
                            and not x.startswith('Término'))
            if force or key != self._last or paused:
                self._last = key
                tmp = self.path.with_suffix('.tmp')
                tmp.write_text(text, encoding='utf-8')
                tmp.replace(self.path)
                return True
            return False

    def _loop(self):
        last = 0.0
        while not self._stop.wait(POLL_S):
            try:
                changed = self.write()
                if changed:
                    last = time.time()
                elif time.time() - last >= REFRESH_S:
                    self.write(force=True)
                    last = time.time()
            except Exception:  # noqa: BLE001 - progress must never stop the run
                pass

    def start(self):
        self.write(force=True)
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self, paused=None):
        self._stop.set()
        if self._thread:
            self._thread.join(10)
        self.write(paused=paused, force=True)
