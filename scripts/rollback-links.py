#!/usr/bin/env python3
"""Restore links from a local installer journal; refuse unexpected replacements."""
import argparse
import json
from pathlib import Path
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('journal', type=Path)
p.add_argument('--apply', action='store_true')
a = p.parse_args()
rows = json.loads(a.journal.read_text())
for row in reversed(rows):
    path, old, target = (Path(row[k]) for k in ('path', 'backup', 'target'))
    if path.exists() or path.is_symlink():
        if not path.is_symlink() or path.resolve() != target.resolve():
            raise SystemExit('Refuse unexpected replacement: ' + str(path))
    print('Restore', path)
    if a.apply:
        if path.is_symlink(): path.unlink()
        if old.exists() or old.is_symlink(): old.rename(path)
