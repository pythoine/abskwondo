"""Nuxpad 2.4.0 style keyboard shortcut search matching, GUI independent.

Normalises Control/Ctrl, ignores modifier order, and accepts partial tokens.
"""
from __future__ import annotations

import re

_SHORTCUT_TOKEN_RE = re.compile(r"[a-z0-9]+|[^\w\s+]", re.IGNORECASE)
_SHORTCUT_TOKEN_ALIASES = {"control": "ctrl", "ctrl": "ctrl", "ctl": "ctrl", "primary": "ctrl"}


def shortcut_tokens(value: str) -> tuple[str, ...]:
    return tuple(_SHORTCUT_TOKEN_ALIASES.get(token, token)
                 for token in _SHORTCUT_TOKEN_RE.findall(value.casefold()))


def shortcut_query_matches(query: str, shortcut_tokens_value: tuple[str, ...]) -> bool:
    query_tokens = shortcut_tokens(query)
    return bool(query_tokens) and all(token in shortcut_tokens_value for token in query_tokens)


def filtered_shortcuts(rows: list[tuple[str, str, str]], menu: str, query: str):
    """Filter (menu, label, native shortcut) rows; sort/duplicate upstream."""
    search = query.strip().casefold()
    return [row for row in rows if (menu == "All" or row[0] == menu)
            and (not search or search in row[1].casefold()
                 or shortcut_query_matches(search, shortcut_tokens(row[2])))]
