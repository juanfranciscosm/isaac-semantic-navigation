"""Paths, constants and timeouts of the benchmark orchestrator."""

import os
from pathlib import Path

HOME = Path.home()

INDOOR = HOME / 'indoor'
EVALUATION = INDOOR / 'evaluation'
CONFIG_DIR = EVALUATION / 'config'
CLIPSEG_RESULTS = EVALUATION / 'benchmark_clipseg_results'
SCENE_SOURCE_DIR = (
    INDOOR / 'src' / 'isaac_indoor' / 'isaac_description'
    / 'isaac_description')
AUTOMATED_RUNS = EVALUATION / 'automated_runs'
VLMAPS_TARGETS = EVALUATION / 'vlmaps_targets'
VLMAPS_RESULTS = EVALUATION / 'vlmaps_results'
CLIPSEG_RERUN_RESULTS = EVALUATION / 'clipseg_rerun_results'

AUTOMATION = EVALUATION / 'automation'
# Queue pause (2026-12-11): if this file exists, orchestrate.py and
# start_frame_visibility.py start no new step (the running one finishes,
# its state is saved) and exit with PAUSE_EXIT; night_queue.py then stops
# cleanly. Delete it and relaunch to resume (done steps are skipped).
PAUSE_FILE = AUTOMATION / 'PAUSE'
PAUSE_EXIT = 4
PROGRESS_FILE = AUTOMATION / 'PROGRESS.txt'
STATE_CSV = AUTOMATION / 'state.csv'
LOG_DIR = AUTOMATION / 'logs'
FRAMES_DIR = AUTOMATION / 'frames'
RUNTIME_DIR = AUTOMATION / 'runtime'

MAPPING_POSITIONS = CONFIG_DIR / 'vlmaps_mapping_positions.yaml'
PROMPTS_YAML = CONFIG_DIR / 'benchmark_prompts.yaml'
PROTOCOLS_YAML = CONFIG_DIR / 'vlmaps_protocols.yaml'
VLMAPS_LOCALIZE = INDOOR / 'tools' / 'orchestrator' / 'vlmaps_localize.py'

VLMAPS_REPO = HOME / 'vlmaps_ws' / 'vlmaps'
VLMAPS_DATA = HOME / 'vlmaps_data_benchmark'
VLMAPS_BUILD_ROOT = HOME / 'vlmaps_build_root'
VLMAPS_ENV = os.environ.get('VLMAPS_ENV', 'vlmaps')

ISAAC_LAUNCHER = HOME / 'iniciar_isaac_jazzy.sh'
ISAAC_BOOT_SCRIPT = INDOOR / 'tools' / 'orchestrator' / 'isaac_boot.py'

DOCKER_IMAGE = os.environ.get('INDOOR_DOCKER_IMAGE', 'indoor-ros-jazzy')
CONTAINER_TOOLS = INDOOR / 'tools' / 'orchestrator' / 'container'

OBJECTS = [
    'boxes',
    'cargo_vehicle',
    'chair',
    'computer',
    'cylindrical_container',
    'door',
    'drinks_machine',
    'electrical_panel',
    'extinguisher',
    'medical_bag',
]

CONDITIONS = ['I0', 'I25', 'I50', 'O20', 'O50', 'O80']

# VLMaps query protocols (evaluation/config/vlmaps_protocols.yaml):
#   A = exact CLIPSeg prompt, B = short category name. Same map.
PROTOCOLS = ['A', 'B']

STEPS = ['capture', 'build',
         'localize_A', 'localize_B',
         'eval_vlmaps_A', 'eval_vlmaps_B',
         'eval_clipseg']

# Steps that need a running Isaac Sim instance.
ISAAC_STEPS = {'capture', 'eval_vlmaps_A', 'eval_vlmaps_B', 'eval_clipseg'}

# Wall-clock timeouts (s). One retry per step (MAX_ATTEMPTS = 2).
TIMEOUTS = {
    'isaac_boot': 900,       # first boot compiles shaders / downloads S3
    'isaac_ready': 300,      # ROS topics, services and TF after Play
    'capture': 1200,
    'build': 3600,
    'localize_A': 1200,
    'localize_B': 1200,
    'eval_vlmaps_A': 4 * 1000 + 600,   # runner watchdog is 900 s / episode
    'eval_vlmaps_B': 4 * 1000 + 600,
    'eval_clipseg': 4 * 1000 + 600,
}
MAX_ATTEMPTS = 2

# Consistency of World<-odom over the 24 mapping frames.
MAPPING_FRAME_MAX_XY_M = 0.05
MAPPING_FRAME_MAX_YAW_DEG = 1.0

EXPECTED_MAPPING_SAMPLES = 24

# Capture policy (2026-11-27, evaluation/automation/diagnostics/payload/):
# the capture opens a byte-identical copy of the scene USD placed outside
# scene/, so its ./rover/graphs_diff_drive.usd payload does not resolve, as
# in the author's captures (the capture only teleports; the drive graph
# drives the wheels every tick and amplifies the push-out of the robot at
# M006). The Isaac log must show 'Could not open asset' for that payload.
# The eval steps keep the original USD with the payload resolved.
CAPTURE_USD_DIR = RUNTIME_DIR / 'capture_usd'
CAPTURE_UNRESOLVED_PAYLOAD = './rover/graphs_diff_drive.usd'

# Frame acceptance rule (fixed before launching, same for every scene
# captured with it): consistency against the ACTUAL robot pose
# (MAPPING_FRAME_MAX_XY_M / _YAW_DEG), displacement from the nominal Mxxx
# < 0.5 m and tilt < 10 deg. mapping_pose_runner gets --pose-tolerance 0.5
# so that its own 0.15 m check does not abort first. A rejected scene is
# failed without retry.
CAPTURE_POSE_SOURCE = 'actual'
CAPTURE_MAX_DISPLACEMENT_M = 0.5
CAPTURE_MAX_TILT_DEG = 10.0
CAPTURE_RUNNER_POSE_TOLERANCE_M = 0.5
REJECTED_CAPTURES = HOME / 'vlmaps_data_rejected'

# Per-run output files (rebound by use_mapping_protocol).
AUTOMATION_RUN_DIR = AUTOMATION
METRICS_CSV = AUTOMATION_RUN_DIR / 'metrics.csv'
RESOURCES_DIR = AUTOMATION_RUN_DIR / 'resources'

# Capture-only USD override (decided 2026-11-27,
# evaluation/automation/diagnostics/eval_start_pose/README.md): these 8
# USDs were saved with the robot teleported to P1 (base_link with a local
# offset). For CAPTURE ONLY, in both mapping protocols, the runtime copy
# gets the authored attributes of the /World/jackal_basic subtree set to
# the values of the I0 USD of the same family. Lights and occluders are
# not touched; the evaluation keeps the original USD.
CAPTURE_ROBOT_OVERRIDE_SCENES = {
    'chair_I50', 'computer_I25', 'computer_I50', 'computer_O80',
    'door_I50', 'drinks_machine_I25', 'drinks_machine_I50',
    'medical_bag_I50',
}
CAPTURE_ROBOT_OVERRIDE_TOOL = INDOOR / 'tools' / 'orchestrator' / \
    'usd_capture_override.py'
ISAAC_PYTHON = HOME / 'isaacsim_5.1' / 'python.sh'
ISAAC_USD_LIBS = (HOME / 'isaacsim_5.1' / 'extscache'
                  / 'omni.usd.libs-1.0.1+69cbf6ad.lx64.r.cp311')

# Mapping protocols. `sparse24` = the author's 24 poses (default; every
# path above). `dense` = generic coverage grid (2.0 m x 6 yaws, 696
# frames, evaluation/automation/diagnostics/dense_design/DESIGN.md); only
# the mapping poses change, outputs are fully separated.
MAPPING_PROTOCOL = 'sparse24'
MAPPING_PROTOCOLS = ['sparse24', 'dense']
DENSE_MAPPING_POSITIONS = CONFIG_DIR / 'vlmaps_mapping_positions_dense.yaml'


def use_mapping_protocol(name):
    """Rebind the per-protocol paths. sparse24 leaves everything as is."""
    global MAPPING_PROTOCOL, MAPPING_POSITIONS, EXPECTED_MAPPING_SAMPLES
    global VLMAPS_DATA, VLMAPS_TARGETS, VLMAPS_RESULTS, AUTOMATION_RUN_DIR
    global STATE_CSV, LOG_DIR, FRAMES_DIR, RUNTIME_DIR, METRICS_CSV
    global RESOURCES_DIR, CAPTURE_USD_DIR, REJECTED_CAPTURES, STEPS
    if name not in MAPPING_PROTOCOLS:
        raise SystemExit(f'Protocolo de mapeo desconocido: {name}')
    MAPPING_PROTOCOL = name
    if name == 'sparse24':
        return
    import yaml
    MAPPING_POSITIONS = DENSE_MAPPING_POSITIONS
    with open(MAPPING_POSITIONS, encoding='utf-8') as f:
        EXPECTED_MAPPING_SAMPLES = len(yaml.safe_load(f)['positions'])
    VLMAPS_DATA = HOME / 'vlmaps_data_benchmark_dense'
    VLMAPS_TARGETS = EVALUATION / 'vlmaps_targets_dense'
    VLMAPS_RESULTS = EVALUATION / 'vlmaps_results_dense'
    AUTOMATION_RUN_DIR = AUTOMATION / 'dense'
    STATE_CSV = AUTOMATION_RUN_DIR / 'state.csv'
    LOG_DIR = AUTOMATION_RUN_DIR / 'logs'
    FRAMES_DIR = AUTOMATION_RUN_DIR / 'frames'
    RUNTIME_DIR = AUTOMATION_RUN_DIR / 'runtime'
    METRICS_CSV = AUTOMATION_RUN_DIR / 'metrics.csv'
    RESOURCES_DIR = AUTOMATION_RUN_DIR / 'resources'
    CAPTURE_USD_DIR = RUNTIME_DIR / 'capture_usd'
    REJECTED_CAPTURES = HOME / 'vlmaps_data_rejected' / 'dense'
    # 3.26 s per pose (settle 3 s) -> ~38 min for 696 poses; build ~10 min
    TIMEOUTS['capture'] = int(600 + 4.0 * EXPECTED_MAPPING_SAMPLES)
    TIMEOUTS['build'] = 3 * 3600
    # CLIPSeg does not build a map: its evaluation does not depend on the
    # mapping protocol and is not repeated for dense.
    STEPS = [s for s in STEPS if s != 'eval_clipseg']


# Post-processing of the VLMaps query (2026-12-02). `merge2m` (default) =
# the fork script localize_vlmaps_target.py (8-connected components in xy,
# union-find merge at 2.0 m, median), every path above unchanged.
# `upstream_post` = the published VLMaps get_pos / get_nearest_pos
# (tools/orchestrator/vlmaps_localize_upstream.py), same [query, other]
# scoring and the same maps; only localize and eval run, with fully
# separated outputs. Must be applied after use_mapping_protocol.
POSTPROCESS = 'merge2m'
POSTPROCESSES = ['merge2m', 'upstream_post', 'fov']
# `fov` = upstream_post restricted per episode to the voxels visible in the
# first camera frame (evaluation/automation/upstream_post/FOV_PROTOCOL.md).
START_FRAMES_DIR = HOME / 'vlmaps_data_diagnostics' / 'start_frames'
# Where the P1-P4 positions in mapping odom are written (None = FRAMES_DIR).
MAPODOM_DIR = None
# State of the mapping protocol, for the capture/build dependencies of a
# post-processing variant (None = STATE_CSV).
MAPPING_STATE_CSV = None


def use_postprocess(name):
    global POSTPROCESS, VLMAPS_LOCALIZE, VLMAPS_TARGETS, VLMAPS_RESULTS
    global AUTOMATION_RUN_DIR, STATE_CSV, LOG_DIR, RUNTIME_DIR, METRICS_CSV
    global RESOURCES_DIR, MAPODOM_DIR, STEPS
    if name not in POSTPROCESSES:
        raise SystemExit(f'Postproceso desconocido: {name}')
    POSTPROCESS = name
    if name == 'merge2m':
        return
    global MAPPING_STATE_CSV
    # capture/build of the mapping protocol: read-only dependency source
    MAPPING_STATE_CSV = STATE_CSV
    suffix = '' if MAPPING_PROTOCOL == 'sparse24' else f'_{MAPPING_PROTOCOL}'
    VLMAPS_LOCALIZE = (INDOOR / 'tools' / 'orchestrator'
                       / ('vlmaps_localize_upstream.py'
                          if name == 'upstream_post'
                          else f'vlmaps_localize_{name}.py'))
    VLMAPS_TARGETS = EVALUATION / f'vlmaps_targets_{name}{suffix}'
    VLMAPS_RESULTS = EVALUATION / f'vlmaps_results_{name}{suffix}'
    AUTOMATION_RUN_DIR = AUTOMATION / name / MAPPING_PROTOCOL
    STATE_CSV = AUTOMATION_RUN_DIR / 'state.csv'
    LOG_DIR = AUTOMATION_RUN_DIR / 'logs'
    RUNTIME_DIR = AUTOMATION_RUN_DIR / 'runtime'
    METRICS_CSV = AUTOMATION_RUN_DIR / 'metrics.csv'
    RESOURCES_DIR = AUTOMATION_RUN_DIR / 'resources'
    MAPODOM_DIR = AUTOMATION_RUN_DIR / 'frames'
    # maps and captures are reused: only the query and the evaluation run
    STEPS = [s for s in STEPS if s.startswith(('localize_', 'eval_vlmaps_'))]


# -----------------------------------------------------------------
# Definitive run (2026-12-09, checklist "corrida definitiva del benchmark")
# -----------------------------------------------------------------
# A run tag separates every output of the run (state, logs, results,
# datasets, targets) from the earlier runs, which are never touched.
#   final    = CLIPSeg with the threshold given by --clipseg-threshold, on
#              runtime USD copies: semantic labels for UNLABELLED_OBJECTS
#              (so mask_iou exists for the 10 objects) and LIGHTFIX.
#   lightfix = only the LIGHTFIX scenes (VLMaps maps / variants on them).
#   o20_as_provided = only extinguisher_O20, original USD as delivered by the
#              author (origin/main 9ee5198); its effective occluder equals
#              the one of the extinguisher_O50 snapshot used in the runs.
#   occfix   = only the OCCFIX scenes, runtime copies with the corrected
#              occluder (approved by the author 2026-12-11; same bytes as
#              src/.../warehouse_<scene>_occfix.usd).
# Scenes without a runtime copy use the original USD (same md5 as before).
RUN_TAG = None
RUN_TAGS = ['final', 'lightfix', 'o20_as_provided', 'occfix']
UNLABELLED_OBJECTS = ['chair', 'computer', 'door', 'drinks_machine',
                      'medical_bag']
LIGHTFIX_ATTR = ('/World/Warehouse_Empty_small_realtime/RectLight'
                 '.inputs:intensity')
# Main RectLight as in the other scenes of the same condition (I25 = 3750,
# I50 = 2500): electrical_panel_I25 did not author it (I0 value) and
# cargo_vehicle_I50 kept the I25 value (luminance_table.md 0.999 / 0.875).
LIGHTFIX = {
    'electrical_panel_I25': 3750.0,
    'cargo_vehicle_I50': 2500.0,
}
# Occluder correction (tools/orchestrator/occfix.py), approved by the author
# 2026-12-11: the scenes whose occluder breaks the rule, plus the three
# electrical_panel O scenes (object height = panel box only, without the
# conduit, the author's clarification). The rule and values live in
# occfix.py / runtime_usd/occfix/. The 2026-12-10 proposal (6 scenes with
# extinguisher_O20, conduit included) is archived as occfix_proposal_v1.
OCCFIX = ['extinguisher_O50',
          'cylindrical_container_O50', 'cylindrical_container_O80',
          'electrical_panel_O20', 'electrical_panel_O50',
          'electrical_panel_O80']
# Tags restricted to a few scenes: any other scene has no USD under them.
TAG_SCENES = {
    'lightfix': list(LIGHTFIX),
    'o20_as_provided': ['extinguisher_O20'],
    'occfix': OCCFIX,
}
# <kind>/<scene>/warehouse_<scene>.usd + rover -> SCENE_SOURCE_DIR/rover
RUNTIME_USD_DIR = AUTOMATION / 'runtime_usd'
RUNTIME_USD_TOOL = INDOOR / 'tools' / 'orchestrator' / 'usd_runtime_variant.py'
CLIPSEG_THRESHOLD = None      # None = benchmark_prompts.yaml
OVERLAYS = False              # per-episode overlays (eval steps)
OVERLAYS_DIR = None


def runtime_usd_kind(scene_name, object_name):
    """'lightfix' | 'labels' | None (original USD) under RUN_TAG."""
    if RUN_TAG is None:
        return None
    if RUN_TAG == 'occfix':
        return 'occfix' if scene_name in OCCFIX else None
    if scene_name in LIGHTFIX:
        return 'lightfix'
    if RUN_TAG == 'final' and object_name in UNLABELLED_OBJECTS:
        return 'labels'
    return None


def runtime_usd_path(kind, scene_name):
    return (RUNTIME_USD_DIR / kind / scene_name
            / f'warehouse_{scene_name}.usd')


def use_run_tag(tag):
    """Rebind every output path of the run. Must be applied after
    use_mapping_protocol and use_postprocess."""
    global RUN_TAG, VLMAPS_DATA, VLMAPS_TARGETS, VLMAPS_RESULTS
    global CLIPSEG_RERUN_RESULTS, START_FRAMES_DIR, REJECTED_CAPTURES
    global AUTOMATION_RUN_DIR, STATE_CSV, LOG_DIR, FRAMES_DIR, RUNTIME_DIR
    global METRICS_CSV, RESOURCES_DIR, CAPTURE_USD_DIR, MAPODOM_DIR
    global MAPPING_STATE_CSV, OVERLAYS_DIR
    if tag is None:
        return
    if tag not in RUN_TAGS:
        raise SystemExit(f'Etiqueta de corrida desconocida: {tag}')
    RUN_TAG = tag

    def tagged(p):
        return p.with_name(f'{p.name}_{tag}')

    VLMAPS_DATA = tagged(VLMAPS_DATA)
    VLMAPS_TARGETS = tagged(VLMAPS_TARGETS)
    VLMAPS_RESULTS = tagged(VLMAPS_RESULTS)
    CLIPSEG_RERUN_RESULTS = EVALUATION / f'clipseg_{tag}_results'
    START_FRAMES_DIR = tagged(START_FRAMES_DIR)
    REJECTED_CAPTURES = tagged(REJECTED_CAPTURES)
    # mapping-protocol directory (capture/build state, mapping frames)
    proto = AUTOMATION / tag / (
        '.' if MAPPING_PROTOCOL == 'sparse24' else MAPPING_PROTOCOL)
    FRAMES_DIR = proto / 'frames'
    if MAPPING_STATE_CSV is not None:
        MAPPING_STATE_CSV = proto / 'state.csv'
    AUTOMATION_RUN_DIR = AUTOMATION / tag / \
        AUTOMATION_RUN_DIR.relative_to(AUTOMATION)
    STATE_CSV = AUTOMATION_RUN_DIR / 'state.csv'
    LOG_DIR = AUTOMATION_RUN_DIR / 'logs'
    RUNTIME_DIR = AUTOMATION_RUN_DIR / 'runtime'
    METRICS_CSV = AUTOMATION_RUN_DIR / 'metrics.csv'
    RESOURCES_DIR = AUTOMATION_RUN_DIR / 'resources'
    CAPTURE_USD_DIR = RUNTIME_DIR / 'capture_usd'
    if MAPODOM_DIR is not None:
        MAPODOM_DIR = AUTOMATION_RUN_DIR / 'frames'
    OVERLAYS_DIR = AUTOMATION_RUN_DIR / 'overlays'
