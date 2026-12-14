"""Presentation-neutral queue data shared by the Qt and GTK frontends."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

from .core import Result, human_bytes


@dataclass
class QueueEntry:
    path: Path
    uid: str = field(default_factory=lambda: uuid4().hex)
    result: Result | None = None
    error: str = ""

    @property
    def display_status(self) -> str:
        if self.error:
            return "Error: " + self.error
        if self.result is None:
            return "Queued"
        if self.result.verified_clean:
            return f"Verified clean · {human_bytes(len(self.result.clean_bytes))}"
        return "Verification warning · inspect details"


def inspection_lines(result: Result) -> list[tuple[str, str, str]]:
    """Return rows including readable original tags and output verification."""
    items = [(f.category, f.name, f.value) for f in result.original.findings]
    if not items:
        items = [("Original inspection", "Readable metadata", "None found")]
    items += [
        ("Verification", "Final format", result.clean_format),
        ("Verification", "Original size → output", result.size_label),
        ("Verification", "Remaining metadata findings", str(result.cleaned.metadata_units)),
        ("Verification", "Remaining PNG ancillary chunks", ", ".join(result.cleaned.ancillary_png_chunks) or "None"),
        ("Verification", "Assessment", "Verified under supported checks" if result.verified_clean else "Warning: remaining metadata detected"),
    ]
    if result.cleaned.findings:
        items += [("Remaining findings", f.name, f.value) for f in result.cleaned.findings]
    return items
