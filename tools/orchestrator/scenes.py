"""Scenario list, USD selection and prompts."""

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yaml

import config


@dataclass
class Scene:
    object_name: str
    condition: str

    @property
    def name(self):
        return f'{self.object_name}_{self.condition}'

    @property
    def usd(self) -> Optional[Path]:
        """
        Same rule as tools/capture_vlmaps_scenario.sh: first the snapshot
        preserved with the CLIPSeg results, then the scene source
        directory (only the 7 scenes without snapshot). The snapshot
        directories contain a relative symlink scene/rover ->
        src/.../isaac_description/rover so that the payload
        ./rover/graphs_diff_drive.usd of the snapshot resolves.
        """
        # Definitive run (config.RUN_TAG): the runtime copy built by
        # build_runtime_usds.py, never a silent fallback to the original.
        if config.RUN_TAG in config.TAG_SCENES and \
                self.name not in config.TAG_SCENES[config.RUN_TAG]:
            return None
        kind = config.runtime_usd_kind(self.name, self.object_name)
        if kind and self.original_usd is not None:
            path = config.runtime_usd_path(kind, self.name)
            if not path.is_file():
                raise SystemExit(
                    f'Falta la copia runtime {path}: corre '
                    'tools/orchestrator/build_runtime_usds.py')
            return path
        return self.original_usd

    @property
    def original_usd(self) -> Optional[Path]:
        snapshot = (
            config.CLIPSEG_RESULTS / self.object_name / self.condition
            / 'scene' / f'warehouse_{self.name}.usd')
        source = config.SCENE_SOURCE_DIR / f'warehouse_{self.name}.usd'

        if snapshot.is_file():
            return snapshot
        if source.is_file():
            return source
        return None

    @property
    def dataset_dir(self):
        return config.VLMAPS_DATA / self.name

    @property
    def map_file(self):
        return self.dataset_dir / 'vlmap_cam' / 'vlmaps_cam.h5df'

    def targets_file(self, protocol):
        return config.VLMAPS_TARGETS / protocol / f'{self.name}.yaml'

    def vlmaps_results_dir(self, protocol):
        return (config.VLMAPS_RESULTS / protocol / self.object_name
                / self.condition / 'csv')

    @property
    def mapping_frames_file(self):
        return config.FRAMES_DIR / f'{self.name}_mapping_world_odom.yaml'

    @property
    def mapodom_positions_file(self):
        return ((config.MAPODOM_DIR or config.FRAMES_DIR)
                / f'{self.name}_positions_mapodom.yaml')

    @property
    def positions_file(self):
        return config.CONFIG_DIR / f'{self.object_name}_positions.yaml'

    @property
    def ground_truth_file(self):
        return config.CONFIG_DIR / f'{self.object_name}_ground_truth.yaml'


def md5sum(path):
    digest = hashlib.md5()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def all_scenes():
    return [
        Scene(o, c) for o in config.OBJECTS for c in config.CONDITIONS
    ]


def parse_scenarios(spec):
    if spec == 'all':
        return all_scenes()

    by_name = {s.name: s for s in all_scenes()}
    scenes = []
    for token in spec.split(','):
        token = token.strip()
        if not token:
            continue
        if token in by_name:
            scenes.append(by_name[token])
            continue
        # Allow a whole object ("boxes") or condition ("O50").
        matches = [
            s for s in all_scenes()
            if token in (s.object_name, s.condition)
        ]
        if not matches:
            raise SystemExit(f'Escenario desconocido: {token}')
        scenes.extend(matches)

    unique = []
    for s in scenes:
        if s.name not in {u.name for u in unique}:
            unique.append(s)
    return unique


def load_prompts():
    with open(config.PROMPTS_YAML, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)['objects']


def vlmaps_query(object_name, protocol, prompts=None):
    """(query, same_as_a) of an object under VLMaps protocol A or B."""
    prompts = prompts or load_prompts()
    if protocol == 'A':
        return prompts[object_name]['prompt'], True
    if protocol != 'B':
        raise ValueError(f'Protocolo desconocido: {protocol}')
    with open(config.PROTOCOLS_YAML, 'r', encoding='utf-8') as f:
        entry = yaml.safe_load(f)['protocols']['B']['queries'][object_name]
    same = bool(entry['same_as_a'])
    if same and entry['query'] != prompts[object_name]['prompt']:
        raise ValueError(
            f'{object_name}: same_as_a pero el query B difiere del prompt A')
    return entry['query'], same
