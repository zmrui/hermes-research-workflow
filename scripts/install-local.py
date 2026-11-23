#!/usr/bin/env python3
"""Link custom code into an existing Hermes install; never copy runtime data."""
import argparse
import datetime
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--hermes-home', type=Path, required=True)
    p.add_argument('--workspace', type=Path, required=True)
    p.add_argument('--backup', type=Path, required=True)
    p.add_argument('--apply', action='store_true', help='Default is a dry run; ensure affected readers are idle.')
    args = p.parse_args()
    home, workspace = args.hermes_home.resolve(), args.workspace.resolve()
    links = []
    for profile, names in [('collector', ['research-collector']), ('summarizer', ['paper-summary', 'paper-task-state-migration'])]:
        base = home / 'profiles' / profile
        if not base.is_dir():
            p.error('Create the Hermes profile first: ' + profile)
        for name in ('SOUL.md', 'profile.yaml'):
            links.append((base / name, REPO / 'profiles' / profile / name))
        for name in names:
            relative = Path('profiles') / profile / 'skills/research' / name
            links.append((home / relative, REPO / relative))
    links.append((workspace / 'AGENTS.md', REPO / 'workspaces/paper-summarizer/AGENTS.md'))
    for path, target in links:
        if not target.exists():
            p.error('Missing source: ' + str(target))
        print(str(path) + ' -> ' + str(target))
    if not args.apply:
        return
    for profile in ('collector', 'summarizer'):
        active = home / 'profiles' / profile / 'runtime/active_sessions.json'
        if active.exists() and json.loads(active.read_text()).get('entries'):
            p.error('Active sessions in ' + profile + '; wait for affected workers before cutover.')
    args.backup.mkdir(parents=True, exist_ok=False)
    journal = []
    for i, (path, target) in enumerate(links):
        if path.is_symlink() and path.resolve() == target.resolve():
            continue
        old = args.backup / str(i)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() or path.is_symlink():
            path.rename(old)
        entry = {'path': str(path), 'target': str(target), 'backup': str(old)}
        journal.append(entry)
        (args.backup / 'links.json').write_text(json.dumps(journal, indent=2))
        path.symlink_to(target, target_is_directory=target.is_dir())
    print('Rollback journal:', args.backup / 'links.json')

if __name__ == '__main__':
    main()
