"""Verify comprehensive source inventory, and reject tampering and ambiguous entries."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

from source_integrity import MANIFEST, verify

PROJECT = Path(__file__).resolve().parents[2]


def test_issued_tree_is_completely_covered():
    ok, errors = verify(PROJECT)
    assert ok, errors


def test_rejects_corrupted_missing_untracked_and_duplicate_files(tmp_path):
    (tmp_path / 'abskwondo').mkdir()
    (tmp_path / 'original.txt').write_text('original', encoding='utf-8')
    digest = hashlib.sha256(b'original').hexdigest()
    manifest = tmp_path / MANIFEST
    manifest.write_text(f'{digest}  original.txt\n', encoding='utf-8')
    assert verify(tmp_path) == (True, [])

    (tmp_path / 'original.txt').write_text('tampered', encoding='utf-8')
    assert any('checksum mismatch' in e for e in verify(tmp_path)[1])
    (tmp_path / 'original.txt').write_text('original', encoding='utf-8')

    (tmp_path / 'untracked.txt').write_text('x', encoding='utf-8')
    assert any('Untracked' in e for e in verify(tmp_path)[1])
    (tmp_path / 'untracked.txt').unlink()

    manifest.write_text(f'{digest}  original.txt\n{digest}  original.txt\n', encoding='utf-8')
    assert any('Duplicate' in e for e in verify(tmp_path)[1])
    manifest.write_text(f'{digest}  original.txt\n', encoding='utf-8')

    (tmp_path / 'original.txt').unlink()
    assert any('Missing' in e for e in verify(tmp_path)[1])


@pytest.mark.parametrize('bad_path', [
    '../outside.txt', '/tmp/escape.txt', './original.txt',
    'abskwondo/../original.txt', 'sub//name.txt', r'sub\name.txt',
    'C:/unsafe', 'abskwondo/SOURCE_MANIFEST.sha256',
])
def test_rejects_unsafe_manifest_paths(tmp_path, bad_path):
    (tmp_path / 'abskwondo').mkdir()
    (tmp_path / MANIFEST).write_text(f'{"0"*64}  {bad_path}\n', encoding='utf-8')
    assert not verify(tmp_path)[0]
    assert any('Unsafe' in e for e in verify(tmp_path)[1])
