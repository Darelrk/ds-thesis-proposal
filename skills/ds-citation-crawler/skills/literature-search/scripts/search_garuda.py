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

# Cap the wait taken from Retry-After: a search is interactive, not a batch job.
_RETRY_AFTER_DEFAULT = 1.0
_RETRY_AFTER_CAP = 5.0


def _clean(text: str) -> str:
    """Collapse whitespace and drop any inline markup left in a field."""
    return " ".join(_TAG.sub(" ", text).split())


def _retry_after(response: requests.Response) -> float:
    """Seconds requested by ``Retry-After``, defaulting to one second."""
    raw = (getattr(response, "headers", None) or {}).get("Retry-After", "")
    try:
        return max(float(raw), 0.0)
    except (TypeError, ValueError):
        return _RETRY_AFTER_DEFAULT


def _get(session: requests.Session, url: str, params: Dict) -> requests.Response:
    """GET with one retry on 429/5xx and a status-bearing RuntimeError.

    Garuda rate-limits and its proxy occasionally answers 502. Retrying once,
    honouring ``Retry-After`` up to five seconds, turns a transient blip into a
    successful search; a second failure is reported with the status code so the
    CLI exits 2 instead of printing a bare ``HTTPError``.
    """
    for attempt in range(2):
        try:
            response = session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response
        except requests.exceptions.HTTPError as error:
            status = getattr(error.response, "status_code", 0) or 0
            transient = status == 429 or status >= 500
            if not transient or attempt:
                if transient:
                    raise RuntimeError(
                        f"Garuda returned HTTP {status} twice; the host is "
                        "rate-limiting or overloaded -- retry later or lower --limit"
                    ) from error
                raise
            time.sleep(min(_retry_after(error.response), _RETRY_AFTER_CAP))
    raise RuntimeError("Garuda request failed without a response")  # pragma: no cover


def _unique_key(base: str, used: set) -> str:
    """Return ``base`` or the first free ``basea``..``basez``/``base1`` variant."""
    candidate = base
    suffix = 0
    while candidate in used:
        suffix += 1
        candidate = f"{base}{chr(96 + suffix)}" if suffix <= 26 else f"{base}{suffix}"
    used.add(candidate)
    return candidate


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

        # Garuda's journal subtitle reads e.g.
        # ``MATAAZIR: Jurnal Administrasi dan Manajemen Pendidikan Vol. 6 No. 2
        # (2025): Edisi Juli-Desember 2025``. The journal name itself may hold a
        # colon, so drop the parenthesised year (and the issue note after it),
        # then cut at the first volume/issue marker.
        line = re.sub(r"\s*\(\d{4}\)\s*:.*$", "", journal_line)
        journal = re.split(r"\s+Vol\.?\s*\d+|\s+No\.?\s*\d+", line)[0].strip(" :;,")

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
    """Render normalised records as BibTeX entries separated by blank lines.

    Two records that reduce to the same key (same first author, year and title
    word) get ``a``, ``b``... suffixes, so one export never repeats a key.
    """
    # Sibling directory is on sys.path only when run as a script; import late
    # so the module never fails to load when it is imported from tests.
    from _common import citation_key, protect_title, render_entry

    entries = []
    used_keys: set = set()
    for record in records:
        key = _unique_key(
            citation_key(
                record.get("authors", ""),
                record.get("year", ""),
                record.get("title", ""),
            ),
            used_keys,
        )
        fields = {
            "author": record.get("authors", ""),
            "title": protect_title(record.get("title", "")),
            "journal": record.get("journal", ""),
            "year": record.get("year", ""),
            "volume": record.get("volume", ""),
            "number": record.get("issue", ""),
            "pages": record.get("pages", ""),
            "publisher": record.get("publisher", ""),
            "doi": record.get("doi", ""),
            "url": record.get("url", ""),
            "citations": str(record.get("citations") or ""),
            "is_open_access": str(record.get("is_open_access", "")),
        }
        entries.append(render_entry("article", key, fields))
    return "\n\n".join(entries) + ("\n" if entries else "")


def search(query: str, limit: int = 20,
           year_start: Optional[int] = None,
           max_pages: int = 5,
           base_url: str = BASE_URL) -> List[Dict]:
    """Search Garuda page by page and return normalised metadata records.

    Raises ``RuntimeError`` when the site answers 200 with no article blocks at
    all: that is a block or a markup change, not an empty result set, and
    returning ``[]`` would hide it behind a "no results" exit code.
    """
    records: List[Dict] = []
    seen = 0
    total = 0

    with requests.Session() as session:
        session.headers.update({"User-Agent": USER_AGENT})

        for page in range(1, max_pages + 1):
            print(f"Fetching Garuda page {page}: {query}", file=sys.stderr)
            response = _get(
                session,
                f"{base_url}/documents",
                {"q": query, "page": page},
            )

            page_records = parse_garuda_html(response.text)
            if page == 1:
                total = parse_total_records(response.text)
                if not page_records:
                    if total == 0 and _TOTAL.search(response.text):
                        # An explicit "Total Record : 0" page is a real miss.
                        break
                    raise RuntimeError(
                        "Garuda answered HTTP 200 but no article blocks could be "
                        "parsed; the query may have been blocked or the result "
                        "markup changed"
                    )
            if not page_records:
                print(
                    f"Incomplete: parsed {seen} of {total} records",
                    file=sys.stderr,
                )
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
    if hasattr(sys.stdout, "reconfigure"):
        # Redirected output defaults to the console code page (cp1252 on
        # Windows), which cannot encode Greek letters or math in titles.
        sys.stdout.reconfigure(encoding="utf-8")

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

    if args.limit < 1:
        parser.error("--limit must be at least 1")

    try:
        records = search(
            args.query,
            limit=args.limit,
            year_start=args.year_start,
            max_pages=args.max_pages,
            base_url=args.base_url,
        )
    except RuntimeError as error:
        # Blocked/empty page or a twice-failed host: a diagnosis, not a miss.
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(2)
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
