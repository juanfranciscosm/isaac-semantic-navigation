"""
Runs one orchestrator step inside a fresh indoor-ros-jazzy container
(same flags as docker/ros_jazzy/run.sh: --gpus all --net=host --ipc=host,
same UID/GID, $HOME/indoor at the same path, ROS_DOMAIN_ID=0, Fast DDS).

Each step gets its own named container started with --init, so that a
timeout or Ctrl+C can stop every node cleanly with `docker kill -s INT`
followed by `docker stop`.
"""

import os
import subprocess
import time
import uuid
from pathlib import Path

import config


def _base_args(name, extra_mounts=()):
    home = str(Path.home())
    ws = str(config.INDOOR)
    hf_cache = Path.home() / '.cache' / 'indoor_docker' / 'huggingface'
    hf_cache.mkdir(parents=True, exist_ok=True)
    data = config.VLMAPS_DATA
    data.mkdir(parents=True, exist_ok=True)

    args = [
        'docker', 'run', '--rm', '--init',
        '--name', name,
        '--gpus', 'all',
        '--net=host',
        '--ipc=host',
        '--user', f'{os.getuid()}:{os.getgid()}',
        '-e', f'HOME={home}',
        '-e', 'ROS_DOMAIN_ID=0',
        '-e', 'RMW_IMPLEMENTATION=rmw_fastrtps_cpp',
        '-e', 'PYTHONUNBUFFERED=1',
        '-e', f'HF_HOME={home}/.cache/huggingface',
        '-v', f'{ws}:{ws}',
        '-v', f'{data}:{data}',
        '-v', f'{hf_cache}:{home}/.cache/huggingface',
        '-w', ws,
    ]

    profile = os.environ.get('FASTDDS_PROFILE')
    if profile:
        args += ['-e', f'FASTRTPS_DEFAULT_PROFILES_FILE={profile}']

    for host_path, container_path in extra_mounts:
        args += ['-v', f'{host_path}:{container_path}']

    return args


def run_in_container(step_name, scene_name, command, log_path, timeout_s,
                     extra_mounts=()):
    """
    Runs `command` (list) through the image entrypoint. Returns the exit
    code; raises TimeoutError after stopping the container on timeout.
    """
    name = f'indoor_{scene_name}_{step_name}_{uuid.uuid4().hex[:6]}'
    cmd = _base_args(name, extra_mounts) + [config.DOCKER_IMAGE] + command

    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    with open(log_path, 'ab') as log:
        log.write(f'\n===== {time.ctime()} {" ".join(cmd)}\n'.encode())
        log.flush()
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL)
        try:
            return proc.wait(timeout=timeout_s)
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as error:
            stop_container(name)
            try:
                proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                proc.kill()
            if isinstance(error, KeyboardInterrupt):
                raise
            raise TimeoutError(
                f'{step_name} excedió {timeout_s} s') from error


def stop_container(name, int_wait_s=25):
    subprocess.run(['docker', 'kill', '--signal=INT', name],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.monotonic() + int_wait_s
    while time.monotonic() < deadline:
        r = subprocess.run(['docker', 'inspect', name],
                           stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
        if r.returncode != 0:
            return
        time.sleep(1.0)
    subprocess.run(['docker', 'stop', '-t', '15', name],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
