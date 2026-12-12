#!/usr/bin/env python3
"""
Crossref Search Tool
Search Crossref and export results as JSON or BibTeX.

CrossRef requires no API key. Adding a contact address with ``mailto`` puts
requests in the "polite pool", which gets more reliable service than anonymous
traffic. Set CROSSREF_EMAIL or pass --email.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Dict, List, Optional

import requests

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))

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
])

USER_AGENT = "crossref-searcher/1.0 (citation-management)"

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
    """Join Crossref author objects as ``Given Family`` in BibTeX and-form."""
    names: List[str] = []
    for author in item.get("author") or []:
        given = (author.get("given") or "").strip()
        family = (author.get("family") or "").strip()
        name = " ".join(part for part in (given, family) if part)
        if name:
            names.append(name)
    return " and ".join(names)


def parse_crossref_response(items: List[Dict]) -> List[Dict]:
    """Flatten Crossref ``message.items`` into this skill's metadata shape.

    Items without a title or DOI are dropped: they cannot be cited or keyed.
    """
    records: List[Dict] = []
    for item in items:
        titles = item.get("title") or []
        title = (titles[0] or "").strip() if titles else ""
        doi = (item.get("DOI") or "").strip()
        if not title or not doi:
            continue

        containers = item.get("container-title") or []
        records.append({
            "doi": doi,
            "title": title,
            "authors": _authors(item),
            "journal": containers[0] if containers else "",
            "publisher": item.get("publisher") or "",
            "year": _year(item),
            "volume": item.get("volume") or "",
            "issue": item.get("issue") or "",
            "pages": format_pages(item.get("page")),
            "type": item.get("type") or "",
            "citations": item.get("is-referenced-by-count") or 0,
            # Crossref itself carries no licence signal in this selection.
            "is_open_access": False,
            "abstract": item.get("abstract") or "",
            "url": item.get("URL") or "",
            "source": "crossref",
        })
    return records


def to_bibtex(records: List[Dict]) -> str:
    """Render normalised records as BibTeX entries separated by blank lines."""
    entries = []
    for record in records:
        entry_type = TYPE_MAP.get(record.get("type", ""), "article")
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
            "volume": record.get("volume", ""),
            "number": record.get("issue", ""),
            "pages": record.get("pages", ""),
            "doi": record.get("doi", ""),
            "publisher": record.get("publisher", ""),
        }
        entries.append(render_entry(entry_type, key, fields))
    return "\n\n".join(entries) + ("\n" if entries else "")


def search(query: str, limit: int = 50, email: str = "",
           year_start: Optional[int] = None,
           year_end: Optional[int] = None,
           sort_by: str = "relevance") -> List[Dict]:
    """Search Crossref and return normalised metadata records."""
    filters = ["type:journal-article"]
    if year_start:
        filters.append(f"from-pub-date:{year_start}-01-01")
    if year_end:
        filters.append(f"until-pub-date:{year_end}-12-31")

    params = {
        "query.bibliographic": query,
        "rows": str(limit),
        "select": SELECT,
        "filter": ",".join(filters),
    }
    if sort_by == "citations":
        params["sort"] = "is-referenced-by-count"
        params["order"] = "desc"
    if email:
        params["mailto"] = email

    print(f"Searching Crossref: {query}", file=sys.stderr)

    response = requests.get(
        API_URL,
        params=params,
        headers={"User-Agent": USER_AGENT},
        timeout=30,
    )
    response.raise_for_status()
    payload = response.json()

    items = (payload.get("message") or {}).get("items") or []
    records = parse_crossref_response(items)
    print(f"Retrieved {len(records)} results", file=sys.stderr)
    return records


def main():
    """Command-line interface."""
    parser = argparse.ArgumentParser(
        description="Search Crossref (no API key required; --email joins the polite pool)",
        epilog='Example: python search_crossref.py "student dropout prediction" --limit 20 --format bibtex',
    )

    parser.add_argument("query", help="Search query")
    parser.add_argument("--limit", type=int, default=50,
                        help="Maximum number of results (default: 50)")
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
