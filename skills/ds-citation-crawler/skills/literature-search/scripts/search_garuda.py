#!/usr/bin/env python3
"""
Garuda Search Tool
Search Garuda (Garba Rujukan Digital), the Indonesian national index of
scholarly journals, and export results as JSON or BibTeX.

Garuda exposes a plain HTML search page; there is no JSON API. Each hit is a
``div.article-item`` block carrying the title, authors, journal line, abstract,
DOI and a publisher PDF link. The parser below reads that markup directly.

Note: the pre-2025 ``kemdikbud`` host no longer resolves; this module targets the
current Kementerian host ``garuda.kemdiktisaintek.go.id``.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

import requests

sys.path.insert(0, str(
    Path(__file__).resolve().parents[2] / "citation-management" / "scripts"
))

BASE_URL = "https://garuda.kemdiktisaintek.go.id"
USER_AGENT = "garuda-searcher/1.0 (ds-citation-crawler; academic use)"

_ITEM = re.compile(r'<div class="article-item">(.*?)<div class="ui divider">', re.S)
# Search pages separate hits with div.ui.divider, but a single fragment (last
# hit, saved snippet) may have none. Fall back to a boundary-anchored split.
_ITEM_SOLO = re.compile(
    r'<div class="article-item">(.*?)(?=<div class="ui divider">|<div class="article-item">|\Z)',
    re.S,
)
_TITLE = re.compile(r'<a class="title-article"[^>]*>\s*<xmp>(.*?)</xmp>', re.S)
_AUTHOR = re.compile(r'<a class="author-article"[^>]*>\s*<xmp>(.*?)</xmp>', re.S)
_SUBTITLE = re.compile(r'<(?:xmp|i) class="subtitle-article">(.*?)</(?:xmp|i)>', re.S)
_ABSTRACT = re.compile(r'<xmp class="abstract-article">(.*?)</xmp>', re.S)
_PDF = re.compile(r'href="([^"]*article/download[^"]*)"')
_DOI = re.compile(r'href="https?://doi\.org/([^"]+)"')
_YEAR = re.compile(r'\((\d{4})\)')
_TOTAL = re.compile(r'Total Record\s*:\s*(\d+)')
_TAG = re.compile(r'<[^>]+>')

_VOLUME = re.compile(r'Vol\.?\s*(\d+)', re.I)
_ISSUE = re.compile(r'No\.?\s*(\d+)', re.I)
_PAGES = re.compile(r'\bpp?\.?\s*(\d+\s*[-\u2013]\s*\d+)', re.I)


def _clean(text: str) -> str:
    """Collapse whitespace and drop any inline markup left in a field."""
    return " ".join(_TAG.sub(" ", text).split())


def parse_total_records(html: str) -> int:
    """Total record count from the pagination line, or 0 when absent."""
    match = _TOTAL.search(html)
    return int(match.group(1)) if match else 0


def _subtitle_fields(subtitles: List[str]) -> tuple:
    """Split subtitle lines into (journal, publisher).

    Garuda renders the journal line as its own subtitle, then a
    ``Publisher :`` label and the publisher name as the following subtitle.
    """
    journal = ""
    publisher = ""
    index = 0
    while index < len(subtitles):
        subtitle = subtitles[index]
        if subtitle.lower().startswith("publisher"):
            value = subtitle.partition(":")[2].strip()
            if value:
                publisher = value
            elif index + 1 < len(subtitles):
                publisher = subtitles[index + 1]
                index += 1
        elif not journal:
            journal = subtitle
        index += 1
    return journal, publisher


def _item_blocks(html: str) -> List[str]:
    """Return every article-item body exactly once, in document order.

    ``_ITEM`` requires the trailing divider, so it misses a final, unterminated
    hit; ``_ITEM_SOLO`` also matches that one. Union the two by match position
    instead of picking one with ``or``, which would silently drop the trailing
    record on a partial page.
    """
    spans: List[tuple[int, str]] = []
    for match in _ITEM.finditer(html):
        spans.append((match.start(), match.group(1)))
    covered = {start for start, _ in spans}
    for match in _ITEM_SOLO.finditer(html):
        if match.start() not in covered:
            spans.append((match.start(), match.group(1)))
    spans.sort(key=lambda item: item[0])
    return [body for _, body in spans]


def parse_garuda_html(html: str) -> List[Dict]:
    """Parse Garuda search HTML into this skill's metadata shape.

    Blocks without a title are skipped: they cannot be cited or keyed. Records
    missing a year or DOI keep empty strings rather than guessed values.
    """
    records: List[Dict] = []
    blocks = _item_blocks(html)
    for block in blocks:
        title_match = _TITLE.search(block)
        if not title_match:
            continue
        title = _clean(title_match.group(1))
        if not title:
            continue

        authors = " and ".join(
            name for name in (_clean(author) for author in _AUTHOR.findall(block))
            if name
        )

        journal_line, publisher = _subtitle_fields(
            [_clean(subtitle) for subtitle in _SUBTITLE.findall(block)]
        )

        year_match = _YEAR.search(journal_line)
        year = year_match.group(1) if year_match else ""

        journal = _YEAR.sub("", journal_line)
        journal = re.sub(r"\s*:.*$", "", journal)
        journal = journal.strip(" :;,")

        volume_match = _VOLUME.search(journal_line)
        issue_match = _ISSUE.search(journal_line)
        pages_match = _PAGES.search(journal_line)

        doi_match = _DOI.search(block)
        pdf_match = _PDF.search(block)
        abstract_match = _ABSTRACT.search(block)

        href_match = re.search(r'<a class="title-article" href="([^"]+)"', block)
        href = href_match.group(1) if href_match else ""
        if href.startswith("/"):
            href = BASE_URL + href

        records.append({
            "doi": doi_match.group(1).strip() if doi_match else "",
            "title": title,
            "authors": authors,
            "journal": journal,
            "publisher": publisher,
            "year": year,
            "volume": volume_match.group(1) if volume_match else "",
            "issue": issue_match.group(1) if issue_match else "",
            "pages": pages_match.group(1).strip() if pages_match else "",
            "type": "journal-article",
            "citations": 0,
            "is_open_access": True,
            "abstract": _clean(abstract_match.group(1)) if abstract_match else "",
            "url": href,
            "pdf_url": pdf_match.group(1) if pdf_match else "",
            "source": "garuda",
        })
    return records


def to_bibtex(records: List[Dict]) -> str:
    """Render normalised records as BibTeX entries separated by blank lines."""
    # Sibling directory is on sys.path only when run as a script; import late
    # so the module never fails to load when it is imported from tests.
    from _common import citation_key, protect_title, render_entry

    entries = []
    for record in records:
        key = citation_key(
            record.get("authors", ""),
            record.get("year", ""),
            record.get("title", ""),
        )
        fields = {
            "author": record.get("authors", ""),
            "title": protect_title(record.get("title", "")),
            "journal": record.get("journal", ""),
            "year": record.get("year", ""),
            "doi": record.get("doi", ""),
            "url": record.get("url", ""),
        }
        entries.append(render_entry("article", key, fields))
    return "\n\n".join(entries) + ("\n" if entries else "")


def search(query: str, limit: int = 20,
           year_start: Optional[int] = None,
           max_pages: int = 5,
           base_url: str = BASE_URL) -> List[Dict]:
    """Search Garuda page by page and return normalised metadata records."""
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    records: List[Dict] = []
    seen = 0
    total = 0

    for page in range(1, max_pages + 1):
        print(f"Fetching Garuda page {page}: {query}", file=sys.stderr)
        response = session.get(
            f"{base_url}/documents",
            params={"q": query, "page": page},
            timeout=30,
        )
        response.raise_for_status()

        page_records = parse_garuda_html(response.text)
        if page == 1:
            total = parse_total_records(response.text)
        if not page_records:
            break

        seen += len(page_records)
        for record in page_records:
            if year_start:
                year = record.get("year", "")
                if not year or int(year) < year_start:
                    continue
            records.append(record)
            if len(records) >= limit:
                return records

        if total and seen >= total:
            break
        time.sleep(0.2)

    print(f"Retrieved {len(records)} results", file=sys.stderr)
    return records


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description="Search Garuda, the Indonesian journal index (HTML scraping, no API key)",
        epilog='Example: python search_garuda.py "student dropout" --limit 20 --format bibtex',
    )

    parser.add_argument("query", help="Search query")
    parser.add_argument("--limit", type=int, default=20,
                        help="Maximum number of results (default: 20)")
    parser.add_argument("--year-start", type=int,
                        help="Earliest publication year (skips records without a year)")
    parser.add_argument("--max-pages", type=int, default=5,
                        help="Maximum result pages to fetch (default: 5)")
    parser.add_argument("--base-url", default=BASE_URL,
                        help=f"Garuda host (default: {BASE_URL})")
    parser.add_argument("--format", choices=["json", "bibtex"], default="json",
                        help="Output format (default: json)")
    parser.add_argument("-o", "--output", help="Output file (default: stdout)")

    args = parser.parse_args()

    try:
        records = search(
            args.query,
            limit=args.limit,
            year_start=args.year_start,
            max_pages=args.max_pages,
            base_url=args.base_url,
        )
    except (requests.exceptions.RequestException, ValueError) as error:
        print(f"Error: Garuda search failed ({type(error).__name__})", file=sys.stderr)
        sys.exit(2)

    if not records:
        print("No results found", file=sys.stderr)
        sys.exit(1)

    if args.format == "json":
        output = json.dumps({
            "query": args.query,
            "count": len(records),
            "results": records,
        }, indent=2, ensure_ascii=False)
    else:
        output = to_bibtex(records)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"Wrote {len(records)} results to {args.output}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()
