#!/usr/bin/env python3
"""
VLMaps target localization for the benchmark (runs in the `vlmaps` conda
env, cwd = the fork repo, like tools/localize_vlmaps_target.py).

It reproduces main() of the fork's tools/localize_vlmaps_target.py step by
step, calling the fork's own functions unchanged (load_config,
connected_components, merge_components, select_nearest_instance,
make_goal), so `target`, `selected_instance` and the legacy `goal` are
identical to the fork script. On top of that it exports what the goal
provider needs to navigate like the published VLMaps
(lang_robot.move_to_object -> map.get_nearest_pos, i.e. to the point of
the selected object closest to the robot, not to its centre):

  instances.<id>.points_xy   unique 2D cells (x, y) of the instance in the
                             mapping odom frame, one per map cell (cs)
  episodes.<P>.nearest_point nearest instance point to the nominal start
                             (informative; the provider recomputes it from
                             the robot pose of each episode)
  episodes.<P>.goal_nearest  goal from that point with the
                             semantic_localizer rule (informative)

and per-phase timings (map load, CLIP init, index_map, clustering).

If the query has no positive voxels it writes the file with
positive_voxels: 0 and episodes: {} and exits 0 (the fork script raises
"No semantic voxels" instead).

    python vlmaps_localize.py --scenario boxes_I0 --query box \
        --positions-file <mapodom positions> --output <yaml>

--vocabulary FILE (diagnostic): indexing of the published VLMaps
(application/index_map.py, object_goal_navigation.py): init_categories(
<vocabulary>) + index_map(query, with_init_cat=True), i.e. argmax over
the whole vocabulary + "other" instead of [query, "other"]. The query must
be in the vocabulary (exact match; find_similar_category_id would
otherwise call the OpenAI API). Without it, the default indexing of the
fork script (with_init_cat=False) is unchanged.
"""

import argparse
import math
import sys
import time
from pathlib import Path

import numpy as np
import yaml

REPO = Path.cwd()
sys.path.insert(0, str(REPO / 'tools'))

import localize_vlmaps_target as fork  # noqa: E402
from vlmaps.map.vlmap import VLMap  # noqa: E402


def standoff_goal(robot_xy, point_xy, standoff, margin=0.05):
    """Same rule as semantic_localizer / vlmaps_goal_provider.frames."""
    dx = float(point_xy[0]) - float(robot_xy[0])
    dy = float(point_xy[1]) - float(robot_xy[1])
    d = math.hypot(dx, dy)
    if d <= standoff + margin:
        return None
    gx = float(point_xy[0]) - standoff * dx / d
    gy = float(point_xy[1]) - standoff * dy / d
    yaw = math.atan2(float(point_xy[1]) - gy, float(point_xy[0]) - gx)
    return {'x': gx, 'y': gy, 'yaw': yaw,
            'qz': math.sin(yaw / 2.0), 'qw': math.cos(yaw / 2.0)}


def unique_xy(points, cs):
    """One (x, y) per occupied map cell, rounded to mm."""
    xy = np.asarray(points, dtype=float)[:, :2]
    cells = np.round(xy / cs).astype(np.int64)
    _, idx = np.unique(cells, axis=0, return_index=True)
    return np.round(xy[np.sort(idx)], 3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--scenario', required=True)
    parser.add_argument('--query', required=True)
    parser.add_argument('--positions-file', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--data-root',
                        default=str(Path.home() / 'vlmaps_data_benchmark'),
                        help='Dataset root (dense: ~/vlmaps_data_benchmark_'
                             'dense).')
    parser.add_argument('--instance-merge-distance', type=float, default=2.0)
    parser.add_argument('--standoff', type=float, default=0.80)
    parser.add_argument('--vocabulary', default=None,
                        help='YAML with a fixed `categories` list')
    args = parser.parse_args()

    vocabulary = None
    if args.vocabulary:
        with open(args.vocabulary, 'r', encoding='utf-8') as f:
            vocabulary = list(yaml.safe_load(f)['categories'])
        if args.query not in vocabulary:
            raise SystemExit(f'"{args.query}" no está en el vocabulario')

    timings = {}
    t_all = time.monotonic()

    scene = Path(args.data_root) / args.scenario
    if not (scene / 'vlmap_cam' / 'vlmaps_cam.h5df').exists():
        raise RuntimeError(f'VLMap not found for {args.scenario}')

    t = time.monotonic()
    cfg = fork.load_config(REPO)
    vlmap = VLMap(cfg.map_config, data_dir=scene)
    vlmap.load_map(scene)
    timings['map_load_s'] = time.monotonic() - t

    t = time.monotonic()
    vlmap._init_clip()
    timings['clip_init_s'] = time.monotonic() - t

    t = time.monotonic()
    if vocabulary is None:
        mask = np.asarray(
            vlmap.index_map(args.query, with_init_cat=False)).reshape(-1)
    else:
        vlmap.init_categories(vocabulary)
        mask = np.asarray(
            vlmap.index_map(args.query, with_init_cat=True)).reshape(-1)
    positive = np.flatnonzero(mask)
    timings['index_map_s'] = time.monotonic() - t

    result = {
        'scenario': args.scenario,
        'query': args.query,
        'frame': 'odom',
        'positive_voxels': int(len(positive)),
        'component_count': 0,
        'instance_count': 0,
        'instance_merge_distance_m': float(args.instance_merge_distance),
        'standoff_distance_m': float(args.standoff),
        'map_cell_size_m': float(vlmap.cs),
        'map_voxels': int(np.asarray(vlmap.grid_pos).shape[0]),
        'indexing': ('with_init_cat=False ([query, other])'
                     if vocabulary is None else
                     f'init_categories({args.vocabulary}, '
                     f'{len(vocabulary)} + other)'),
        'episodes': {},
        'instances': {},
    }

    if len(positive) == 0:
        print(f"No semantic voxels for query '{args.query}'")
    else:
        t = time.monotonic()
        grid = np.asarray(vlmap.grid_pos[positive], dtype=np.int32)
        metric = (np.asarray(vlmap.pcd_min, dtype=float)
                  + grid.astype(float) * float(vlmap.cs))
        components = fork.connected_components(metric, grid)
        instances = fork.merge_components(
            components, args.instance_merge_distance)
        timings['clustering_s'] = time.monotonic() - t

        result['component_count'] = int(len(components))
        result['instance_count'] = int(len(instances))

        with Path(args.positions_file).expanduser().open() as f:
            positions = yaml.safe_load(f)['positions']

        used = set()
        for position_id, pose in positions.items():
            start_xy = np.array([float(pose['x']), float(pose['y'])])
            selected = fork.select_nearest_instance(instances, start_xy)
            if selected is None:
                raise RuntimeError(f'No instance for {position_id}')
            instance_id, instance, distance = selected
            center = instance['center']
            goal = fork.make_goal(start_xy, center[:2], args.standoff)

            pts = unique_xy(instance['points'], vlmap.cs)
            d = np.hypot(pts[:, 0] - start_xy[0], pts[:, 1] - start_xy[1])
            nearest = pts[int(np.argmin(d))]
            used.add(int(instance_id))

            result['episodes'][position_id] = {
                'start': {'x': float(start_xy[0]), 'y': float(start_xy[1])},
                'selected_instance': int(instance_id),
                'target': {'x': float(center[0]), 'y': float(center[1]),
                           'z': float(center[2])},
                'distance_to_target_m': float(distance),
                'goal': goal,
                'nearest_point': {'x': float(nearest[0]),
                                  'y': float(nearest[1])},
                'distance_to_nearest_point_m': float(d.min()),
                'goal_nearest': standoff_goal(
                    start_xy, nearest, args.standoff),
            }
            print(f'{position_id}: instance={instance_id} '
                  f'target=({center[0]:.3f}, {center[1]:.3f}, '
                  f'{center[2]:.3f}) nearest=({nearest[0]:.3f}, '
                  f'{nearest[1]:.3f}) d={d.min():.3f} m')

        for instance_id in sorted(used):
            instance = instances[instance_id]
            pts = unique_xy(instance['points'], vlmap.cs)
            result['instances'][instance_id] = {
                'center': [float(v) for v in instance['center']],
                'voxels': int(instance['voxels']),
                'cells_xy': int(len(pts)),
                'points_xy': pts.tolist(),
            }

    timings['total_s'] = time.monotonic() - t_all
    result['timings_s'] = {k: round(v, 3) for k, v in timings.items()}

    print(f"positive voxels: {result['positive_voxels']} | "
          f"components: {result['component_count']} | "
          f"instances: {result['instance_count']} | "
          f"timings: {result['timings_s']}")

    out = Path(args.output).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w') as f:
        yaml.safe_dump(result, f, sort_keys=False)
    print(f'Saved: {out}')


if __name__ == '__main__':
    main()
