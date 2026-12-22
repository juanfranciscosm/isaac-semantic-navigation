#!/usr/bin/env python3
"""
VLMaps target localization, variant `fov` (2026-12-02): `upstream_post`
restricted, per episode, to the positive voxels that the robot camera sees
in the first RGB-D frame of the episode (the instant at which CLIPSeg starts
perceiving). Rules fixed before any run, in
evaluation/automation/upstream_post/FOV_PROTOCOL.md.

Per episode P (start frame of tools/orchestrator/start_frame_visibility.py,
~/vlmaps_data_diagnostics/start_frames/<scene>_<P>_{depth.npz,camera.json}):

 1. Positive voxels: the same [query, other] mask as upstream_post
    (init_categories([query]) + index_map(with_init_cat=True)).
 2. Visibility: voxel centre (pcd_min + grid * cs, mapping odom) taken to
    the camera of that frame:
      T_map<-cam = (World<-odom_map)^-1 . World<-base_link . (odom<-base_link)^-1
                   . odom<-Camera      (TF at the depth stamp)
    projected with the K of /camera_info; kept if 0 <= u < W, 0 <= v < H
    (pixel = floor), z_cam > 0.1 m, the depth at that pixel is finite and
    > 0, and |z_cam - depth| <= 0.30 m.
 3. The rest of upstream_post on the kept voxels only, with the fork's
    functions unchanged: VLMap.get_pos (pool to 2D, crop, closing(3),
    gaussian(0.8) > 0.5, dilation, islands), filter_small_objects(10),
    select_nearest_obj, nearest_point_on_polygon. index_map of the loaded
    VLMap instance is replaced by a function returning the filtered mask,
    so get_pos is called as is.
 4. No kept voxel or no island after the filter: no entry for P
    (NO_DETECTION in the runner).

Islands are per episode; instance ids are 1000 * k + island (P1 -> 1000+i,
P2 -> 2000+i, ...), so the targets YAML keeps the schema read by
vlmaps_goal_provider.

    python vlmaps_localize_fov.py --scenario chair_I0 --query chair \
        --positions-file <mapodom positions> --output <yaml> \
        --data-root <root> --frames-dir <mapping frames dir> \
        --start-frames-dir ~/vlmaps_data_diagnostics/start_frames
"""

import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import yaml
from scipy.spatial.transform import Rotation

REPO = Path.cwd()
sys.path.insert(0, str(REPO / 'tools'))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import localize_vlmaps_target as fork  # noqa: E402
from vlmaps.map.vlmap import VLMap  # noqa: E402
from vlmaps_localize import standoff_goal  # noqa: E402

sys.path.insert(0, str(Path.home() / 'indoor' / 'tools' / 'analysis'))
from vlmaps_coverage import world_from_odom  # noqa: E402

AREA_THRES = 10
DEPTH_TOL_M = 0.30
MIN_Z_M = 0.1


def mat(d):
    T = np.eye(4)
    T[:3, :3] = Rotation.from_quat(d['xyzw']).as_matrix()
    T[:3, 3] = d['xyz']
    return T


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--scenario', required=True)
    parser.add_argument('--query', required=True)
    parser.add_argument('--positions-file', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--data-root',
                        default=str(Path.home() / 'vlmaps_data_benchmark'))
    parser.add_argument('--frames-dir', required=True,
                        help='dir of <scene>_mapping_world_odom.yaml')
    parser.add_argument('--start-frames-dir', required=True)
    parser.add_argument('--standoff', type=float, default=0.80)
    args = parser.parse_args()

    timings = {}
    t_all = time.monotonic()
    scene = Path(args.data_root) / args.scenario
    cfg = fork.load_config(REPO)
    vlmap = VLMap(cfg.map_config, data_dir=scene)
    vlmap.load_map(scene)
    vlmap.generate_obstacle_map()
    vlmap._init_clip()
    vlmap.init_categories([args.query])
    full_mask = np.asarray(vlmap.index_map(args.query, with_init_cat=True)
                           ).reshape(-1)
    positive = np.flatnonzero(full_mask)
    timings['index_map_s'] = time.monotonic() - t_all

    cs = float(vlmap.cs)
    pmin = np.asarray(vlmap.pcd_min, dtype=float)
    grid = np.asarray(vlmap.grid_pos, dtype=np.int64)
    gs = int(vlmap.gs)
    vox = pmin + grid[positive].astype(float) * cs        # mapping odom
    w_o_map = world_from_odom(args.scenario, Path(args.frames_dir))

    def to_xy(row, col):
        return float(pmin[0] + row * cs), float(pmin[1] + col * cs)

    with Path(args.positions_file).expanduser().open() as f:
        positions = yaml.safe_load(f)['positions']

    result = {
        'scenario': args.scenario, 'query': args.query, 'frame': 'odom',
        'postprocess': 'fov',
        'positive_voxels': int(len(positive)),
        'component_count': 0, 'instance_count': 0,
        'instance_merge_distance_m': None,
        'standoff_distance_m': float(args.standoff),
        'map_cell_size_m': cs, 'map_voxels': int(grid.shape[0]),
        'indexing': ('init_categories([query]) + index_map(with_init_cat='
                     'True) = [query, other]'),
        'fov_rules': {'depth_tolerance_m': DEPTH_TOL_M,
                      'min_z_cam_m': MIN_Z_M, 'pixel': 'floor(u), floor(v)',
                      'voxel_point': 'centre pcd_min + grid * cs',
                      'area_thres_cells': AREA_THRES,
                      'protocol': 'evaluation/automation/upstream_post/'
                                  'FOV_PROTOCOL.md'},
        'per_episode': {}, 'episodes': {}, 'instances': {},
    }

    for k, pid in enumerate(sorted(positions), start=1):
        base = Path(args.start_frames_dir) / f'{args.scenario}_{pid}'
        cam = json.load(open(f'{base}_camera.json'))
        depth = np.load(f'{base}_depth.npz')['depth']
        H, W = depth.shape
        K = np.array(cam['K'], dtype=float).reshape(3, 3)
        w_o_ep = mat(cam['world_base_link']) @ np.linalg.inv(
            mat(cam['tf_odom_base_link']))
        map_cam = (np.linalg.inv(w_o_map) @ w_o_ep
                   @ mat(cam['tf_odom_camera']))
        cam_map = np.linalg.inv(map_cam)
        pc = cam_map[:3, :3] @ vox.T + cam_map[:3, 3:4]
        z = pc[2]
        keep = np.zeros(len(positive), bool)
        front = z > MIN_Z_M
        u = np.full(len(z), -1.0)
        v = np.full(len(z), -1.0)
        u[front] = K[0, 0] * pc[0, front] / z[front] + K[0, 2]
        v[front] = K[1, 1] * pc[1, front] / z[front] + K[1, 2]
        inimg = front & (u >= 0) & (u < W) & (v >= 0) & (v < H)
        ui = np.floor(u[inimg]).astype(int)
        vi = np.floor(v[inimg]).astype(int)
        dz = depth[vi, ui]
        ok = np.isfinite(dz) & (dz > 0) & (np.abs(z[inimg] - dz)
                                             <= DEPTH_TOL_M)
        keep[np.flatnonzero(inimg)[ok]] = True
        mask = np.zeros_like(full_mask)
        mask[positive[keep]] = True

        vlmap.index_map = (lambda m: (lambda *a, **kw: m))(mask)
        contours, centers, bbox_list = vlmap.get_pos(args.query)
        kept = vlmap.filter_small_objects(bbox_list, area_thres=AREA_THRES)
        info = {'voxels_in_image': int(inimg.sum()),
                'voxels_visible': int(keep.sum()),
                'islands': len(contours), 'islands_kept': len(kept)}
        result['per_episode'][pid] = info
        result['component_count'] = max(result['component_count'],
                                        len(contours))
        result['instance_count'] = max(result['instance_count'], len(kept))
        print(f'{pid}: in_image={info["voxels_in_image"]} '
              f'visible={info["voxels_visible"]} islands={len(contours)} '
              f'kept={len(kept)}', flush=True)
        if not kept:
            continue
        pos_grid = grid[positive[keep]]
        sx, sy = float(positions[pid]['x']), float(positions[pid]['y'])
        curr = [(sx - pmin[0]) / cs, (sy - pmin[1]) / cs]
        j = int(vlmap.select_nearest_obj([centers[i] for i in kept],
                                         [bbox_list[i] for i in kept], curr))
        isl = kept[j]
        region = np.zeros((gs, gs), dtype=np.uint8)
        cv2.drawContours(region, [contours[isl][:, ::-1].astype(np.int32)
                                  .reshape(-1, 1, 2)], -1, 1, thickness=-1)
        rows, cols = np.nonzero(region)
        inside = region[pos_grid[:, 0], pos_grid[:, 1]] > 0
        cz = float(np.median(pmin[2] + pos_grid[inside if inside.any()
                                                else slice(None), 2] * cs))
        cx, cy = to_xy(*centers[isl])
        near = None
        try:
            near = to_xy(*vlmap.nearest_point_on_polygon(
                curr, contours[isl].tolist()))
        except Exception as error:
            print(f'{pid}: nearest_point_on_polygon: {error}')
        iid = 1000 * k + isl
        result['episodes'][pid] = {
            'start': {'x': sx, 'y': sy},
            'selected_instance': int(iid),
            'target': {'x': cx, 'y': cy, 'z': cz},
            'distance_to_target_m': float(np.hypot(cx - sx, cy - sy)),
            'goal': fork.make_goal(np.array([sx, sy]), (cx, cy),
                                   args.standoff),
            'nearest_point': ({'x': near[0], 'y': near[1]} if near else None),
            'goal_nearest': (standoff_goal((sx, sy), near, args.standoff)
                             if near else None),
        }
        pts = np.round(np.stack([pmin[0] + rows * cs, pmin[1] + cols * cs],
                                axis=1), 3)
        result['instances'][int(iid)] = {
            'center': [cx, cy, cz], 'voxels': int(inside.sum()),
            'cells_xy': int(len(pts)), 'points_xy': pts.tolist()}
        print(f'{pid}: island={isl} target=({cx:.3f}, {cy:.3f}, {cz:.3f})',
              flush=True)

    timings['total_s'] = time.monotonic() - t_all
    result['timings_s'] = {k: round(v, 3) for k, v in timings.items()}
    out = Path(args.output).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w') as f:
        yaml.safe_dump(result, f, sort_keys=False)
    print(f'Saved: {out}')


if __name__ == '__main__':
    main()
