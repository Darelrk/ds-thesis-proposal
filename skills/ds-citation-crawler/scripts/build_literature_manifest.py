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
matches ``download_pdf.py``: ``safe_stem(doi)``, ``safe_stem(citekey)`` and the
raw citekey are all tried, and the PDF and Markdown are resolved separately so
one citation can combine a DOI-named PDF with a citekey-named extract.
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

    Stem candidates are ``safe_stem(doi)`` (what ``download_pdf.py`` writes for
    a ``--doi`` target), ``safe_stem(citekey)`` (what it writes for a ``--bib``
    target) and the raw citekey (hand-curated downloads). The PDF and the
    Markdown are resolved independently over that list: a DOI-named PDF whose
    text was extracted next to a citekey-named original is still one full text,
    and stopping at the first stem with any artifact loses the other half.
    """
    pdf_dir = Path(pdf_dir)
    extracted_dir = pdf_dir / "extracted"

    candidates: list[str] = []
    for stem in (
        safe_stem(doi) if doi else "",
        safe_stem(citekey) if citekey else "",
        citekey,
    ):
        if stem and stem not in candidates:
            candidates.append(stem)

    pdf_path = next(
        (
            pdf_dir / f"{stem}.pdf"
            for stem in candidates
            if (pdf_dir / f"{stem}.pdf").is_file()
        ),
        None,
    )
    md_path = next(
        (
            extracted_dir / f"{stem}.md"
            for stem in candidates
            if (extracted_dir / f"{stem}.md").is_file()
        ),
        None,
    )
    return pdf_path, md_path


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
            "is_open_access": str(fields.get("is_open_access", "")) or (
                "True" if downloaded.get("status") in {"downloaded", "already_exists"} else ""
            ),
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

    # Excel opens a plain UTF-8 CSV as the legacy code page and mangles every
    # accented author name, so the CSV branch carries a BOM. JSON stays BOM-free
    # because parsers treat the BOM as data.
    with destination.open("w", encoding="utf-8-sig", newline="") as handle:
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

    try:
        rows = build_rows(args.bib, args.pdf_dir)
    except UnicodeDecodeError:
        sys.exit(
            f"Cannot read {args.bib} as UTF-8; re-export the .bib from Zotero/"
            "Mendeley as UTF-8 (Unicode) instead of a legacy code page."
        )

    if not rows:
        # A file that contains @-entries but yields no rows is a parse failure
        # (unbalanced braces, truncated export), not an empty bibliography.
        # Exiting 0 here used to write an empty Tabel 2.1 that looked like success.
        try:
            text = args.bib.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        if "@" in text:
            sys.exit(
                f"Parsed 0 rows from {args.bib} even though it contains @-entries; "
                "the file is not valid BibTeX (check for unbalanced braces or a "
                "truncated export)."
            )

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
