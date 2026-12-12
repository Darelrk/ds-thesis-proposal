#!/usr/bin/env python3
"""Small shared helpers for the ds-citation-crawler scripts.

Standard library only, so the scripts stay runnable in a bare Python install.

Two things live here because more than one script needs them and because
duplicating them drifts: the filename stem convention that ties a DOI to the
``<stem>.pdf`` / ``<stem>.md`` pair written by ``download_pdf.py``, and the
provenance vocabulary used by the literature manifest and downstream chapter
generators. A citation is only ``[FULL-TEXT]`` when an extracted Markdown file
is actually on disk; anything else is ``[ABSTRACT-ONLY]`` regardless of what
the metadata claims.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

PROVENANCE_FULLTEXT = "[FULL-TEXT]"
PROVENANCE_ABSTRACT = "[ABSTRACT-ONLY]"
PROVENANCE_STATIC_CODE = "[STATIC-CODE]"
PROVENANCE_TAGS = (
    PROVENANCE_FULLTEXT,
    PROVENANCE_ABSTRACT,
    PROVENANCE_STATIC_CODE,
)

# Mirrors the regex in download_pdf.py: everything outside the safe set
# collapses to a single underscore, and leading/trailing dots and underscores
# are stripped so a DOI never produces a hidden file or an empty stem.
SAFE_STEM_RE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_stem(raw: str) -> str:
    """Return the filesystem-safe stem used for downloaded PDFs and Markdown."""
    cleaned = SAFE_STEM_RE.sub("_", raw or "").strip("._")
    return cleaned or "untitled"


def provenance_for(md_path: Optional[Path | str]) -> str:
    """Return ``[FULL-TEXT]`` only when the extracted Markdown really exists."""
    if md_path and Path(md_path).exists():
        return PROVENANCE_FULLTEXT
    return PROVENANCE_ABSTRACT


def write_json(path: Path | str, payload: object) -> None:
    """Write ``payload`` as UTF-8 JSON with two-space indentation."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    destination.write_text(text + "\n", encoding="utf-8")
