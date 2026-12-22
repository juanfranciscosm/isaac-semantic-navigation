#!/usr/bin/env python3
"""
VLMaps target localization with the post-processing of the PUBLISHED VLMaps
(variant `upstream_post`). Runs in the `vlmaps` conda env with cwd = the
fork repo, like vlmaps_localize.py, and writes a targets YAML with the same
schema, so vlmaps_goal_provider uses it unchanged.

Only the post-processing changes with respect to vlmaps_localize.py (fork
script: connected components + union-find merge at 2.0 m + median). The
scoring is the same: [query, "other"]. It is obtained through the fork's
own path, init_categories([query]) + index_map(query, with_init_cat=True):
get_lseg_score([query], add_other=True) and argmax, identical to
index_map(query, with_init_cat=False); find_similar_category_id returns the
exact match and never calls the OpenAI API.

Fork functions called unchanged (no reimplementation):

  Map.generate_obstacle_map()      as lang_robot.setup (h 0-1.5 m): defines
                                   the crop rmin..rmax, cmin..cmax
  VLMap.get_pos(query)             mask 3D -> pool_3d_label_to_2d -> crop
                                   -> binary_closing(3) -> gaussian(0.8) > 0.5
                                   -> binary_dilation -> get_segment_islands_pos
  Map.filter_small_objects(.., 10) as Map.get_nearest_pos (move_to_object)
  Map.select_nearest_obj           nearest island (distance to its bbox)
  Map.nearest_point_on_polygon     nearest contour point (informative: the
                                   provider recomputes it from the real
                                   robot pose of each episode)

Outputs per episode (mapping odom frame):

  target         centre of the selected island (get_pos centre = centre of
                 its bbox, in map cells); z = median of the positive voxels
                 whose cell lies inside the island
  points_xy      cells of the island (filled contour); the provider takes the
                 one nearest to the robot (= nearest contour point) and puts
                 the goal 0.8 m before it (standoff rule of the benchmark)
  goal           legacy centre goal (fork make_goal), only for goal_mode=center

If no island survives, episodes is empty (the runner records NO_DETECTION;
the published get_nearest_pos returns the current pose, i.e. no motion).

    python vlmaps_localize_upstream.py --scenario boxes_I0 --query box \
        --positions-file <mapodom positions> --output <yaml> [--data-root ..]
"""

import argparse
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import yaml

REPO = Path.cwd()
sys.path.insert(0, str(REPO / 'tools'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import localize_vlmaps_target as fork  # noqa: E402
from vlmaps.map.vlmap import VLMap  # noqa: E402
from vlmaps_localize import standoff_goal  # noqa: E402

AREA_THRES = 10   # Map.get_nearest_pos -> filter_small_objects(area_thres=10)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--scenario', required=True)
    parser.add_argument('--query', required=True)
    parser.add_argument('--positions-file', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--data-root',
                        default=str(Path.home() / 'vlmaps_data_benchmark'))
    parser.add_argument('--standoff', type=float, default=0.80)
    args = parser.parse_args()

    timings = {}
    t_all = time.monotonic()
    scene = Path(args.data_root) / args.scenario
    if not (scene / 'vlmap_cam' / 'vlmaps_cam.h5df').exists():
        raise RuntimeError(f'VLMap not found for {args.scenario}')

    t = time.monotonic()
    cfg = fork.load_config(REPO)
    vlmap = VLMap(cfg.map_config, data_dir=scene)
    vlmap.load_map(scene)
    vlmap.generate_obstacle_map()
    timings['map_load_s'] = time.monotonic() - t

    t = time.monotonic()
    vlmap._init_clip()
    timings['clip_init_s'] = time.monotonic() - t

    t = time.monotonic()
    vlmap.init_categories([args.query])
    mask = np.asarray(vlmap.index_map(args.query, with_init_cat=True)
                      ).reshape(-1)
    positive = np.flatnonzero(mask)
    timings['index_map_s'] = time.monotonic() - t

    t = time.monotonic()
    contours, centers, bbox_list = vlmap.get_pos(args.query)
    kept = vlmap.filter_small_objects(bbox_list, area_thres=AREA_THRES)
    timings['get_pos_s'] = time.monotonic() - t

    cs = float(vlmap.cs)
    pmin = np.asarray(vlmap.pcd_min, dtype=float)
    grid = np.asarray(vlmap.grid_pos, dtype=np.int64)

    def to_xy(row, col):
        return float(pmin[0] + row * cs), float(pmin[1] + col * cs)

    gs = int(vlmap.gs)
    pos_grid = grid[positive]
    islands = []
    for i, (cont, cen, bb) in enumerate(zip(contours, centers, bbox_list)):
        region = np.zeros((gs, gs), dtype=np.uint8)
        # contours are (row, col); cv2 wants (x=col, y=row)
        cv2.drawContours(region, [cont[:, ::-1].astype(np.int32)
                                  .reshape(-1, 1, 2)], -1, 1, thickness=-1)
        rows, cols = np.nonzero(region)
        inside = region[pos_grid[:, 0], pos_grid[:, 1]] > 0
        z = (pmin[2] + pos_grid[inside, 2] * cs) if inside.any() else None
        cx, cy = to_xy(cen[0], cen[1])
        islands.append({
            'index': i,
            'kept': i in kept,
            'bbox_cells': [int(v) for v in bb],
            'bbox_area_cells': int((bb[1] - bb[0]) * (bb[3] - bb[2])),
            'region_cells': int(len(rows)),
            'positive_voxels': int(inside.sum()),
            'center': [cx, cy,
                       float(np.median(z)) if z is not None else None],
            'rows': rows, 'cols': cols,
        })

    result = {
        'scenario': args.scenario,
        'query': args.query,
        'frame': 'odom',
        'postprocess': 'upstream_post',
        'positive_voxels': int(len(positive)),
        'component_count': int(len(islands)),
        'instance_count': int(len(kept)),
        'instance_merge_distance_m': None,
        'standoff_distance_m': float(args.standoff),
        'map_cell_size_m': cs,
        'map_voxels': int(grid.shape[0]),
        'indexing': ('init_categories([query]) + index_map(with_init_cat='
                     'True) = [query, other]'),
        'upstream': {
            'obstacle_map': 'generate_obstacle_map() defaults (0-1.5 m)',
            'crop_cells': [int(vlmap.rmin), int(vlmap.rmax),
                           int(vlmap.cmin), int(vlmap.cmax)],
            'area_thres_cells': AREA_THRES,
            'islands': [{k: v for k, v in s.items()
                         if k not in ('rows', 'cols')} for s in islands],
        },
        'episodes': {},
        'instances': {},
    }

    with Path(args.positions_file).expanduser().open() as f:
        positions = yaml.safe_load(f)['positions']

    used = set()
    if kept:
        k_centers = [centers[i] for i in kept]
        k_bbox = [bbox_list[i] for i in kept]
        for pid, pose in positions.items():
            sx, sy = float(pose['x']), float(pose['y'])
            curr = [(sx - pmin[0]) / cs, (sy - pmin[1]) / cs]
            j = int(vlmap.select_nearest_obj(k_centers, k_bbox, curr))
            isl = islands[kept[j]]
            near = None
            try:
                near = vlmap.nearest_point_on_polygon(
                    curr, contours[kept[j]].tolist())
            except Exception as error:  # degenerate polygon
                print(f'{pid}: nearest_point_on_polygon: {error}')
            cx, cy, cz = isl['center']
            if cz is None:
                cz = float(np.median(pmin[2] + pos_grid[:, 2] * cs))
            near_xy = to_xy(*near) if near is not None else None
            used.add(isl['index'])
            result['episodes'][pid] = {
                'start': {'x': sx, 'y': sy},
                'selected_instance': int(isl['index']),
                'target': {'x': cx, 'y': cy, 'z': cz},
                'distance_to_target_m': float(np.hypot(cx - sx, cy - sy)),
                'goal': fork.make_goal(np.array([sx, sy]), (cx, cy),
                                       args.standoff),
                'nearest_point': ({'x': near_xy[0], 'y': near_xy[1]}
                                  if near_xy else None),
                'goal_nearest': (standoff_goal((sx, sy), near_xy,
                                               args.standoff)
                                 if near_xy else None),
            }
            print(f'{pid}: island={isl["index"]} target=({cx:.3f}, '
                  f'{cy:.3f}, {cz:.3f}) nearest={near_xy}')

    for i in sorted(used):
        isl = islands[i]
        pts = np.round(np.stack([pmin[0] + isl['rows'] * cs,
                                 pmin[1] + isl['cols'] * cs], axis=1), 3)
        result['instances'][i] = {
            'center': isl['center'],
            'voxels': isl['positive_voxels'],
            'cells_xy': int(len(pts)),
            'points_xy': pts.tolist(),
        }

    timings['total_s'] = time.monotonic() - t_all
    result['timings_s'] = {k: round(v, 3) for k, v in timings.items()}
    print(f"positive voxels: {result['positive_voxels']} | islands: "
          f"{len(islands)} | kept (area > {AREA_THRES}): {len(kept)} | "
          f"timings: {result['timings_s']}")

    out = Path(args.output).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w') as f:
        yaml.safe_dump(result, f, sort_keys=False)
    print(f'Saved: {out}')


if __name__ == '__main__':
    main()
