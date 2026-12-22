"""
One fresh Isaac Sim 5.1 instance per scene (README_VLMAPS_60_MAPS §3):
launched through ~/iniciar_isaac_jazzy.sh with isaac_boot.py, stopped
cleanly (quit file -> Kit post_quit), then SIGTERM / SIGKILL to the whole
process group as a fallback.
"""

import json
import os
import signal
import subprocess
import time
from pathlib import Path

import psutil

import config

ISAAC_ROOT = Path.home() / 'isaacsim_5.1'


def isaac51_processes():
    """Kit processes that belong to the Isaac 5.1 install (never 6.1)."""
    found = []
    root = str(ISAAC_ROOT)
    for proc in psutil.process_iter(['pid', 'cmdline', 'exe']):
        try:
            cmd = ' '.join(proc.info['cmdline'] or [])
            exe = proc.info['exe'] or ''
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        if root in exe or (root in cmd and 'kit' in cmd):
            found.append(proc)
    return found


class IsaacSession:

    def __init__(self, scene, log_path, headless=True, extra_args=None):
        self.scene = scene
        self.log_path = Path(log_path)
        self.headless = headless
        self.extra_args = list(extra_args or [])
        run_dir = config.RUNTIME_DIR / scene.name
        run_dir.mkdir(parents=True, exist_ok=True)
        self.ready_file = run_dir / 'isaac_ready.json'
        self.quit_file = run_dir / 'isaac_quit.flag'
        self.process = None
        self.log_handle = None
        self.status = None

    # ---------------------------------------------------------------

    def start(self, timeout_s=config.TIMEOUTS['isaac_boot']):
        stray = isaac51_processes()
        if stray:
            raise RuntimeError(
                'Hay instancias de Isaac 5.1 corriendo: '
                + ', '.join(str(p.pid) for p in stray))

        for f in (self.ready_file, self.quit_file):
            if f.exists():
                f.unlink()

        usd = self.scene.usd
        if usd is None:
            raise RuntimeError(f'No existe USD para {self.scene.name}')

        boot = (
            f'{config.ISAAC_BOOT_SCRIPT} --usd {usd} '
            f'--ready-file {self.ready_file} --quit-file {self.quit_file}')

        cmd = ['bash', str(config.ISAAC_LAUNCHER)]
        if self.headless:
            cmd.append('--no-window')
        cmd += ['--exec', boot] + self.extra_args

        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log_handle = open(self.log_path, 'ab')
        self.log_handle.write(
            f'\n===== {time.ctime()} START {" ".join(cmd)}\n'.encode())
        self.log_handle.flush()

        env = os.environ.copy()
        self.process = subprocess.Popen(
            cmd,
            stdout=self.log_handle,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
            env=env,
        )

        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError(
                    f'Isaac terminó durante el arranque '
                    f'(code={self.process.returncode}); ver {self.log_path}')
            if self.ready_file.exists():
                with open(self.ready_file, 'r', encoding='utf-8') as f:
                    self.status = json.load(f)
                if self.status.get('phase') == 'error':
                    raise RuntimeError(
                        f'isaac_boot error: {self.status.get("error")}')
                return self.status
            time.sleep(1.0)

        raise TimeoutError(
            f'Isaac no estuvo listo en {timeout_s:.0f} s; ver {self.log_path}')

    # ---------------------------------------------------------------

    def stop(self, graceful_s=30, term_s=30):
        # Kit post_quit() was observed not to terminate the headless app;
        # SIGTERM to the process group closes it in a few seconds.
        if self.process is None:
            return

        if self.process.poll() is None:
            self.quit_file.touch()
            try:
                self.process.wait(timeout=graceful_s)
            except subprocess.TimeoutExpired:
                pass

        if self.process.poll() is None:
            self._signal_group(signal.SIGTERM)
            try:
                self.process.wait(timeout=term_s)
            except subprocess.TimeoutExpired:
                self._signal_group(signal.SIGKILL)
                self.process.wait(timeout=30)

        # Children that may have survived the launcher (kit is exec'd by
        # isaac-sim.sh, but be defensive).
        for proc in isaac51_processes():
            try:
                proc.terminate()
                proc.wait(timeout=20)
            except psutil.TimeoutExpired:
                proc.kill()
            except psutil.NoSuchProcess:
                pass

        if self.log_handle:
            self.log_handle.write(
                f'\n===== {time.ctime()} STOP code='
                f'{self.process.returncode}\n'.encode())
            self.log_handle.close()
            self.log_handle = None

        self.process = None

    def _signal_group(self, sig):
        try:
            os.killpg(os.getpgid(self.process.pid), sig)
        except ProcessLookupError:
            pass

    @property
    def pid(self):
        return self.process.pid if self.process else None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.stop()
        return False
