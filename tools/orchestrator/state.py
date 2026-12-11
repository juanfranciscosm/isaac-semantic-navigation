"""
evaluation/automation/state.csv: one row per (scene, step), rewritten
atomically after every change so that an interrupted run can resume.

status: pending | running | done | failed | skipped
"""

import csv
import os
import tempfile
import time

import config

FIELDS = [
    'scene',
    'step',
    'status',
    'attempts',
    'started_at',
    'finished_at',
    'duration_s',
    'usd',
    'usd_md5',
    'log',
    'detail',
]


class StateStore:

    def __init__(self, path=config.STATE_CSV):
        self.path = path
        self.rows = {}
        if os.path.isfile(path):
            with open(path, 'r', encoding='utf-8', newline='') as f:
                for row in csv.DictReader(f):
                    self.rows[(row['scene'], row['step'])] = row

    def get(self, scene, step):
        return self.rows.get((scene, step))

    def status(self, scene, step):
        row = self.get(scene, step)
        return row['status'] if row else 'pending'

    def update(self, scene, step, **fields):
        key = (scene, step)
        row = self.rows.get(key) or {
            f: '' for f in FIELDS
        }
        row['scene'] = scene
        row['step'] = step
        for name, value in fields.items():
            if name not in FIELDS:
                raise KeyError(name)
            row[name] = '' if value is None else str(value)
        self.rows[key] = row
        self.save()
        return row

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        fd, tmp = tempfile.mkstemp(
            dir=os.path.dirname(self.path), prefix='.state_', suffix='.csv')
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            for key in sorted(self.rows):
                writer.writerow(self.rows[key])
        os.replace(tmp, self.path)


def now_iso():
    return time.strftime('%Y-%m-%dT%H:%M:%S')
