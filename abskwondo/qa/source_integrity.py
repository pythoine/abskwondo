"""Validate the complete issued Abskwondo source SHA-256 manifest.

Source QA utility, not a runtime dependency. All names are source-root-relative
POSIX paths. Only build/test transients are excluded from the source inventory.
"""
from __future__ import annotations

import hashlib
from pathlib import Path, PurePosixPath
import re
import sys

MANIFEST = 'abskwondo/SOURCE_MANIFEST.sha256'
LINE = re.compile(r'^([0-9a-f]{64})  (.+)$')
TRANSIENT_DIRS = {'__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache', 'build', 'dist'}


def _transient(path: Path) -> bool:
    return any(p in TRANSIENT_DIRS or p.endswith('.egg-info') for p in path.parts) or path.suffix in {'.pyc', '.pyo'}


def verify(root: Path) -> tuple[bool, list[str]]:
    root = root.resolve()
    errors: list[str] = []
    path = root / MANIFEST
    try:
        content = path.read_text(encoding='utf-8')
    except (OSError, UnicodeError) as exc:
        return False, [f'Cannot read authoritative source manifest: {exc}']
    listed: set[str] = set()
    for line_number, line in enumerate(content.splitlines(), 1):
        match = LINE.fullmatch(line)
        if match is None:
            errors.append(f'Invalid manifest line {line_number}')
            continue
        digest, filename = match.groups()
        relative = PurePosixPath(filename)
        if (filename.startswith('/') or '\\' in filename or ':' in filename or
                relative.as_posix() != filename or
                any(p in {'.', '..', ''} for p in filename.split('/')) or
                filename == MANIFEST or _transient(Path(filename))):
            errors.append(f'Unsafe or excluded path on line {line_number}: {filename!r}')
            continue
        if filename in listed:
            errors.append(f'Duplicate source path: {filename}')
            continue
        listed.add(filename)
        file = root.joinpath(*relative.parts)
        if file.is_symlink() or not file.is_file():
            errors.append(f'Missing or non-regular source file: {filename}')
        elif hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            errors.append(f'Source checksum mismatch: {filename}')
    actual = {
        p.relative_to(root).as_posix() for p in root.rglob('*')
        if (p.is_file() or p.is_symlink()) and not _transient(p.relative_to(root))
        and p.relative_to(root).as_posix() != MANIFEST
    }
    errors.extend(f'Untracked issued source: {name}' for name in sorted(actual - listed))
    errors.extend(f'Listed source absent from inventory: {name}' for name in sorted(listed - actual))
    if not listed:
        errors.append('Empty manifest')
    return not errors, errors


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    ok, errors = verify(root)
    if ok:
        print('Abskwondo full-tree SHA-256 manifest: PASS')
        return 0
    for message in errors:
        print(f'FAIL: {message}', file=sys.stderr)
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
