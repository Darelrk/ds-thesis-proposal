#!/usr/bin/env python3
"""Build one manifest row per citation from BibTeX plus downloaded artifacts.

The thesis literature matrix (``Tabel 2.1``) needs, per reference: the
metadata, where the full text sits, and whether the claim can be backed by
full text or only by an abstract. That is reconstructive arithmetic over three
inputs -- ``references.bib``, ``literature_pdfs/*.pdf``, and
``literature_pdfs/extracted/*.md`` -- so it is computed here once instead of
being eyeballed into a Word table.

Rows come from the brace-aware parser in citation-management's ``_common.py``
so a title such as ``{AlphaFold}`` is not truncated. The DOI stem convention
matches ``download_pdf.py``: the first of ``safe_stem(doi)`` and the citekey
whose ``.pdf`` or ``.md`` exists on disk wins.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
CITATION_SCRIPTS = (
    Path(__file__).resolve().parents[1] / "skills" / "citation-management" / "scripts"
)
for _entry in (str(SCRIPT_DIR), str(CITATION_SCRIPTS)):
    if _entry not in sys.path:
        sys.path.insert(0, _entry)

from _common import parse_bibtex_file  # noqa: E402
from _crawler_common import (  # noqa: E402
    PROVENANCE_ABSTRACT,
    PROVENANCE_FULLTEXT,
    provenance_for,
    safe_stem,
    write_json,
)

COLUMNS = [
    "citekey", "doi", "title", "authors", "journal", "year", "citations",
    "is_open_access", "license", "oa_status", "provenance_tag", "pdf_path",
    "md_path", "pages", "source",
]


def _artifact_paths(
    pdf_dir: Path, doi: str, citekey: str
) -> tuple[Path | None, Path | None]:
    """Locate the PDF and extracted Markdown for one citation, if any.

    Tries the DOI-derived stem first (what ``download_pdf.py`` names files)
    and falls back to the citekey (what hand-curated downloads often use).
    Returns the first stem with at least one artifact on disk.
    """
    pdf_dir = Path(pdf_dir)
    extracted_dir = pdf_dir / "extracted"

    stems = []
    if doi:
        stems.append(safe_stem(doi))
    if citekey:
        stems.append(citekey)

    for stem in stems:
        pdf_path = pdf_dir / f"{stem}.pdf"
        md_path = extracted_dir / f"{stem}.md"
        if pdf_path.exists() or md_path.exists():
            return (
                pdf_path if pdf_path.exists() else None,
                md_path if md_path.exists() else None,
            )
    return None, None


def _load_download_report(pdf_dir: Path) -> dict[str, dict]:
    """Index ``_download_report.json`` by DOI and by filename stem.

    ``download_pdf.py`` records the licence it downloaded under; reading it
    here is what makes the ``license``/``oa_status`` columns real instead of
    permanently blank. A missing or malformed report is not an error.
    """
    report_path = Path(pdf_dir) / "_download_report.json"
    if not report_path.exists():
        return {}
    try:
        entries = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    index: dict[str, dict] = {}
    for entry in entries if isinstance(entries, list) else []:
        for key in (entry.get("doi", ""), entry.get("stem", "")):
            if key:
                index.setdefault(str(key).lower(), entry)
    return index


def build_rows(bib_path: Path, pdf_dir: Path) -> list[dict[str, str]]:
    """Return manifest rows sorted newest-first, then by citekey."""
    rows: list[dict[str, str]] = []
    download_report = _load_download_report(Path(pdf_dir))

    for entry in parse_bibtex_file(str(bib_path)):
        fields = entry["fields"]
        citekey = entry["key"]
        doi = fields.get("doi", "")
        pdf_path, md_path = _artifact_paths(Path(pdf_dir), doi, citekey)
        downloaded = download_report.get(doi.lower()) or download_report.get(citekey.lower()) or {}

        rows.append({
            "citekey": citekey,
            "doi": doi,
            "title": fields.get("title", ""),
            "authors": fields.get("author", ""),
            "journal": fields.get("journal") or fields.get("booktitle", ""),
            "year": fields.get("year", ""),
            "citations": str(fields.get("citations", "")),
            "is_open_access": str(fields.get("is_open_access", "")),
            "license": fields.get("license") or downloaded.get("license", ""),
            "oa_status": fields.get("oa_status") or downloaded.get("oa_status", ""),
            "provenance_tag": provenance_for(md_path),
            "pdf_path": str(pdf_path) if pdf_path else "",
            "md_path": str(md_path) if md_path else "",
            "pages": fields.get("pages", "") or str(downloaded.get("pages", "")),
            "source": fields.get("source", "") or downloaded.get("source_url", ""),
        })

    rows.sort(
        key=lambda row: (
            -int(row["year"]) if row["year"].isdigit() else 0,
            row["citekey"],
        )
    )
    return rows


def write_manifest(rows: list[dict[str, str]], destination: Path) -> None:
    """Write rows as CSV (or JSON when the destination ends in ``.json``)."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.suffix.lower() == ".json":
        write_json(destination, rows)
        return

    with destination.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build a per-citation literature manifest from BibTeX and downloaded artifacts.",
    )
    parser.add_argument("--bib", type=Path, required=True, help="BibTeX file to summarise")
    parser.add_argument(
        "--pdf-dir",
        type=Path,
        default=Path("literature_pdfs"),
        help="Directory holding downloaded PDFs and extracted/*.md",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("literature_manifest.csv"),
        help="Destination .csv (default) or .json",
    )
    args = parser.parse_args()

    if not args.bib.exists():
        sys.exit(f"BibTeX file not found: {args.bib}")

    rows = build_rows(args.bib, args.pdf_dir)
    write_manifest(rows, args.output)

    fulltext = sum(1 for row in rows if row["provenance_tag"] == PROVENANCE_FULLTEXT)
    abstract = sum(1 for row in rows if row["provenance_tag"] == PROVENANCE_ABSTRACT)
    print(
        f"Wrote {len(rows)} rows to {args.output} "
        f"({fulltext} full-text, {abstract} abstract-only)",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
