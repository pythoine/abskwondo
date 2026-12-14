"""Strict Abskwondo release-ZIP gate. Does not execute application code.

Check the actual issued archive, not just a development directory. Python caches,
bytecode and unmanifested entries are always release blockers.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import PurePosixPath
import re
import sys
from zipfile import ZipFile, BadZipFile

_MANIFEST = 'abskwondo/SOURCE_MANIFEST.sha256'
_LINE = re.compile(r'([0-9a-f]{64})  ([^\r\n]+)')
_TRANSIENT_DIRS = {'__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache', 'build', 'dist'}


def check_archive(path: str) -> list[str]:
    errors: list[str] = []
    try:
        with ZipFile(path) as archive:
            members = archive.infolist()
            if not members:
                return ['Empty release archive']
            names = [m.filename for m in members]
            if len(names) != len(set(names)):
                errors.append('Duplicate ZIP archive paths')
            wrappers = {n.split('/')[0] for n in names}
            if len(wrappers) != 1:
                errors.append('Archive must contain a single source-root wrapper')
                return errors
            prefix = next(iter(wrappers)) + '/'
            if not all(n.startswith(prefix) for n in names):
                errors.append('Entry outside source wrapper')
                return errors
            files: dict[str, bytes] = {}
            for info in members:
                name = info.filename
                relative = name[len(prefix):]
                if not relative:
                    continue
                parts = relative.split('/')
                if (relative.startswith('/') or '\\' in relative or ':' in relative
                        or any(p in {'', '.', '..'} for p in parts if not (info.is_dir() and p == parts[-1]))
                        or PurePosixPath(relative).as_posix() != relative.rstrip('/')):
                    errors.append(f'Unsafe or non-portable archive path: {name!r}')
                    continue
                if (any(p in _TRANSIENT_DIRS or p.endswith('.egg-info') for p in parts)
                        or relative.endswith(('.pyc', '.pyo'))):
                    errors.append(f'Forbidden cache, bytecode or build artifact: {relative}')
                if info.is_dir():
                    continue
                try:
                    files[relative] = archive.read(info)
                except (OSError, BadZipFile, RuntimeError) as exc:
                    errors.append(f'Unreadable source member {relative}: {exc}')
            if set(files).intersection({'requirements.txt','abskwondo/requirements.txt'}):
                errors.append('Redundant requirements declaration')
            for required in ('README.md', 'main.py', 'pyproject.toml',
                             'suite-pythoine-component.json', 'LICENSE', _MANIFEST):
                if required not in files:
                    errors.append(f'Missing required file: {required}')
            if _MANIFEST in files:
                listed: dict[str, str] = {}
                for line in files[_MANIFEST].decode('utf-8').splitlines():
                    match = _LINE.fullmatch(line)
                    if match is None:
                        errors.append('Malformed SHA-256 manifest line')
                        continue
                    digest, filename = match.groups()
                    if filename in listed:
                        errors.append(f'Duplicate manifest filename: {filename}')
                    listed[filename] = digest
                actual = set(files) - {_MANIFEST}
                for missing in sorted(actual - set(listed)):
                    errors.append(f'Unmanifested ZIP member: {missing}')
                for extra in sorted(set(listed) - actual):
                    errors.append(f'Manifest references absent ZIP member: {extra}')
                for filename in actual.intersection(listed):
                    if hashlib.sha256(files[filename]).hexdigest() != listed[filename]:
                        errors.append(f'ZIP member checksum mismatch: {filename}')
            if 'suite-pythoine-component.json' in files:
                try:
                    manifest = json.loads(files['suite-pythoine-component.json'])
                    if manifest.get('id') != 'abskwondo':
                        errors.append('Incorrect declared application ID')
                    if manifest.get('version') != '0.1.4':
                        errors.append('Incorrect manifest release version')
                    if manifest.get('repository') != 'https://github.com/pythoine/abskwondo':
                        errors.append('Incorrect repository identity')
                except (ValueError,UnicodeError) as exc:
                    errors.append(f'Invalid component JSON: {exc}')
    except (OSError, BadZipFile) as exc:
        errors.append(f'Unreadable ZIP archive: {exc}')
    return errors


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print('Usage: release_zip_check.py SOURCE.zip', file=sys.stderr)
        return 2
    failures = check_archive(args[0])
    for msg in failures:
        print('FAIL:', msg, file=sys.stderr)
    if failures:
        return 1
    print('Abskwondo release ZIP: PASS (zero cache/bytecode, full manifest match)')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
