#!/usr/bin/env python3
"""
Design of the `dense` mapping protocol: a GENERIC coverage grid of the
warehouse, identical for every scene and NOT aimed at the targets.

Candidate positions: a square lattice with step S (m), aligned to the
warehouse bounding box. A position is kept when
  - its distance to any occupied cell of the PhysX occupancy map
    (isaac_occupancy_map.py, union of the height slices) is >= CLEARANCE,
  - its distance to the footprint of every benchmark occluder with
    zmin < OCCLUDER_MAX_Z (scene_occluders.py; visual cubes without
    collision, union over all scenes) is >= CLEARANCE,
  - it is connected to the robot spawn through free space (no isolated
    pockets inside shelves or closed props).
Each position gets N yaws k*360/N (same set everywhere).

Selection uses ONLY the occupancy map and the occluders. The fraction of
GT objects within 4 m of some frame is computed afterwards, as
information (`--report-objects`), and never feeds back into the grid.

    python3 tools/analysis/dense_pose_design.py \
        --omap <npz> --occluders <yaml> --step 1.5 --yaws 6 \
        [--write-poses evaluation/config/vlmaps_mapping_positions_dense.yaml]
"""

import argparse
import json
import math
from collections import deque
from pathlib import Path

import numpy as np
import yaml
from scipy import ndimage

INDOOR = Path.home() / 'indoor'
CONFIG = INDOOR / 'evaluation' / 'config'
ROBOT_Z = 0.0635          # base_link z of the nominal poses (P*/M*)
CAMERA_DZ = 0.2158        # camera height above base_link (poses.txt)
HFOV_DEG = 2 * math.degrees(math.atan(640 / 1108.5125))   # 60.0


def load_occupancy(npz_path):
    d = np.load(npz_path, allow_pickle=False)
    meta = json.loads(str(d['meta']))
    cell = meta['cell']
    (x0, y0, _), (x1, y1, _) = meta['warehouse_bbox']
    nx = int(math.ceil((x1 - x0) / cell))
    ny = int(math.ceil((y1 - y0) / cell))
    occ = np.zeros((ny, nx), bool)
    for k in d.files:
        if k.endswith('_occupied_xy'):
            xy = d[k]
            if not len(xy):
                continue
            ix = np.clip(((xy[:, 0] - x0) / cell).astype(int), 0, nx - 1)
            iy = np.clip(((xy[:, 1] - y0) / cell).astype(int), 0, ny - 1)
            occ[iy, ix] = True
    return occ, (x0, y0, x1, y1), cell, meta


def add_occluders(occ, bounds, cell, occluders_yaml, max_z):
    x0, y0, _, _ = bounds
    with open(occluders_yaml, encoding='utf-8') as f:
        occl = yaml.safe_load(f)['occluders']
    used = 0
    for o in occl:
        if o['zmin'] >= max_z:
            continue
        ix0 = max(0, int((o['xmin'] - x0) / cell))
        ix1 = min(occ.shape[1], int(math.ceil((o['xmax'] - x0) / cell)))
        iy0 = max(0, int((o['ymin'] - y0) / cell))
        iy1 = min(occ.shape[0], int(math.ceil((o['ymax'] - y0) / cell)))
        occ[iy0:iy1, ix0:ix1] = True
        used += 1
    return used


def reachable(free, start):
    seen = np.zeros_like(free)
    if not free[start]:
        raise SystemExit('el punto de inicio no está libre')
    q = deque([start])
    seen[start] = True
    while q:
        i, j = q.popleft()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = i + di, j + dj
            if 0 <= a < free.shape[0] and 0 <= b < free.shape[1] \
                    and free[a, b] and not seen[a, b]:
                seen[a, b] = True
                q.append((a, b))
    return seen


def design(occ, bounds, cell, step, clearance, spawn):
    x0, y0, x1, y1 = bounds
    # distance (m) from every cell to the nearest occupied cell
    dist = ndimage.distance_transform_edt(~occ) * cell
    free = dist >= clearance
    sj, si = int((spawn[0] - x0) / cell), int((spawn[1] - y0) / cell)
    conn = reachable(free, (si, sj))
    xs = np.arange(x0 + step / 2, x1, step)
    ys = np.arange(y0 + step / 2, y1, step)
    pts = []
    for y in ys:
        for x in xs:
            i, j = int((y - y0) / cell), int((x - x0) / cell)
            if conn[i, j]:
                pts.append((float(x), float(y)))
    return pts, free, conn


def gt_instances():
    out = []
    for f in sorted(CONFIG.glob('*_ground_truth.yaml')):
        obj = f.name.replace('_ground_truth.yaml', '')
        gt = yaml.safe_load(open(f, encoding='utf-8'))
        targets = {v['instance'] for v in
                   gt.get('expected_nearest_instance', {}).values()}
        for name, inst in gt['instances'].items():
            out.append((obj, name, name in targets, inst['bounds']))
    return out


def bbox_dist(p, b):
    d = [max(b[lo] - v, 0.0, v - b[hi]) for v, lo, hi in
         zip(p, ('xmin', 'ymin', 'zmin'), ('xmax', 'ymax', 'zmax'))]
    return math.sqrt(sum(x * x for x in d))


def in_fov(cam, yaw_deg, b):
    # any bbox corner within the horizontal FOV (no occlusion test)
    for x in (b['xmin'], b['xmax']):
        for y in (b['ymin'], b['ymax']):
            a = math.degrees(math.atan2(y - cam[1], x - cam[0]))
            if abs((a - yaw_deg + 180) % 360 - 180) <= HFOV_DEG / 2:
                return True
    return False


def object_report(frames, radius=4.0):
    """frames: list of (x, y, yaw_deg). Fraction of GT instances with some
    frame within `radius` (3D distance camera -> bbox), and also inside
    the horizontal FOV of that frame (no occlusion test)."""
    inst = gt_instances()
    rows = []
    for obj, name, is_target, b in inst:
        dmin, fov = 1e9, False
        for x, y, yaw in frames:
            cam = (x, y, ROBOT_Z + CAMERA_DZ)
            d = bbox_dist(cam, b)
            dmin = min(dmin, d)
            if d <= radius and in_fov(cam, yaw, b):
                fov = True
        rows.append({'object': obj, 'instance': name, 'target': is_target,
                     'min_dist_m': round(dmin, 2),
                     'within': dmin <= radius, 'within_fov': fov})
    return rows


def yaw_quat(yaw_deg):
    h = math.radians(yaw_deg) / 2
    return 0.0, 0.0, math.sin(h), math.cos(h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--omap', required=True)
    ap.add_argument('--occluders', required=True)
    ap.add_argument('--step', type=float, nargs='+', default=[1.5])
    ap.add_argument('--yaws', type=int, default=6)
    ap.add_argument('--clearance', type=float, default=0.50,
                    help='Jackal circumscribed radius 0.33 m + 0.17 m')
    ap.add_argument('--occluder-max-z', type=float, default=1.0)
    ap.add_argument('--spawn', type=float, nargs=2, default=[2.926, 14.13])
    ap.add_argument('--report-objects', action='store_true')
    ap.add_argument('--write-poses', default='')
    ap.add_argument('--png', default='')
    args = ap.parse_args()

    occ, bounds, cell, meta = load_occupancy(args.omap)
    n_occl = add_occluders(occ, bounds, cell, args.occluders,
                           args.occluder_max_z)
    print(f'warehouse bbox {[round(v, 2) for v in bounds]}, celda {cell} m, '
          f'oclusores añadidos {n_occl}')
    sparse = yaml.safe_load(open(CONFIG / 'vlmaps_mapping_positions.yaml'))
    sparse_frames = []
    for p in sparse['positions'].values():
        yaw = math.degrees(math.atan2(2 * (p['qw'] * p['qz'] + p['qx'] * p['qy']),
                                      1 - 2 * (p['qy'] ** 2 + p['qz'] ** 2)))
        sparse_frames.append((p['x'], p['y'], yaw))

    designs = {}
    for step in args.step:
        pts, free, conn = design(occ, bounds, cell, step, args.clearance,
                                 args.spawn)
        frames = [(x, y, k * 360.0 / args.yaws) for x, y in pts
                  for k in range(args.yaws)]
        designs[step] = (pts, frames)
        print(f'paso {step} m: {len(pts)} posiciones x {args.yaws} yaws = '
              f'{len(frames)} frames; área libre alcanzable '
              f'{conn.sum() * cell * cell:.0f} m2')
    if args.report_objects:
        for label, frames in [('sparse24', sparse_frames)] + [
                (f'dense paso {s}', f) for s, (_, f) in designs.items()]:
            rows = object_report(frames)
            tg = [r for r in rows if r['target']]
            print(f'{label}: objetivos a <=4 m {sum(r["within"] for r in tg)}/'
                  f'{len(tg)}, a <=4 m y en FOV '
                  f'{sum(r["within_fov"] for r in tg)}/{len(tg)}; todas las '
                  f'instancias GT {sum(r["within"] for r in rows)}/{len(rows)}'
                  f' ({sum(r["within_fov"] for r in rows)} en FOV)')
            for r in tg:
                print('   ', r['object'], r['instance'], r['min_dist_m'],
                      'FOV' if r['within_fov'] else '')
    if args.write_poses:
        step = args.step[0]
        pts, frames = designs[step]
        out = Path(args.write_poses)
        if out.exists():
            raise SystemExit(f'Ya existe {out}; no se sobrescribe')
        positions = {}
        for n, (x, y, yaw) in enumerate(frames, 1):
            qx, qy, qz, qw = yaw_quat(yaw)
            positions[f'D{n:04d}'] = {
                'x': round(x, 4), 'y': round(y, 4), 'z': ROBOT_Z,
                'qx': qx, 'qy': qy, 'qz': round(qz, 9), 'qw': round(qw, 9)}
        with open(out, 'x', encoding='utf-8') as f:
            yaml.safe_dump({
                'object': 'vlmaps_mapping_dense',
                'design': {'step_m': step, 'yaws': args.yaws,
                           'clearance_m': args.clearance,
                           'occluder_max_z_m': args.occluder_max_z,
                           'omap': str(args.omap),
                           'occluders': str(args.occluders),
                           'positions': len(pts), 'frames': len(frames)},
                'positions': positions}, f, sort_keys=False)
        print(f'poses -> {out}')
    if args.png:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        x0, y0, x1, y1 = bounds
        step = args.step[0]
        pts, _ = designs[step]
        fig, ax = plt.subplots(figsize=(8, 10))
        ax.imshow(occ, origin='lower', extent=(x0, x1, y0, y1),
                  cmap='Greys')
        if pts:
            ax.scatter(*zip(*pts), s=8, c='tab:blue', label=f'dense {step} m')
        ax.scatter([f[0] for f in sparse_frames],
                   [f[1] for f in sparse_frames], s=14, c='tab:orange',
                   marker='x', label='sparse24')
        for _, name, tgt, b in gt_instances():
            if tgt:
                ax.add_patch(plt.Rectangle((b['xmin'], b['ymin']),
                                           b['xmax'] - b['xmin'],
                                           b['ymax'] - b['ymin'], fill=False,
                                           ec='tab:red', lw=1))
        ax.legend(loc='upper right')
        ax.set_aspect('equal')
        fig.savefig(args.png, dpi=120, bbox_inches='tight')
        print(f'png -> {args.png}')


if __name__ == '__main__':
    main()
