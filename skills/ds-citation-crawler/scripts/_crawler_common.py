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
SAFE_STEM_RE = re.compile(r"[^0-9A-Za-z._-]+")

# download_pdf.py normalises a DOI (`normalize_doi`) before deriving the stem,
# so a `--doi https://doi.org/10.3390/app132112004` target is saved as
# `10.3390_app132112004.pdf`. Mirroring that strip here is what lets the
# manifest find the file the downloader actually wrote.
DOI_PREFIXES = (
    "https://doi.org/",
    "http://doi.org/",
    "https://dx.doi.org/",
    "http://dx.doi.org/",
    "doi:",
)
STEM_MAX_LENGTH = 120


def safe_stem(raw: str) -> str:
    """Return the filesystem-safe stem used for downloaded PDFs and Markdown.

    Same transformation as ``download_pdf.safe_stem``: strip a DOI/URL prefix,
    replace every unsafe run with ``_``, trim dots/underscores, fall back to
    ``paper`` and truncate to 120 characters.
    """
    value = (raw or "").strip()
    lowered = value.lower()
    for prefix in DOI_PREFIXES:
        if lowered.startswith(prefix):
            value = value[len(prefix):]
            lowered = value.lower()
    cleaned = SAFE_STEM_RE.sub("_", value).strip("._")
    return (cleaned or "paper")[:STEM_MAX_LENGTH]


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
