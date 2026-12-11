#!/usr/bin/env python3
"""
Tidy evaluation/automated_runs/ (2026-12-02).

The runner always writes its CSV to evaluation/automated_runs/ and the
orchestrator copies it to the results folder of its step
(evaluation/vlmaps_results*/<P>/<obj>/<cond>/csv/,
evaluation/clipseg_rerun_results/...). This script removes from
automated_runs/ only the CSVs of the automated runs (scenario tag
vlmaps_* or clipseg_rerun) that have a byte-identical copy (md5) in a
results folder under the same file name, so they live only in their folder
(md5 alone is not enough: header-only CSVs of failed attempts are equal). Anything without an
identical copy is kept and reported. The author's CSVs (benchmark,
calibration, diagnostics) are never touched.

    python3 tools/orchestrator/tidy_automated_runs.py           # dry run
    python3 tools/orchestrator/tidy_automated_runs.py --apply   # git rm / rm
"""

import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EV = REPO / 'evaluation'
RUNS = EV / 'automated_runs'
OURS = re.compile(r'_(I0|I25|I50|O20|O50|O80)_(vlmaps_(A|B|dense_A|dense_B)'
                  r'(_upstream_post|_fov)?|clipseg_rerun)_\d{8}_\d{6}\.csv$')


def md5(p):
    return hashlib.md5(p.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    copies = {}
    for d in EV.glob('*_results*'):
        for p in d.rglob('*.csv'):
            copies.setdefault((p.name, md5(p)), p)
    tracked = set(subprocess.run(
        ['git', 'ls-files', str(RUNS)], cwd=REPO, capture_output=True,
        text=True, check=True).stdout.split())
    moved, kept = 0, []
    for p in sorted(RUNS.glob('*.csv')):
        if not OURS.search(p.name):
            continue
        copy = copies.get((p.name, md5(p)))
        if copy is None:
            kept.append(p.name)
            continue
        moved += 1
        rel = str(p.relative_to(REPO))
        print(f'{p.name} -> {copy.relative_to(REPO)}')
        if args.apply:
            if rel in tracked:
                subprocess.run(['git', 'rm', '-q', rel], cwd=REPO,
                               check=True)
            else:
                p.unlink()
    print(f'{"Quitados" if args.apply else "Se quitarían"}: {moved}; '
          f'sin copia idéntica (se dejan): {len(kept)}')
    for k in kept:
        print(f'  SIN COPIA {k}')
    return 1 if kept else 0


if __name__ == '__main__':
    sys.exit(main())
