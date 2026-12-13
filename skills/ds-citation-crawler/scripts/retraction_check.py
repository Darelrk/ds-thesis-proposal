#!/usr/bin/env python3
"""Check DOIs or BibTeX entries for retraction notices via OpenAlex and Crossref.

Informed by upstream academic-research-skills v3.24.5 retraction logic:
- Never collapses ``unknown`` (missing ``is_retracted`` or unavailable API) to
  ``not_retracted``.
- Compares OpenAlex ``is_retracted`` with Crossref ``update-to`` notices
  (``retraction``, ``retracted``, ``reinstatement``, ``reinstated``,
  ``expression of concern``) and flags disagreements as ``disputed``.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Optional

import requests

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from download_pdf import fetch_json_with_status, normalize_doi, parse_bib_targets  # noqa: E402

USER_AGENT = "ds-citation-crawler/1.1 (retraction-checker)"
_RETRACTION_TYPES = {"retraction", "retracted"}
_REINSTATEMENT_TYPES = {"reinstatement", "reinstated"}
_CONCERN_TYPES = {"expression of concern", "expression-of-concern"}


def _event_sort_key(event: dict[str, Any]) -> tuple[int, int, int, str]:
    updated = event.get("updated") or {}
    parts = (updated.get("date-parts") or [[]])[0]
    padded = (list(parts) + [0, 0, 0])[:3]
    vals = [p if type(p) is int else 0 for p in padded]
    return (vals[0], vals[1], vals[2], str(updated.get("date-time") or ""))


def _crossref_verdict(crossref: Optional[dict[str, Any]]) -> tuple[Optional[str], list[dict[str, Any]]]:
    if not crossref or not isinstance(crossref.get("message"), dict):
        return None, []
    updates = crossref["message"].get("update-to") or []
    events: list[dict[str, Any]] = []
    for ev in updates:
        if not isinstance(ev, dict):
            continue
        etype = str(ev.get("type") or "").strip().lower()
        if etype in (_RETRACTION_TYPES | _REINSTATEMENT_TYPES | _CONCERN_TYPES):
            events.append({"type": etype, "sort": _event_sort_key(ev), "label": ev.get("label") or ""})

    if not events:
        return "none", []

    events.sort(key=lambda e: e["sort"])
    latest = events[-1]["type"]
    clean_events = [{"type": e["type"], "label": e["label"]} for e in events]
    if latest in _RETRACTION_TYPES:
        return "retracted", clean_events
    if latest in _REINSTATEMENT_TYPES:
        return "reinstated", clean_events
    return "concern", clean_events


def classify_retraction(
    openalex: Optional[dict[str, Any]],
    crossref: Optional[dict[str, Any]],
) -> dict[str, Any]:
    """Combine OpenAlex and Crossref signals without guessing on unknown data."""
    oa_flag = openalex.get("is_retracted") if isinstance(openalex, dict) and "is_retracted" in openalex else None
    cr_verdict, events = _crossref_verdict(crossref)
    reasons: list[str] = []

    if cr_verdict == "retracted":
        if oa_flag is False:
            status = "disputed"
            reasons.append("Crossref reports retraction while OpenAlex is_retracted=False")
        else:
            status = "retracted"
            reasons.append("Crossref reports retraction notice")
    elif cr_verdict == "reinstated":
        if oa_flag is True:
            status = "disputed"
            reasons.append("Crossref reports reinstatement while OpenAlex is_retracted=True")
        else:
            status = "reinstated"
            reasons.append("Crossref reports reinstatement after retraction")
    elif oa_flag is True:
        if cr_verdict == "none":
            status = "disputed"
            reasons.append("OpenAlex is_retracted=True while Crossref has no retraction notice")
        else:
            status = "retracted"
            reasons.append("OpenAlex is_retracted=True (Crossref unavailable)")
    elif cr_verdict == "concern":
        status = "disputed"
        reasons.append("Crossref reports expression of concern")
    elif oa_flag is False:
        status = "not_retracted"
        reasons.append("OpenAlex is_retracted=False and no Crossref retraction notice")
    else:
        status = "unknown"
        reasons.append("Missing OpenAlex is_retracted flag and no Crossref retraction notice")

    return {"status": status, "reasons": reasons, "events": events}


def check_doi_retraction(session: requests.Session, doi: str) -> dict[str, Any]:
    """Query OpenAlex and Crossref for one DOI and return its retraction verdict."""
    clean_doi = normalize_doi(doi)
    oa_data, oa_diag = fetch_json_with_status(
        session, f"https://api.openalex.org/works/https://doi.org/{clean_doi}"
    )
    cr_data, cr_diag = fetch_json_with_status(
        session, f"https://api.crossref.org/works/{clean_doi}"
    )
    verdict = classify_retraction(oa_data, cr_data)
    return {
        "doi": clean_doi,
        "openalex_status": oa_diag,
        "crossref_status": cr_diag,
        **verdict,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check DOIs or BibTeX entries for retractions via OpenAlex + Crossref.")
    parser.add_argument("--bib", type=Path, help="BibTeX file to check")
    parser.add_argument("--doi", action="append", default=[], help="DOI to check (repeatable)")
    args = parser.parse_args()

    dois: list[str] = [normalize_doi(d) for d in args.doi if d.strip()]
    if args.bib:
        if not args.bib.exists():
            print(json.dumps({"error": f"BibTeX not found: {args.bib}"}))
            return 2
        for item in parse_bib_targets(args.bib):
            if item.get("doi"):
                dois.append(normalize_doi(item["doi"]))

    deduped = list(dict.fromkeys(d for d in dois if d))
    if not deduped:
        parser.error("Provide at least one DOI via --doi or --bib entries with doi=")

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    results = [check_doi_retraction(session, doi) for doi in deduped]
    flagged = [r for r in results if r["status"] in {"retracted", "disputed"}]
    print(json.dumps({"checked": len(results), "flagged": len(flagged), "results": results}, indent=2, ensure_ascii=False))
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main())
