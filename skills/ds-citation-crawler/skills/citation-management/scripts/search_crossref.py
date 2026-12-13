#!/usr/bin/env python3
"""
Crossref Search Tool
Search Crossref and export results as JSON or BibTeX.

CrossRef requires no API key. Adding a contact address with ``mailto`` puts
requests in the "polite pool", which gets more reliable service than anonymous
traffic. Set CROSSREF_EMAIL or pass --email.

Open access is inferred from the ``license`` array: Crossref does not carry an
``is-open-access`` flag, so a work with a licence URL is the only kind we can
honestly mark as open access. Absence of a licence is reported as closed, not
guessed as open.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _common import (  # noqa: E402
    citation_key,
    format_pages,
    protect_title,
    render_entry,
)

API_URL = "https://api.crossref.org/works"

# Ask for only the fields this tool consumes; the default item is much larger.
SELECT = ",".join([
    "DOI",
    "title",
    "author",
    "container-title",
    "publisher",
    "issued",
    "volume",
    "issue",
    "page",
    "type",
    "is-referenced-by-count",
    "URL",
    "abstract",
    "license",
])

USER_AGENT = "crossref-searcher/1.0 (citation-management)"

# Crossref refuses rows above 1000; asking for more silently returns 1000, so
# clamping here keeps the "Incomplete: retrieved N of M" note truthful.
MAX_ROWS = 1000

# Cap the wait taken from Retry-After: a search is interactive, not a batch job.
_RETRY_AFTER_DEFAULT = 1.0
_RETRY_AFTER_CAP = 5.0

_JATS_TAG = re.compile(r"<[^>]+>")

# Crossref work types -> BibTeX entry types.
TYPE_MAP = {
    "journal-article": "article",
    "proceedings-article": "inproceedings",
    "book-chapter": "incollection",
    "book": "book",
    "monograph": "book",
    "dissertation": "phdthesis",
    "report": "techreport",
    "posted-content": "misc",
    "dataset": "misc",
}


def _year(item: Dict) -> str:
    """Publication year from ``issued``, or '' when Crossref has no date."""
    date_parts = (item.get("issued") or {}).get("date-parts") or []
    if not date_parts or not date_parts[0]:
        return ""
    year = date_parts[0][0]
    return str(year) if year else ""


def _authors(item: Dict) -> str:
    """Join Crossref author objects as ``Given Family`` in BibTeX and-form.

    Crossref encodes an organisation as ``{"name": ...}`` rather than a
    given/family pair. Emitting it double-braced keeps BibTeX from reading the
    last word of the organisation as a surname, which would both garble the
    reference and produce a nonsense citation key.
    """
    names: List[str] = []
    for author in item.get("author") or []:
        corporate = (author.get("name") or "").strip()
        if corporate:
            names.append("{{" + corporate + "}}")
            continue
        given = (author.get("given") or "").strip()
        family = (author.get("family") or "").strip()
        name = " ".join(part for part in (given, family) if part)
        if name:
            names.append(name)
    return " and ".join(names)


def _licences(item: Dict) -> List[str]:
    """Every licence URL Crossref reports, in order, without blanks."""
    urls: List[str] = []
    for entry in item.get("license") or []:
        if isinstance(entry, str):
            url = entry.strip()
        elif isinstance(entry, dict):
            url = (entry.get("URL") or "").strip()
        else:
            url = ""
        if url:
            urls.append(url)
    return urls


# Crossref's ``license`` array is not an open-access flag: publishers use it for
# TDM and site terms too (Wiley: ``termsAndConditions#vor``). These markers are
# what an actually reusable licence looks like.
_OPEN_LICENCE_MARKERS = (
    "creativecommons.org",
    "publicdomain",
    "openaccess",
    "open-access",
    "doaj.org",
    "/licenses/by",
    "cc-by",
    "cc0",
)


def _is_open_licence(url: str) -> bool:
    """True when a licence URL grants reuse, not merely publisher terms."""
    lowered = (url or "").lower()
    return any(marker in lowered for marker in _OPEN_LICENCE_MARKERS)



def _plain_abstract(raw: str) -> str:
    """Drop JATS markup from an abstract and collapse the whitespace it leaves."""
    return " ".join(_JATS_TAG.sub(" ", raw or "").split())


def _retry_after(response: requests.Response) -> float:
    """Seconds requested by ``Retry-After``, defaulting to one second."""
    raw = (getattr(response, "headers", None) or {}).get("Retry-After", "")
    try:
        return max(float(raw), 0.0)
    except (TypeError, ValueError):
        return _RETRY_AFTER_DEFAULT


def _get(session: requests.Session, url: str, params: Dict) -> requests.Response:
    """GET with one retry on 429/5xx and a status-bearing RuntimeError.

    Crossref answers 429 when the polite-pool budget is exceeded and its CDN
    occasionally returns 503. Retrying once, honouring ``Retry-After`` up to
    five seconds, turns a transient blip into a successful search; a second
    failure is reported with the status code so the CLI exits 2 instead of
    printing a bare ``HTTPError``.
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
                        f"Crossref returned HTTP {status} twice; the host is "
                        "rate-limiting or overloaded -- retry later or lower --limit"
                    ) from error
                raise
            time.sleep(min(_retry_after(error.response), _RETRY_AFTER_CAP))
        except requests.exceptions.RequestException as error:
            if attempt:
                raise RuntimeError(f"Crossref network error ({type(error).__name__}); retry later") from error
            time.sleep(_RETRY_AFTER_DEFAULT)
    raise RuntimeError("Crossref request failed without a response")  # pragma: no cover


def _unique_key(base: str, used: set) -> str:
    """Return ``base`` or the first free ``basea``..``basez``/``base1`` variant."""
    candidate = base
    suffix = 0
    while candidate in used:
        suffix += 1
        candidate = f"{base}{chr(96 + suffix)}" if suffix <= 26 else f"{base}{suffix}"
    used.add(candidate)
    return candidate


def parse_crossref_response(
    items: List[Dict], stats: Optional[Dict[str, int]] = None
) -> List[Dict]:
    """Flatten Crossref ``message.items`` into this skill's metadata shape.

    Items without a title or DOI are dropped: they cannot be cited or keyed.
    Pass a ``stats`` dict to receive ``{"skipped": n}`` for the caller's
    diagnostic; the return value stays the record list.
    """
    records: List[Dict] = []
    skipped = 0
    for item in items:
        if not isinstance(item, dict):
            skipped += 1
            continue
        raw_titles = item.get("title")
        titles = raw_titles if isinstance(raw_titles, list) else ([raw_titles] if isinstance(raw_titles, str) else [])
        title = (titles[0] if titles and isinstance(titles[0], str) else "").strip()
        doi = (item.get("DOI") or "").strip() if isinstance(item.get("DOI"), str) else ""
        if not title or not doi:
            skipped += 1
            continue

        raw_containers = item.get("container-title")
        containers = raw_containers if isinstance(raw_containers, list) else []
        journal = containers[0] if containers and isinstance(containers[0], str) else ""
        licence_urls = _licences(item)
        open_url = next((url for url in licence_urls if _is_open_licence(url)), "")
        records.append({
            "doi": doi,
            "title": title,
            "authors": _authors(item),
            "journal": journal,
            "publisher": item.get("publisher") or "",
            "year": _year(item),
            "volume": item.get("volume") or "",
            "issue": item.get("issue") or "",
            "pages": format_pages(item.get("page")),
            "type": item.get("type") or "",
            "citations": item.get("is-referenced-by-count") or 0,
            # An open licence is the only OA signal here; publisher terms are
            # kept in `license` for transparency but do not imply reuse rights.
            "is_open_access": bool(open_url),
            "license": open_url or (licence_urls[0] if licence_urls else ""),
            "oa_status": "open" if open_url else (
                "publisher-terms" if licence_urls else "closed"
            ),
            "abstract": _plain_abstract(item.get("abstract") or ""),
            "url": item.get("URL") or "",
            "source": "crossref",
        })
    if stats is not None:
        stats["skipped"] = skipped
    return records


def to_bibtex(records: List[Dict]) -> str:
    """Render normalised records as BibTeX entries separated by blank lines.

    Two records that reduce to the same key (same first author, year and title
    word) get ``a``, ``b``... suffixes, so one export never repeats a key.
    """
    entries = []
    used_keys: set = set()
    for record in records:
        entry_type = TYPE_MAP.get(record.get("type", ""), "article")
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
            "doi": record.get("doi", ""),
            "publisher": record.get("publisher", ""),
            "citations": str(record.get("citations") or ""),
            "is_open_access": str(record.get("is_open_access", "")),
            "oa_status": record.get("oa_status", ""),
        }
        if record.get("license"):
            fields["license"] = record["license"]
        entries.append(render_entry(entry_type, key, fields))
    return "\n\n".join(entries) + ("\n" if entries else "")


def search(query: str, limit: int = 50, email: str = "",
           year_start: Optional[int] = None,
           year_end: Optional[int] = None,
           sort_by: str = "relevance") -> List[Dict]:
    """Search Crossref and return normalised metadata records.

    Raises ``RuntimeError`` when Crossref reports matches but every item is
    unusable: that is a broken response, not an empty result set, and returning
    ``[]`` would surface as "No results found" (exit 1).
    """
    rows = max(1, min(int(limit), MAX_ROWS))

    filters = ["type:journal-article"]
    if year_start:
        filters.append(f"from-pub-date:{year_start}-01-01")
    if year_end:
        filters.append(f"until-pub-date:{year_end}-12-31")

    params = {
        "query.bibliographic": query,
        "rows": str(rows),
        "select": SELECT,
        "filter": ",".join(filters),
    }
    if sort_by == "citations":
        params["sort"] = "is-referenced-by-count"
        params["order"] = "desc"
    if email:
        params["mailto"] = email

    print(f"Searching Crossref: {query}", file=sys.stderr)

    with requests.Session() as session:
        session.headers.update({"User-Agent": USER_AGENT})
        response = _get(session, API_URL, params)
    try:
        payload = response.json()
    except ValueError as error:
        raise RuntimeError(f"Crossref returned invalid JSON ({error})") from error

    if not isinstance(payload, dict) or not payload:
        raise RuntimeError("Crossref returned an unusable empty/non-object 200 response")

    message = payload.get("message")
    if not isinstance(message, dict) or not isinstance(message.get("items"), list):
        raise RuntimeError("Crossref response missing message.items list")

    items = message["items"]
    total = int(message.get("total-results") or 0)

    stats: Dict[str, int] = {}
    records = parse_crossref_response(items, stats)

    if total and not records:
        raise RuntimeError(
            f"Crossref reported {total} matches for {query!r} but none could be "
            "parsed; every returned item lacked a title or DOI"
        )
    if stats.get("skipped"):
        print(
            f"skipped {stats['skipped']} items without title/DOI",
            file=sys.stderr,
        )
    if total > rows:
        print(
            f"Incomplete: retrieved {len(records)} of {total} matches",
            file=sys.stderr,
        )

    print(f"Retrieved {len(records)} results", file=sys.stderr)
    return records


def main():
    """Command-line interface."""
    if hasattr(sys.stdout, "reconfigure"):
        # Redirected output defaults to the console code page (cp1252 on
        # Windows), which cannot encode accented author names or Greek symbols.
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Search Crossref (no API key required; --email joins the polite pool)",
        epilog='Example: python search_crossref.py "student dropout prediction" --limit 20 --format bibtex',
    )

    parser.add_argument("query", help="Search query")
    parser.add_argument("--limit", type=int, default=50,
                        help=f"Maximum number of results (default: 50, max: {MAX_ROWS})")
    parser.add_argument("--year-start", type=int, help="Earliest publication year")
    parser.add_argument("--year-end", type=int, help="Latest publication year")
    parser.add_argument("--sort-by", choices=["relevance", "citations"], default="relevance",
                        help="Sort order (default: relevance)")
    parser.add_argument("--email", default=os.getenv("CROSSREF_EMAIL", ""),
                        help="Contact email for the Crossref polite pool (or set CROSSREF_EMAIL)")
    parser.add_argument("-o", "--output", help="Output file (default: stdout)")
    parser.add_argument("--format", choices=["json", "bibtex"], default="json",
                        help="Output format (default: json)")

    args = parser.parse_args()

    try:
        records = search(
            args.query,
            limit=args.limit,
            email=args.email,
            year_start=args.year_start,
            year_end=args.year_end,
            sort_by=args.sort_by,
        )
    except RuntimeError as error:
        # Reported matches that could not be parsed, or a twice-failed host:
        # a diagnosis, not an empty result.
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(2)
    except (requests.exceptions.RequestException, ValueError) as error:
        print(f"Error: Crossref search failed ({type(error).__name__})", file=sys.stderr)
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
