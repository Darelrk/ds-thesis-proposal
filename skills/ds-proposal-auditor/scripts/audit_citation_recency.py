#!/usr/bin/env python3
"""Audit BibTeX/Markdown citations against the 5-year recency window from research year."""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path
from typing import Any

BIB_ENTRY_RE = re.compile(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", re.MULTILINE)
YEAR_FIELD_RE = re.compile(r"\byear\s*=\s*[\{\"']?(\d{4})[\}\"']?", re.IGNORECASE)
TITLE_FIELD_RE = re.compile(r"\btitle\s*=\s*[\{\"](.+?)[\}\"]\s*,?", re.IGNORECASE | re.DOTALL)
MD_PAREN_YEAR_RE = re.compile(r"\(([A-Z][^\(\)\n]{1,120}?,\s*(19\d{2}|20\d{2}))\)")


def split_bib_entries(bib_text: str) -> list[dict[str, Any]]:
    """Parse top-level BibTeX entries into citekey, type, year, and title."""
    matches = list(BIB_ENTRY_RE.finditer(bib_text))
    entries: list[dict[str, Any]] = []
    for idx, match in enumerate(matches):
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(bib_text)
        body = bib_text[start:end]
        entry_type = match.group(1).lower()
        if entry_type in {"string", "preamble", "comment"}:
            continue
        citekey = match.group(2).strip()
        ym = YEAR_FIELD_RE.search(body)
        tm = TITLE_FIELD_RE.search(body)
        year = int(ym.group(1)) if ym else None
        title = re.sub(r"\s+", " ", tm.group(1)).strip() if tm else ""
        is_seminal_tag = "[SEMINAL >5TH]" in body or "seminal_approved" in body.lower()
        entries.append(
            {
                "source": "bibtex",
                "citekey": citekey,
                "entry_type": entry_type,
                "year": year,
                "title": title,
                "seminal_tagged": is_seminal_tag,
            }
        )
    return entries


def scan_markdown_years(md_text: str) -> list[dict[str, Any]]:
    """Extract inline parenthetical author-year citations from Markdown lines."""
    hits: list[dict[str, Any]] = []
    for line_no, line in enumerate(md_text.splitlines(), start=1):
        is_seminal = "[SEMINAL >5TH]" in line
        for m in MD_PAREN_YEAR_RE.finditer(line):
            hits.append(
                {
                    "source": "markdown",
                    "line": line_no,
                    "citation": m.group(1).strip(),
                    "year": int(m.group(2)),
                    "seminal_tagged": is_seminal,
                }
            )
    return hits


def evaluate_recency(
    items: list[dict[str, Any]],
    research_year: int,
    max_age: int,
) -> dict[str, Any]:
    """Classify citation items relative to [research_year - max_age, research_year]."""
    cutoff_year = research_year - max_age
    outdated: list[dict[str, Any]] = []
    seminal_tagged: list[dict[str, Any]] = []
    missing_or_future: list[dict[str, Any]] = []
    compliant_count = 0

    for item in items:
        year = item.get("year")
        if year is None:
            missing_or_future.append({**item, "reason": "missing_year"})
            continue
        if year > research_year:
            missing_or_future.append({**item, "reason": f"year_after_research_year_{research_year}"})
            continue
        if year < cutoff_year:
            age = research_year - year
            enriched = {**item, "age_years": age, "cutoff_year": cutoff_year}
            if item.get("seminal_tagged"):
                seminal_tagged.append(enriched)
            else:
                outdated.append(enriched)
        else:
            compliant_count += 1

    return {
        "research_year": research_year,
        "max_age_years": max_age,
        "cutoff_year": cutoff_year,
        "total_checked": len(items),
        "compliant_count": compliant_count,
        "outdated_count": len(outdated),
        "seminal_tagged_count": len(seminal_tagged),
        "missing_or_future_count": len(missing_or_future),
        "status": "PASS" if (not outdated and not missing_or_future) else "BLOCKER",
        "outdated": outdated,
        "seminal_tagged": seminal_tagged,
        "missing_or_future": missing_or_future,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify that citations fall within the last N years (default 5) from research_year."
    )
    parser.add_argument("--bib", help="Path to BibTeX (.bib) file to audit.")
    parser.add_argument("--md", help="Path to Markdown proposal (.md) file to scan for inline years.")
    parser.add_argument(
        "--research-year",
        type=int,
        default=datetime.date.today().year,
        help="Target research year (default: current calendar year).",
    )
    parser.add_argument(
        "--max-age",
        type=int,
        default=5,
        help="Maximum allowed citation age in years from research-year (default: 5).",
    )
    args = parser.parse_args()

    if not args.bib and not args.md:
        parser.error("Provide at least one of --bib or --md.")

    items: list[dict[str, Any]] = []
    if args.bib:
        bib_path = Path(args.bib)
        if not bib_path.exists():
            print(json.dumps({"error": f"BibTeX file not found: {bib_path}"}))
            return 2
        items.extend(split_bib_entries(bib_path.read_text(encoding="utf-8", errors="ignore")))

    if args.md:
        md_path = Path(args.md)
        if not md_path.exists():
            print(json.dumps({"error": f"Markdown file not found: {md_path}"}))
            return 2
        items.extend(scan_markdown_years(md_path.read_text(encoding="utf-8", errors="ignore")))

    report = evaluate_recency(items, research_year=args.research_year, max_age=args.max_age)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
