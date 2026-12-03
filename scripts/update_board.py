#!/usr/bin/env python3
"""Move ready stories from docs/backlog.json to docs/board.json.

Run from any working directory: python scripts/update_board.py
Requires only Python 3.11+ standard library. No git operations.
"""

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKLOG = ROOT / 'docs' / 'backlog.json'
BOARD = ROOT / 'docs' / 'board.json'
BACKLOG_STATUSES = {'backlog', 'ready'}
BOARD_STATUSES = {'ready', 'in_progress', 'testing', 'complete'}


def load(path, allowed):
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or set(data) != {'stories'} or not isinstance(data['stories'], list):
        raise ValueError(f'{path.name}: expected object with only a stories array')
    ids = set()
    for index, story in enumerate(data['stories']):
        if not isinstance(story, dict):
            raise ValueError(f'{path.name}: story #{index + 1} must be an object')
        for field in ('id', 'title', 'status', 'spec'):
            if not isinstance(story.get(field), str) or not story[field].strip():
                raise ValueError(f'{path.name}: story #{index + 1} missing nonempty {field}')
        if story['id'] in ids:
            raise ValueError(f'{path.name}: duplicate ID {story["id"]}')
        ids.add(story['id'])
        if story['status'] not in allowed:
            raise ValueError(f'{path.name}: invalid status {story["status"]!r} for {story["id"]}')
        spec = (ROOT / story['spec']).resolve()
        stories_root = (ROOT / 'docs' / 'stories').resolve()
        if not spec.is_relative_to(stories_root) or not spec.is_file() or spec.suffix.lower() != '.md':
            raise ValueError(f'{path.name}: invalid/missing spec for {story["id"]}: {story["spec"]}')
    return data


def serialized(data):
    return json.dumps(data, indent=2, ensure_ascii=False) + '\n'


def staged_file(path, content):
    fd, name = tempfile.mkstemp(prefix=f'.{path.name}.', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise
    return Path(name)


def main():
    backlog = load(BACKLOG, BACKLOG_STATUSES)
    board = load(BOARD, BOARD_STATUSES)
    backlog_ids = {s['id'] for s in backlog['stories']}
    board_ids = {s['id'] for s in board['stories']}
    overlaps = backlog_ids & board_ids
    if overlaps:
        raise ValueError('IDs appear in both files: ' + ', '.join(sorted(overlaps)))

    ready = [s for s in backlog['stories'] if s['status'] == 'ready']
    if not ready:
        print('No ready stories to move. Files unchanged.')
        return
    backlog['stories'] = [s for s in backlog['stories'] if s['status'] != 'ready']
    board['stories'].extend(ready)

    # Stage both complete files before replacing either. Restore originals on a
    # write failure. A hard process/OS crash between replacements may still
    # require recovery from Git; two file replacements cannot be fully atomic.
    old_backlog = BACKLOG.read_bytes()
    old_board = BOARD.read_bytes()
    pending = []
    try:
        pending = [staged_file(BACKLOG, serialized(backlog)), staged_file(BOARD, serialized(board))]
        os.replace(pending[0], BACKLOG)
        os.replace(pending[1], BOARD)
    except BaseException:
        for path, content in ((BACKLOG, old_backlog), (BOARD, old_board)):
            restore = staged_file(path, content.decode('utf-8'))
            os.replace(restore, path)
        raise
    finally:
        for path in pending:
            path.unlink(missing_ok=True)

    print(f'Moved {len(ready)} ready story/stories to board: ' + ', '.join(s['id'] for s in ready))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f'update_board failed: {exc}', file=sys.stderr)
        sys.exit(1)
