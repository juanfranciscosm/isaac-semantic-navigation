#!/usr/bin/env python3
"""
Builds the runtime USD copies of the definitive run (2026-12-09) under
evaluation/automation/runtime_usd/<kind>/<scene>/ and writes
evaluation/automation/runtime_usd/manifest.csv:

  labels   : the 5 objects without semantic label in their USD (chair,
             computer, door, drinks_machine, medical_bag), every condition:
             label `<object>` on the GT entity prims of
             evaluation/config/<object>_ground_truth.yaml.
  lightfix : config.LIGHTFIX (electrical_panel_I25 RectLight 3750,
             cargo_vehicle_I50 RectLight 2500).

Each copy is made and verified by usd_runtime_variant.py (dst differs from
the original only in those specs). Next to it goes a symlink
rover -> src/.../isaac_description/rover, so the relative payload
./rover/graphs_diff_drive.usd resolves exactly as for the original. The
original USDs are only read. An existing copy is never rebuilt: it is
checked against the manifest (md5 of source and copy).

    python3 tools/orchestrator/build_runtime_usds.py [--kinds labels,lightfix]
"""

import argparse
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import config  # noqa: E402
import scenes as scenes_mod  # noqa: E402

MANIFEST = config.RUNTIME_USD_DIR / 'manifest.csv'
FIELDS = ['kind', 'scene', 'src', 'src_md5', 'dst', 'dst_md5', 'changes',
          'report']


def pxr_env():
    env = {k: v for k, v in os.environ.items()
           if k not in ('PYTHONPATH', 'LD_LIBRARY_PATH')}
    lib = str(config.ISAAC_USD_LIBS)
    env['PYTHONPATH'] = lib
    env['LD_LIBRARY_PATH'] = f'{lib}/bin:{lib}/lib'
    return env


def jobs(kinds):
    out = []
    for scene in scenes_mod.all_scenes():
        src = scene.original_usd
        if src is None:
            continue
        if 'lightfix' in kinds and scene.name in config.LIGHTFIX:
            out.append(('lightfix', scene, src, [
                '--set-float',
                f'{config.LIGHTFIX_ATTR}={config.LIGHTFIX[scene.name]}']))
        if 'labels' in kinds and \
                scene.object_name in config.UNLABELLED_OBJECTS:
            gt = yaml.safe_load(open(scene.ground_truth_file,
                                     encoding='utf-8'))
            prims = ','.join(i['entity'] for i in gt['instances'].values())
            out.append(('labels', scene, src, [
                '--label', scene.object_name, '--prims', prims]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kinds', default='labels,lightfix')
    args = ap.parse_args()
    kinds = args.kinds.split(',')

    rows = {}
    if MANIFEST.is_file():
        with open(MANIFEST, encoding='utf-8', newline='') as f:
            rows = {(r['kind'], r['scene']): r for r in csv.DictReader(f)}

    rover = config.SCENE_SOURCE_DIR / 'rover'
    failed = []
    for kind, scene, src, extra in jobs(kinds):
        dst = config.runtime_usd_path(kind, scene.name)
        src_md5 = scenes_mod.md5sum(src)
        if dst.exists():
            row = rows.get((kind, scene.name))
            ok = (row is not None and row['src_md5'] == src_md5
                  and row['dst_md5'] == scenes_mod.md5sum(dst))
            print(f'{kind:8s} {scene.name:24s} ya existe '
                  f'({"manifest OK" if ok else "NO coincide con manifest"})')
            if not ok:
                failed.append(scene.name)
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        link = dst.parent / 'rover'
        if not link.exists():   # relative, as the snapshot scene/rover
            link.symlink_to(os.path.relpath(rover, dst.parent),
                            target_is_directory=True)
        report = dst.parent / 'variant_report.json'
        proc = subprocess.run(
            ['bash', str(config.ISAAC_PYTHON), str(config.RUNTIME_USD_TOOL),
             '--src', str(src), '--dst', str(dst), '--report', str(report)]
            + extra, env=pxr_env(), capture_output=True, text=True,
            cwd=str(dst.parent))
        if proc.returncode != 0:
            print(f'{kind:8s} {scene.name:24s} FALLO exit={proc.returncode}'
                  f'\n{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}')
            failed.append(scene.name)
            continue
        changes = json.load(open(report, encoding='utf-8'))['changes']
        rows[(kind, scene.name)] = {
            'kind': kind, 'scene': scene.name, 'src': str(src),
            'src_md5': src_md5, 'dst': str(dst),
            'dst_md5': scenes_mod.md5sum(dst),
            'changes': json.dumps(changes, default=str),
            'report': str(report)}
        print(f'{kind:8s} {scene.name:24s} OK {len(changes)} cambio(s)')

    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for key in sorted(rows):
            writer.writerow(rows[key])
    if failed:
        print('FALLIDAS: ' + ','.join(failed))
        return 1
    print(f'manifest: {MANIFEST} ({len(rows)} copias)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
